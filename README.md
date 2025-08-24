# 🧠 Dynamic RAG with LangChain  
[![LangChain](https://img.shields.io/badge/LangChain-Embeddings-blue)](https://www.langchain.com/)  
[![FastAPI](https://img.shields.io/badge/API-FastAPI-green)](https://fastapi.tiangolo.com/)  
[![Streamlit](https://img.shields.io/badge/UI-Streamlit-red)](https://streamlit.io/)  
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)  

> **Dynamic Embeddings + Multi-Search Modes** for smarter Retrieval-Augmented Generation (RAG).  
> Keep your context fresh and test multiple retrieval strategies in one pipeline.  

---

## 🚀 Quickstart (Windows)  
```bash
setup_venv.bat
run_all.bat
```

- **UI:** [http://localhost:8501](http://localhost:8501)  
- **API health:** [http://localhost:8000/health](http://localhost:8000/health)  

---

## 🔍 Search Modes Supported  
- **similarity** → nearest neighbor search  
- **mmr** → diverse but relevant chunks  
- **filter** → apply metadata constraints  
- **hybrid** → keyword + semantic search  
- **rerank** → cross-encoder reordering  

📊 *Diagram: Search Strategies Flow*  
(Add diagram here → `docs/Search_Types_Flow.png`)  

---

## ✅ How to Test Locally  

### 1. Health Check  
Run `run_api.bat` or `run_all.bat`, then open:  
```
http://localhost:8000/health
```

Expected response:  
```json
{
  "ok": true,
  "provider": "ollama",
  "collection": "regulations",
  "embedding_model": "nomic-embed-text",
  "llm_provider": "ollama",
  "llm_model": "llama3.1"
}
```

---

### 2. Ingest a Document  
Go to **Streamlit UI → Ingest tab**:  
```json
[{"id": "reg1", "text": "All banks must maintain capital reserves of 10%."}]
```

Expected:  
```json
{"ok": true, "created": ["reg1"], "reembedded": [], "unchanged": [], "total": 1}
```

---

### 3. Update a Document  
```json
[{"id": "reg1", "text": "All banks must maintain capital reserves of 12%."}]
```

Expected:  
```json
{"ok": true, "created": [], "reembedded": ["reg1"], "unchanged": [], "total": 1}
```

---

### 4. Ask a Question (RAG)  
> **Query**: What is the required capital reserve?  

**Expected Answer**: `12%`  
**Source**: `reg1`  

---

### 5. Query with Search Modes  
Example direct API call:  
```json
{
  "query": "What is the required capital reserve?",
  "k": 5,
  "strategy": "filter",
  "updated_after": "2025-01-01"
}
```

- **similarity** → closest chunk  
- **mmr** → diverse chunks  
- **filter** → metadata filtering  
- **hybrid** → keyword + semantic  
- **rerank** → cross-encoder for precision  

---

### 6. Watcher in Action  
Drop a file into `watched_docs/`:  
```
watched_docs/regulations_intro.txt
```

File content:  
```
All banks must maintain capital reserves of 14%.
```

Watcher logs:  
```
[watch] new file: regulations_intro.txt
[200] {"ok": true, "created": ["regulations_intro"], ... }
```

---

### 7. Warm Up Models  
From **Stats tab**, click *Warm up models*.  

Expected:  
```json
{"ok": true, "llm": "ready"}
```

This preloads embeddings + LLMs so your first request isn’t slow.  

---

## 📌 Key Takeaways  
- **Static embeddings** = stale snapshots  
- **Dynamic embeddings** = living knowledge  

This pipeline:  
✅ Keeps your RAG context up to date  
✅ Lets you choose the right retrieval strategy for each use case  

---

## 📂 Project Structure  
```
├── api/                 # FastAPI backend  
├── ui/                  # Streamlit frontend  
├── watcher/             # File watcher for dynamic ingestion  
├── scripts/             # Batch scripts (setup, run_all, etc.)  
├── watched_docs/        # Drop new files here for ingestion  
└── README.md            # This file  
```

---

## 📜 License  
MIT License. See [LICENSE](LICENSE).  

---

👉 Want to try the **full code base**? Clone this repo and run it locally:  
```bash
git clone https://github.com/yourname/dynamic-rag-langchain.git
cd dynamic-rag-langchain
setup_venv.bat
run_all.bat
```
