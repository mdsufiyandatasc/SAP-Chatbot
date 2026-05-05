"""
SAP Knowledge Assistant — RAGAS Evaluation
Evaluates the RAG pipeline using RAGAS metrics:
1. Faithfulness — Is the answer derived from the context?
2. Answer Relevance — Does the answer address the question?
3. Context Recall — Does the context contain the answer? (Requires ground truth)
4. Context Precision — Is the retrieved context relevant to the question?

Usage:
    cd backend
    python -m evaluation.ragas_eval
"""

import os
import sys
import pandas as pd
import asyncio
from datasets import Dataset
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings

# Add the backend directory to sys.path
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(current_dir)
if backend_dir not in sys.path:
    sys.path.append(backend_dir)

load_dotenv()

from rag_engine import RAGEngine
from evaluation.run_evaluation import EVALUATION_EXAMPLES

# RAGAS Imports
from ragas import evaluate, RunConfig
from ragas.metrics import (
    faithfulness,
    answer_relevancy,
    context_recall,
    context_precision,
)

async def run_ragas_evaluation():
    print("\n" + "=" * 60)
    print("  SAP Knowledge Assistant — RAGAS Evaluation")
    print("=" * 60)

    # 1. Initialize RAG Engine
    print("\n[1/4] Initializing RAG Engine...")
    engine = RAGEngine()
    
    # 2. Run Pipeline on Dataset
    print(f"\n[2/4] Generating answers for {len(EVALUATION_EXAMPLES)} examples...")
    
    results = []
    for i, example in enumerate(EVALUATION_EXAMPLES):
        question = example["inputs"]["question"]
        ground_truth = example["outputs"]["expected_answer"]
        category = example["outputs"]["category"]
        
        # Skip out-of-scope for Ragas as metrics might not be meaningful
        if category == "out_of_scope":
            print(f"  [{i+1}/{len(EVALUATION_EXAMPLES)}] Skipping out-of-scope: {question[:50]}...")
            continue
            
        print(f"  [{i+1}/{len(EVALUATION_EXAMPLES)}] Querying: {question[:50]}...")
        
        try:
            response = engine.query_with_context(question)
            
            results.append({
                "question": question,
                "answer": response["answer"],
                "contexts": response["contexts"],
                "ground_truth": ground_truth
            })
        except Exception as e:
            print(f"    Error querying '{question}': {e}")

    if not results:
        print("\n[ERROR] No results generated. Check if PDFs are ingested.")
        return

    # 3. Create Dataset for Ragas
    print(f"\n[3/4] Preparing Ragas dataset with {len(results)} samples...")
    df = pd.DataFrame(results)
    dataset = Dataset.from_pandas(df)
    
    # 4. Configure Ragas with Groq and HuggingFace
    print("\n[4/4] Running Ragas evaluation (using Groq LLM)...")
    
    # Initialize Evaluator LLM and Embeddings
    eval_llm = ChatGroq(
        model=os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"),
        temperature=0
    )
    eval_embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

    # Run evaluation
    # Note: Ragas metrics require an LLM. Some require embeddings.
    # We pass them to the evaluate function.
    try:
        # Run evaluation with RunConfig to control concurrency and avoid timeouts
        run_config = RunConfig(max_retries=3, max_workers=1)

        result = evaluate(
            dataset,
            metrics=[
                faithfulness,
                answer_relevancy,
                context_recall,
                context_precision,
            ],
            llm=eval_llm,
            embeddings=eval_embeddings,
            run_config=run_config
        )
        
        # ── Summary ──────────────────────────────────────────────────────────
        print("\n" + "=" * 60)
        print("  RAGAS EVALUATION COMPLETE")
        print("=" * 60)
        
        # Convert to pandas for summary
        result_df = result.to_pandas()
        
        print("\nSummary Metrics (Average):")
        summary = result_df.mean(numeric_only=True)
        for metric, score in summary.items():
            print(f"  {metric:20}: {score:.4f}")
        
        print("=" * 60)
        
    except Exception as e:
        print(f"\n[ERROR] Ragas evaluation failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    # Ragas often uses nested asyncio loops, so we run it properly
    try:
        asyncio.run(run_ragas_evaluation())
    except RuntimeError:
        # If already in an event loop (e.g. some IDEs)
        loop = asyncio.get_event_loop()
        loop.run_until_complete(run_ragas_evaluation())
