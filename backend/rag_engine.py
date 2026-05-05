import os
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_groq import ChatGroq
from langchain_community.vectorstores import FAISS
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from dotenv import load_dotenv

# LangSmith tracing (optional — active only when LANGCHAIN_API_KEY is set)
try:
    from langsmith import traceable
except ImportError:
    # If langsmith is not installed, use a no-op decorator
    def traceable(*args, **kwargs):
        def decorator(func):
            return func
        return decorator

load_dotenv()

# ── LangSmith Configuration (auto-enabled when API key is present) ───────────
if os.getenv("LANGCHAIN_API_KEY"):
    os.environ.setdefault("LANGCHAIN_TRACING_V2", "true")
    os.environ.setdefault("LANGCHAIN_PROJECT", "SAP-Knowledge-Assistant")
    print("LangSmith tracing ENABLED.")

# Use absolute path for FAISS index to ensure it's found regardless of where the script is run from
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FAISS_INDEX_PATH = os.path.join(BASE_DIR, "faiss_index")

# Path to the PDF directory (relative to BASE_DIR)
PDF_DIR = os.path.join(BASE_DIR, "..", "pdf")

class RAGEngine:
    def __init__(self):
        # 100% Local Embeddings (No Google API needed)
        print("Initializing Local Embedding Model (HuggingFace)...")
        self.embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        
        # LLM using GROQ
        groq_api_key = os.getenv("GROQ_API_KEY")
        if not groq_api_key:
            print("WARNING: GROQ_API_KEY not found in .env")
        
        groq_model = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
        print(f"Using Groq model: {groq_model}")
        self.llm = ChatGroq(model=groq_model, temperature=0.7, groq_api_key=groq_api_key)
        
        # Strict Prompting to prevent hallucination
        self.system_prompt = (
            "You are a professional SAP enterprise assistant. "
            "Answer the user's question using ONLY the provided PDF context. "
            "Give a clear, useful answer in plain language. "
            "For broad questions, summarize the most relevant information from the context. "
            "If the user asks for configuration details, list any related settings, fields, rules, steps, "
            "permissions, options, or setup details found in the context. "
            "If the user asks for steps, provide numbered steps when possible. "
            "Do NOT mention or refer to the source of the information (e.g., PDF, document, file, context, or database)"
            "Only say 'Not available in document.' when the provided context has no useful information at all. "
            "Do not guess, do not use outside knowledge, and do not answer with only page numbers.\n\n"
            "Context: {context}"
        )
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", self.system_prompt),
            ("human", "{question}")
        ])

    def process_and_store_pdf(self, file_path: str):
        """Extracts text, chunks it, and updates the local FAISS DB. 
        Local models don't have rate limits, so we can process faster!"""
        loader = PyPDFLoader(file_path)
        docs = loader.load()

        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000, 
            chunk_overlap=100,
            separators=["\n\n", "\n", ".", " ", ""]
        )
        chunks = text_splitter.split_documents(docs)
        
        # Load or create vector store
        if os.path.exists(FAISS_INDEX_PATH):
            vector_store = FAISS.load_local(FAISS_INDEX_PATH, self.embeddings, allow_dangerous_deserialization=True)
            vector_store.add_documents(chunks)
        else:
            vector_store = FAISS.from_documents(chunks, self.embeddings)
        
        vector_store.save_local(FAISS_INDEX_PATH)
        return len(chunks)

    def ingest_all_pdfs(self):
        """Auto-ingest all PDFs from the pdf/ directory at startup."""
        if os.path.exists(FAISS_INDEX_PATH):
            print("FAISS index already exists. Skipping bulk ingestion.")
            return

        if not os.path.isdir(PDF_DIR):
            print(f"PDF directory not found: {PDF_DIR}")
            return

        pdf_files = sorted([f for f in os.listdir(PDF_DIR) if f.lower().endswith(".pdf")])
        if not pdf_files:
            print("No PDF files found in the pdf/ directory.")
            return

        print(f"Found {len(pdf_files)} PDFs. Processing locally (No API limits)...")
        
        total_chunks = 0
        for filename in pdf_files:
            file_path = os.path.join(PDF_DIR, filename)
            print(f"  Indexing: {filename} ...")
            try:
                chunks_count = self.process_and_store_pdf(file_path)
                total_chunks += chunks_count
                print(f"    -> Success: {chunks_count} chunks stored.")
            except Exception as e:
                print(f"    -> ERROR: {e}")

        print(f"\nAll documents indexed locally. Total chunks: {total_chunks}")

    def _format_docs(self, docs):
        """Format retrieved documents with page labels for grounded answers."""
        formatted = []
        for index, doc in enumerate(docs, start=1):
            page = doc.metadata.get("page")
            page_label = f"Page {page + 1}" if isinstance(page, int) else "Unknown page"
            source = os.path.basename(doc.metadata.get("source", "PDF document"))
            content = doc.page_content.strip()
            if content:
                formatted.append(f"[Source {index}: {source}, {page_label}]\n{content}")
        return "\n\n".join(formatted)

    def _merge_docs(self, docs):
        """Remove duplicate retrieved chunks while preserving order."""
        merged = []
        seen = set()
        for doc in docs:
            key = (
                doc.metadata.get("source"),
                doc.metadata.get("page"),
                doc.page_content[:160],
            )
            if key not in seen:
                merged.append(doc)
                seen.add(key)
        return merged

    def _is_weak_answer(self, answer):
        """Detect answers that are technically valid text but not useful."""
        normalized = answer.lower().strip()
        weak_markers = [
            "not available in document",
            "not available in the provided context",
            "not available in provided context",
            "no information",
            "no relevant information",
        ]
        return any(marker in normalized for marker in weak_markers)

    def _fallback_extract_answer(self, docs):
        """Return concise excerpts when the LLM refuses despite retrieved context."""
        bullets = []
        for doc in docs[:5]:
            text = " ".join(doc.page_content.split())
            if not text:
                continue
            excerpt = text[:450].rsplit(" ", 1)[0]
            bullets.append(f"- {excerpt}")

        if not bullets:
            return "Not available in document."

        return "I found these relevant details in the PDF context:\n" + "\n".join(bullets)

    def _expanded_queries(self, question):
        """Add helper searches for broad user questions."""
        normalized = question.lower()
        queries = [question]

        if any(word in normalized for word in ["configuration", "config", "setup", "setting"]):
            queries.extend([
                "configuration settings setup fields options permissions",
                "configure time tracking settings fields rules",
            ])

        if any(word in normalized for word in ["step", "process", "how", "procedure"]):
            queries.extend([
                "steps process procedure how to perform task",
                "time tracking steps workflow",
            ])

        if any(word in normalized for word in ["summarize", "summary", "key"]):
            queries.extend([
                "summary key points important details",
                "overview process configuration rules",
            ])

        return queries

    @traceable(name="SAP-RAG-Query")
    def query(self, question: str):
        """Retrieves context and asks LLM using LCEL chain."""
        result = self.query_with_context(question)
        return {
            "answer": result["answer"],
            "sources": result["sources"]
        }

    def query_with_context(self, question: str):
        """
        Retrieves context and asks LLM, returning full context for evaluation.
        Used by RAGAS and other evaluation frameworks.
        """
        if not os.path.exists(FAISS_INDEX_PATH):
            raise Exception("No documents have been uploaded yet.")

        vector_store = FAISS.load_local(FAISS_INDEX_PATH, self.embeddings, allow_dangerous_deserialization=True)

        retrieved_docs = []
        for query_text in self._expanded_queries(question):
            retrieved_docs.extend(vector_store.similarity_search(query_text, k=5))
        retrieved_docs = self._merge_docs(retrieved_docs)[:10]

        if not retrieved_docs:
            return {
                "answer": "Not available in document.",
                "sources": [],
                "contexts": []
            }

        context_text = self._format_docs(retrieved_docs)
        raw_contexts = [doc.page_content for doc in retrieved_docs]

        rag_chain = self.prompt | self.llm | StrOutputParser()

        answer = rag_chain.invoke({
            "context": context_text,
            "question": question
        }).strip()

        if self._is_weak_answer(answer):
            retry_prompt = ChatPromptTemplate.from_messages([
                ("system",
                 "You are an SAP document assistant. Use only the PDF context below. "
                 "The context is relevant, so extract and summarize whatever useful details it contains. "
                 "Do not say the answer is unavailable unless the context is empty. "
                 "Return 3 to 8 useful bullet points.\n\nContext: {context}"),
                ("human", "{question}")
            ])
            answer = (retry_prompt | self.llm | StrOutputParser()).invoke({
                "context": context_text,
                "question": question
            }).strip()

        if self._is_weak_answer(answer):
            answer = self._fallback_extract_answer(retrieved_docs)
        
        sources = []
        seen = set()
        for doc in retrieved_docs:
            page = doc.metadata.get("page")
            source = os.path.basename(doc.metadata.get("source", "PDF"))
            label = f"{source} - Page {page + 1}" if isinstance(page, int) else source
            if label not in seen:
                sources.append(label)
                seen.add(label)
        
        return {
            "answer": answer or "Not available in document.",
            "sources": sources,
            "contexts": raw_contexts
        }
