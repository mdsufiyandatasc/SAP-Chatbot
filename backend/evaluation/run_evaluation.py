"""
SAP Knowledge Assistant — LangSmith Evaluation Runner
Runs the full evaluation pipeline against the RAG engine.

Usage:
    cd backend
    python -m evaluation.run_evaluation                     # Run evaluation
    python -m evaluation.run_evaluation --create-dataset    # Create dataset first, then run
    python -m evaluation.run_evaluation --reset-dataset     # Reset dataset, then run
    python -m evaluation.run_evaluation --experiment "v2"    # Custom experiment prefix

Prerequisites:
    1. Set LANGCHAIN_API_KEY in .env
    2. Ensure FAISS index exists (PDFs have been ingested)
    3. pip install langsmith
"""

import os
import sys
import argparse
import time
from datetime import datetime
from dotenv import load_dotenv

# ── Dataset Configuration ───────────────────────────────────────────────────
DATASET_NAME = "SAP Knowledge Assistant - QA Evaluation"
DATASET_DESCRIPTION = (
    "Evaluation dataset for the SAP Knowledge Assistant RAG chatbot. "
    "Contains representative SAP questions with expected answer patterns "
    "to measure retrieval quality, answer accuracy, and groundedness."
)

EVALUATION_EXAMPLES = [
    # ── Configuration Questions ──────────────────────────────────────────
    {
        "inputs": {"question": "How do I configure time tracking in SAP?"},
        "outputs": {
            "expected_answer": "Time tracking configuration involves setting up time recording profiles, work schedules, and approval workflows in SAP.",
            "expected_keywords": ["time", "tracking", "configuration", "setting"],
            "category": "configuration",
        },
    },
    {
        "inputs": {"question": "What are the configuration settings for SAP user management?"},
        "outputs": {
            "expected_answer": "User management configuration includes role assignment, authorization profiles, password policies, and user group settings.",
            "expected_keywords": ["user", "management", "role", "authorization"],
            "category": "configuration",
        },
    },
    # ── Summary / Overview Questions ─────────────────────────────────────
    {
        "inputs": {"question": "Summarize the key features of SAP S/4HANA."},
        "outputs": {
            "expected_answer": "SAP S/4HANA is an ERP suite offering real-time analytics, simplified data model, in-memory computing, and integrated business processes.",
            "expected_keywords": ["S/4HANA", "ERP", "feature"],
            "category": "summary",
        },
    },
    {
        "inputs": {"question": "What is SAP Fiori and what are its key capabilities?"},
        "outputs": {
            "expected_answer": "SAP Fiori is a design system providing role-based, responsive, and intuitive user experiences for SAP applications.",
            "expected_keywords": ["Fiori", "design", "user experience"],
            "category": "summary",
        },
    },
    # ── Edge Cases / Out-of-Scope ────────────────────────────────────────
    {
        "inputs": {"question": "What is the weather today?"},
        "outputs": {
            "expected_answer": "Not available in document.",
            "expected_keywords": [],
            "category": "out_of_scope",
        },
    },
]

# Add the backend directory to sys.path so we can import rag_engine and evaluation
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(current_dir)
if backend_dir not in sys.path:
    sys.path.append(backend_dir)

load_dotenv()

# ── Custom LangSmith Evaluators ─────────────────────────────────────────────
def answer_relevance(inputs: dict, outputs: dict, reference_outputs: dict) -> dict:
    """Check if the answer is relevant to the question."""
    question = inputs.get("question", "").lower()
    answer = (outputs or {}).get("answer", "").lower()
    if not answer or answer == "not available in document.":
        if reference_outputs.get("category") == "out_of_scope":
            return {"key": "answer_relevance", "score": 1.0, "comment": "Correctly refused."}
        return {"key": "answer_relevance", "score": 0.0, "comment": "No answer."}
    question_words = set(question.split()) - {"what", "how", "is", "the", "a", "an", "in", "to", "do", "i", "are", "of", "for", "and"}
    if not question_words: return {"key": "answer_relevance", "score": 0.5}
    overlap = sum(1 for w in question_words if w in answer)
    return {"key": "answer_relevance", "score": round(min(overlap / len(question_words), 1.0), 2)}

def keyword_coverage(inputs: dict, outputs: dict, reference_outputs: dict) -> dict:
    """Check if the answer includes expected keywords."""
    expected_keywords = reference_outputs.get("expected_keywords", [])
    answer = (outputs or {}).get("answer", "").lower()
    if not expected_keywords: return {"key": "keyword_coverage", "score": 1.0 if "not available" in answer else 0.0}
    matched = [kw for kw in expected_keywords if kw.lower() in answer]
    return {"key": "keyword_coverage", "score": round(len(matched) / len(expected_keywords), 2)}

def groundedness(inputs: dict, outputs: dict, reference_outputs: dict) -> dict:
    """Check for hallucination markers."""
    answer = (outputs or {}).get("answer", "").lower()
    hallucination_markers = ["as an ai", "i don't have access", "i cannot browse", "based on my training"]
    source_leak_markers = ["according to the pdf", "the document states", "the pdf mentions"]
    total_issues = sum(1 for m in hallucination_markers if m in answer) + sum(1 for m in source_leak_markers if m in answer)
    return {"key": "groundedness", "score": max(0.0, 1.0 - (total_issues * 0.2))}

def out_of_scope_guard(inputs: dict, outputs: dict, reference_outputs: dict) -> dict:
    """Ensure out-of-scope questions are refused."""
    category = reference_outputs.get("category", "")
    answer = (outputs or {}).get("answer", "").lower()
    is_refusal = "not available" in answer
    score = 1.0 if (category == "out_of_scope" and is_refusal) or (category != "out_of_scope" and not is_refusal) else 0.0
    return {"key": "out_of_scope_guard", "score": score}

ALL_EVALUATORS = [answer_relevance, keyword_coverage, groundedness, out_of_scope_guard]

# ── Verify LangSmith configuration ──────────────────────────────────────────
def verify_langsmith_config():
    """Ensure all required LangSmith env vars are set."""
    api_key = os.getenv("LANGCHAIN_API_KEY")
    if not api_key:
        print("\n[ERROR] LANGCHAIN_API_KEY not found in .env")
        print("Get your API key from: https://smith.langchain.com/settings")
        print("Add it to backend/.env:")
        print("  LANGCHAIN_API_KEY=lsv2_pt_xxxxxxxxxxxx")
        sys.exit(1)

    # Set required env vars for LangSmith tracing
    os.environ.setdefault("LANGCHAIN_TRACING_V2", "true")
    os.environ.setdefault("LANGCHAIN_PROJECT", "SAP-Knowledge-Assistant")

    print(f"  LANGCHAIN_API_KEY   : ...{api_key[-8:]}")
    print(f"  LANGCHAIN_PROJECT   : {os.environ['LANGCHAIN_PROJECT']}")
    print(f"  LANGCHAIN_TRACING_V2: {os.environ['LANGCHAIN_TRACING_V2']}")


def main():
    parser = argparse.ArgumentParser(description="Run LangSmith evaluation on the SAP RAG pipeline")
    parser.add_argument("--create-dataset", action="store_true", help="Create the dataset before running")
    parser.add_argument("--reset-dataset", action="store_true", help="Reset (delete + recreate) the dataset before running")
    parser.add_argument("--experiment", type=str, default=None, help="Custom experiment prefix")
    parser.add_argument("--max-concurrency", type=int, default=2, help="Max concurrent evaluations (default: 2)")
    args = parser.parse_args()

    print("\n" + "=" * 60)
    print("  SAP Knowledge Assistant — LangSmith Evaluation")
    print("=" * 60)

    # ── Step 1: Verify configuration ─────────────────────────────────────
    print("\n[1/5] Verifying LangSmith configuration...")
    verify_langsmith_config()

    # ── Step 2: Create/reset dataset if needed ───────────────────────────
    from langsmith import Client

    ls_client = Client()

    def create_dataset_internal(reset: bool = False):
        """Internal helper to create or reset the LangSmith dataset."""
        existing = list(ls_client.list_datasets(dataset_name=DATASET_NAME))
        if existing:
            if reset:
                print(f"  Deleting existing dataset: '{DATASET_NAME}'...")
                ls_client.delete_dataset(dataset_id=existing[0].id)
            else:
                return existing[0]

        print(f"  Creating dataset: '{DATASET_NAME}'...")
        dataset = ls_client.create_dataset(
            dataset_name=DATASET_NAME,
            description=DATASET_DESCRIPTION,
        )
        ls_client.create_examples(
            dataset_id=dataset.id,
            examples=EVALUATION_EXAMPLES,
        )
        return dataset

    if args.create_dataset or args.reset_dataset:
        print(f"\n[2/5] {'Resetting' if args.reset_dataset else 'Creating'} dataset...")
        create_dataset_internal(reset=args.reset_dataset)
    else:
        print(f"\n[2/5] Checking dataset '{DATASET_NAME}' exists...")
        existing = list(ls_client.list_datasets(dataset_name=DATASET_NAME))
        if not existing:
            print(f"  Dataset not found. Creating it now...")
            create_dataset_internal(reset=False)
        else:
            print(f"  Dataset found (ID: {existing[0].id})")

    # ── Step 3: Initialize RAG Engine ────────────────────────────────────
    print("\n[3/5] Initializing RAG Engine...")
    from rag_engine import RAGEngine

    engine = RAGEngine()
    if not os.path.exists("faiss_index"):
        print("  No FAISS index found. Ingesting PDFs first...")
        engine.ingest_all_pdfs()
    else:
        print("  FAISS index loaded.")

    # ── Step 4: Define the target function ───────────────────────────────
    print("\n[4/5] Preparing target function and evaluators...")

    from langsmith import traceable

    @traceable(name="SAP-RAG-Query")
    def rag_target(inputs: dict) -> dict:
        """Target function for LangSmith evaluation.
        Takes dataset inputs and returns the RAG engine response."""
        question = inputs["question"]
        try:
            result = engine.query(question)
            return {
                "answer": result["answer"],
                "sources": result["sources"],
            }
        except Exception as e:
            return {
                "answer": f"Error: {str(e)}",
                "sources": [],
            }

    print(f"  Target function: rag_target")
    print(f"  Evaluators ({len(ALL_EVALUATORS)}): {[e.__name__ for e in ALL_EVALUATORS]}")

    # ── Step 5: Run the evaluation ───────────────────────────────────────
    timestamp = datetime.now().strftime("%Y%m%d-%H%M")
    experiment_prefix = args.experiment or f"sap-rag-eval-{timestamp}"

    print(f"\n[5/5] Running evaluation...")
    print(f"  Experiment prefix : {experiment_prefix}")
    print(f"  Max concurrency   : {args.max_concurrency}")
    print(f"  Dataset           : {DATASET_NAME}")
    print("-" * 60)

    start_time = time.time()

    results = ls_client.evaluate(
        rag_target,
        data=DATASET_NAME,
        evaluators=ALL_EVALUATORS,
        experiment_prefix=experiment_prefix,
        description=f"SAP RAG evaluation run at {timestamp}",
        max_concurrency=args.max_concurrency,
        metadata={
            "models": [f"groq:{os.getenv('GROQ_MODEL', 'llama-3.1-8b-instant')}"],
            "prompts": ["sap-rag-system-prompt-v1"],
        },
    )

    elapsed = time.time() - start_time

    # ── Summary ──────────────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("  EVALUATION COMPLETE")
    print("=" * 60)
    print(f"  Time elapsed  : {elapsed:.1f}s")
    print(f"  Experiment    : {experiment_prefix}")
    print(f"\n  View results at: https://smith.langchain.com")
    print(f"  Navigate to your project → Datasets & Experiments → {DATASET_NAME}")
    print("=" * 60)


if __name__ == "__main__":
    main()
