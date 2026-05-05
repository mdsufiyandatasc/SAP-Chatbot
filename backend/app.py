"""
SAP Knowledge Assistant — Backend API
Uses Flask as a minimal HTTP server wrapping the LangChain RAGEngine.
Endpoints:
  POST /upload  → Upload a PDF and ingest into FAISS
  POST /ask     → Ask a question against the indexed documents
  GET  /files   → List all uploaded PDFs
"""

import os
import shutil
from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.utils import secure_filename
from rag_engine import RAGEngine

# ── App Setup ────────────────────────────────────────────────────────────────
app = Flask(__name__)
CORS(app)  # Allow Next.js dev server on port 3000

# ── Globals ──────────────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PDF_DIR = os.path.join(BASE_DIR, "..", "pdf")
os.makedirs(PDF_DIR, exist_ok=True)

# Initialize the RAG Engine (LangChain + HuggingFace + Groq)
print("Initializing RAG Engine…")
engine = RAGEngine()

# Auto-ingest existing PDFs if no index exists yet
INDEX_PATH = os.path.join(BASE_DIR, "faiss_index")
if not os.path.exists(INDEX_PATH):
    print("No index found at startup. Processing PDFs...")
    engine.ingest_all_pdfs()

print("RAG Engine ready.")


# ── Routes ───────────────────────────────────────────────────────────────────

@app.route("/", methods=["GET"])
def health():
    """Health check endpoint."""
    return jsonify({"status": "ok", "message": "SAP Knowledge Assistant API is running."})


@app.route("/files", methods=["GET"])
def list_files():
    """Return all PDF filenames that have been uploaded."""
    if not os.path.isdir(PDF_DIR):
        return jsonify({"files": []})
    files = sorted([f for f in os.listdir(PDF_DIR) if f.lower().endswith(".pdf")])
    return jsonify({"files": files})


@app.route("/upload", methods=["POST"])
def upload_pdf():
    """Upload a PDF, save to pdf/ directory, ingest into FAISS."""
    if "file" not in request.files:
        return jsonify({"error": "No file provided."}), 400

    file = request.files["file"]
    if not file.filename.lower().endswith(".pdf"):
        return jsonify({"error": "Only PDF files are accepted."}), 400

    filename = secure_filename(file.filename)
    dest_path = os.path.join(PDF_DIR, filename)
    file.save(dest_path)

    try:
        chunks = engine.process_and_store_pdf(dest_path)
    except Exception as e:
        return jsonify({"error": f"Failed to process PDF: {e}"}), 500

    return jsonify({
        "filename": filename,
        "chunks": chunks,
        "message": f"Successfully indexed {chunks} chunks from '{filename}'."
    })


@app.route("/ask", methods=["POST"])
def ask_question():
    """Answer a question using the RAG pipeline."""
    data = request.get_json()
    if not data or not data.get("question", "").strip():
        return jsonify({"error": "Question cannot be empty."}), 400

    try:
        result = engine.query(data["question"])
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    return jsonify({
        "answer": result["answer"],
        "sources": result["sources"]
    })


# ── Launcher ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    
    if not os.getenv("GROQ_API_KEY"):
        print("\n[WARNING] GROQ_API_KEY not found in .env — answers may fail.")

    print("\n" + "="*55)
    print("   SAP Knowledge Assistant — API Server")
    print("="*55)
    print(f"   Backend :  http://localhost:8000")
    print("="*55 + "\n")

    app.run(
        host="0.0.0.0",
        port=8000,
        debug=False,
        threaded=True
    )
