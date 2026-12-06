# CodeInvestigate
### Agentic Framework for Evidence-Grounded Repository Understanding

CodeInvestigate analyzes Python repositories using static analysis, retrieval, call graphs, and AI-generated explanations.

## Features
- Repository scanning using Python AST
- Public GitHub repository integration
- TF-IDF and FAISS code retrieval
- Function caller and callee analysis
- Agentic investigation strategies
- Evidence validation
- Gemini AI with Ollama fallback
- Streamlit user interface

## Architecture
1. Repository Loader
2. Code Scanner
3. Graph Builder
4. Retrieval Engine
5. Investigation Agent
6. Evidence Validator
7. AI Explainer
8. Streamlit Interface

## Technology Stack
Python, Streamlit, NetworkX, FAISS, Sentence Transformers, Scikit-learn, Gemini API, Ollama, GitPython.

## Installation

Clone the repository:

    git clone https://github.com/tahoorak-s/CodeInvestigate.git
    cd CodeInvestigate

Create a virtual environment:

    python -m venv venv
    source venv/bin/activate

Install dependencies:

    pip install -r requirements.txt

## Gemini Configuration

Create a file named `.env` in the project root.

Add:

    GEMINI_API_KEY=your_actual_api_key

Never upload your actual API key to GitHub.

Ollama can be used as a local fallback.

## Run the Application

    streamlit run ui/app.py

## Investigation Strategies
- Function explanation
- Execution flow
- Caller analysis
- Dependency analysis
- Architecture overview
- Change-impact analysis
- Security-oriented code retrieval

Note: Security-oriented retrieval is not a complete vulnerability scanner.

## Evidence Validation

Validates source file existence, function locations, source snippets, and call graph relationships. It does not guarantee every natural-language AI claim.

## Retrieval Benchmark

A five-query test produced these average search times:

- TF-IDF: 0.000933 seconds
- FAISS: 0.099621 seconds

Both returned similar relevant results. Measurements exclude indexing and model loading and are limited to this small test.

## Limitations
- Structural analysis currently focuses on Python.
- Call graph accuracy depends on statically resolved relationships.
- AI explanations depend on retrieved evidence.
- Security scanning is not a dedicated vulnerability audit.

## Project Goal

To improve software repository understanding through static analysis, semantic retrieval, graph-based investigation, evidence validation, and AI explanations.
