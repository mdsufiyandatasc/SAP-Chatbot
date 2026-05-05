# SAP Knowledge Assistant Evaluation

This directory contains scripts for evaluating the performance and accuracy of the SAP RAG pipeline.

## 1. LangSmith Evaluation (Heuristic-based)
Uses custom heuristic evaluators (keyword overlap, groundedness markers, etc.) and logs results to LangSmith.

**Run:**
```bash
cd backend
python -m evaluation.run_evaluation
```

## 2. RAGAS Evaluation (LLM-based)
Uses the RAGAS framework to compute deep metrics:
- **Faithfulness**: Is the answer derived solely from the retrieved context?
- **Answer Relevance**: Does the answer address the question?
- **Context Recall**: Does the context contain the expected answer?
- **Context Precision**: Is the retrieved context relevant to the question?

**Run:**
```bash
cd backend
python -m evaluation.ragas_eval
```

Results are saved as a CSV file in the `evaluation/` directory with a timestamp.

## 3. Dataset
The evaluation dataset is defined in `evaluation/dataset.py`. You can modify `EVALUATION_EXAMPLES` to add more test cases.
