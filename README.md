# Semantic E-Commerce Chatbot

React/Vite frontend and FastAPI backend for semantic product retrieval, authenticated customer-order lookup, and optional local Qwen3/Ollama summaries.

## Run

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn src.api.main:app --reload
```

```powershell
cd frontend
npm install
npm run dev
```

For summaries, run `ollama pull qwen3:1.7b` and `ollama serve`.
