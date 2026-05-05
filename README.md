# SAP RAG Chatbot

An enterprise-grade Knowledge Assistant for SAP documentation, built with FastAPI, LangChain, FAISS, and React.

## Features
- **RAG Engine**: Efficient retrieval of information from SAP PDF documents.
- **FastAPI Backend**: Robust API for ingestion and retrieval.
- **React Frontend**: Modern, responsive chat interface.
- **Evaluation**: Integrated RAGAS and LangSmith for performance monitoring.

## Setup

### Backend
1. Create a virtual environment: `python -m venv .venv`
2. Activate it: `.\.venv\Scripts\activate`
3. Install dependencies: `pip install -r backend/requirements.txt`
4. Set up `.env` with your API keys.

### Frontend
1. Navigate to frontend: `cd frontend`
2. Install dependencies: `npm install`
3. Start development server: `npm run dev`

## GitHub Push Instructions
To push this project to your GitHub repository:
1. `git init`
2. `git add .`
3. `git commit -m "Initial commit: SAP RAG Chatbot"`
4. `git branch -M main`
5. `git remote add origin https://github.com/yourusername/your-repo-name.git`
6. `git push -u origin main`
