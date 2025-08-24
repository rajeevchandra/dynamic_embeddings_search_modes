# Dynamic Embeddings + Search Modes (LangChain)

Keep your RAG system fresh *and* retrieve smarter.

## Quickstart (Windows)
```
setup_venv.bat
run_all.bat
```
Open UI: http://localhost:8501 • API: http://localhost:8000/health

## Search Types
similarity, mmr, filter, hybrid, rerank

How to test this application 

# 🧠 Dynamic RAG with LangChain – How to Test Locally

This guide walks you through verifying the **Dynamic Embeddings + Multi-Search pipeline** step by step.  
You’ll use the **FastAPI backend**, **Streamlit UI**, and **Watcher** service together.

---

## ✅ 1. Health Check
Start the API (`run_api.bat` or `run_all.bat`) and open:

http://localhost:8000/health


You should see:
```json
{
  "ok": true,
  "provider": "ollama",
  "collection": "regulations",
  "embedding_model": "nomic-embed-text",
  "llm_provider": "ollama",
  "llm_model": "llama3.1"
}

✅ 2. Ingest a Document

Go to Streamlit UI → Ingest tab (http://localhost:8501).

[
  {"id": "reg1", "text": "All banks must maintain capital reserves of 10%."}
]

Click Ingest.
Expected response:

{"ok": true, "created": ["reg1"], "reembedded": [], "unchanged": [], "total": 1}

✅ 3. Update a Document

Switch to Update tab and paste:

✅ 3. Update a Document

Switch to Update tab and paste:

[
  {"id": "reg1", "text": "All banks must maintain capital reserves of 12%."}
]
Click Apply Update.

{"ok": true, "created": [], "reembedded": ["reg1"], "unchanged": [], "total": 1}

✅ 4. Ask a Question (RAG)

Go to Ask (RAG) tab and ask:

What is the required capital reserve?

Expected Answer: 12%

Expected Sources: reg1 → "All banks must maintain capital reserves of 12%."

✅ 5. Query with Different Search Types

Go to Query tab and try:

similarity → returns closest chunk

mmr → returns diverse chunks

filter → apply updated_after to get only the latest facts

hybrid → combines keyword + semantic search

rerank → reorders with a cross-encoder for precision

Example body (direct API):

{
  "query": "What is the required capital reserve?",
  "k": 5,
  "strategy": "filter",
  "updated_after": "2025-01-01"
}

✅ 6. Watcher in Action

Drop a file into watched_docs/, e.g.:

watched_docs/regulations_intro.txt

All banks must maintain capital reserves of 14%.

Watcher console will show:

[watch] new file: regulations_intro.txt
[200] {"ok": true, "created": ["regulations_intro"], ... }

✅ 7. Warm Up Models

In Stats tab, click Warm up models.
Expected response:

{"ok": true, "llm": "ready"}


This pre-loads the embedding + LLM models (Ollama or OpenAI) so the first request isn’t slow.

Key Takeaway

Static embeddings = stale snapshots

Dynamic embeddings = living knowledge

This pipeline keeps context fresh and supports multiple retrieval modes to fit different production needs.