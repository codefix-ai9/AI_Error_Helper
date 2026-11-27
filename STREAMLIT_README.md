# Streamlit Interface for AI-Based Programming Error Helper

This directory contains the standalone **Streamlit Dashboard** for the **AI-Based Programming Error Helper** project.

The Streamlit interface acts as a clean, responsive client that communicates with the **FastAPI Backend** through REST HTTP API calls. It preserves the system's architecture without duplicating or rewriting the deterministic analysis engine.

---

## 🚀 Quick Start

### 1. Requirements & Installation
Install the required Streamlit client libraries:
```bash
pip install -r requirements-streamlit.txt
```

### 2. Start the FastAPI Backend
Before analyzing code in Streamlit, start the existing FastAPI backend:
```bash
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```
*(Or use the 1-click launcher `START_PROJECT.bat` in the project root).*

### 3. Launch the Streamlit App
Double-click `RUN_STREAMLIT.bat` or run:
```bash
python -m streamlit run backend/app_streamlit.py --server.port 8501
```
The dashboard will open automatically in your browser at:
👉 **http://127.0.0.1:8501/**

---

## 🌟 Key Features

1. **Deterministic Static Analysis via FastAPI:**
   - Detects syntax errors, name errors, and logical formula errors (e.g., `PY_LOGIC_DISCOUNT_ADDITION`).
   - Connected via `POST /api/v1/analyze`.

2. **Clean Light Blue & White Professional Design:**
   - Modern typography, severity tags, and styled status banners.

3. **Fallback Transparent Mode:**
   - If cloud AI services are unavailable, displays the clean local static analysis mode banner without leaking internal errors, API keys, or exceptions.

4. **Corrected Code & Visual Diff:**
   - Shows suggested code fixes and line-by-line diffs with static verification status.

5. **History & Samples:**
   - Browse past analyses retrieved via `GET /api/v1/history`.
   - Load pre-built sample code with 1 click via `GET /api/v1/samples`.

6. **Interactive Learning:**
   - Displays debugging steps, prevention tips, key concepts, and quiz exercises when available.
