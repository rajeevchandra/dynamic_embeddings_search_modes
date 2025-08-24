import os, datetime as dt, math, json
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import List, Dict, Tuple

from .models import IngestRequest, UpdateRequest, QueryRequest, QueryResult, AskResponse
from .store import md5, load_hashes, save_hashes

PROVIDER   = os.getenv("PROVIDER", "ollama").lower()
CHROMA_DIR = os.getenv("CHROMA_DIR", "./.chroma")
COLLECTION = os.getenv("COLLECTION", "regulations")

def _make_embeddings():
    if PROVIDER == "ollama":
        from langchain_community.embeddings import OllamaEmbeddings
        base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        model = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
        return OllamaEmbeddings(base_url=base, model=model)
    else:
        from langchain_openai import OpenAIEmbeddings
        api_key = os.getenv("OPENAI_API_KEY", "")
        model   = os.getenv("EMBED_MODEL", "text-embedding-3-small")
        return OpenAIEmbeddings(model=model, api_key=api_key)

def _make_llm():
    if PROVIDER == "ollama":
        from langchain_community.llms import Ollama
        base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        model = os.getenv("OLLAMA_LLM_MODEL", "llama3.1")
        return Ollama(base_url=base, model=model)
    else:
        from langchain_openai import ChatOpenAI
        model = os.getenv("OPENAI_LLM_MODEL", "gpt-4o-mini")
        api_key = os.getenv("OPENAI_API_KEY", "")
        return ChatOpenAI(model=model, api_key=api_key, temperature=0)

from langchain_chroma import Chroma
emb = _make_embeddings()
vdb = Chroma(collection_name=COLLECTION, embedding_function=emb, persist_directory=CHROMA_DIR)

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
llm = _make_llm()

QA_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are a precise assistant. Use ONLY the provided context. "
     "If multiple snippets conflict, choose the one with the most recent 'updated_at'. "
     "If nothing in context answers the question, say you don't know."),
    ("human",
     "Question: {question}\n\nContext (each block includes id and updated_at):\n{context}\n\n"
     "Give a concise answer and cite the source ids inline like [id=<id>].")
])

def _format_docs(docs):
    lines = []
    for d in docs:
        meta = d.metadata or {}
        uid = meta.get("id", "unknown")
        ts = meta.get("updated_at", "unknown")
        lines.append(f"[id={uid} updated_at={ts}]\n{d.page_content}")
    return "\n\n---\n\n".join(lines)

def _normalize(scores: List[float]) -> List[float]:
    if not scores:
        return scores
    mn, mx = min(scores), max(scores)
    if abs(mx-mn) < 1e-9:
        return [0.5]*len(scores)
    return [(s - mn) / (mx - mn) for s in scores]

def _bm25_scores(query: str, docs: List[str]) -> List[float]:
    try:
        from rank_bm25 import BM25Okapi
        tokenized_corpus = [doc.lower().split() for doc in docs]
        bm25 = BM25Okapi(tokenized_corpus)
        return bm25.get_scores(query.lower().split()).tolist()
    except Exception:
        return [0.0]*len(docs)

def _retrieve(query: str, k: int, where: Dict | None, strategy: str):
    strategy = (strategy or "similarity").lower()
    filter_kw = {}
    if where:
        filter_kw["filter"] = where

    if strategy in ("similarity", "filter"):
        return vdb.similarity_search_with_relevance_scores(query, k=k, **filter_kw)

    if strategy == "mmr":
        fetch_k = max(20, k*4)
        docs = vdb.max_marginal_relevance_search(query, k=k, fetch_k=fetch_k, **filter_kw)
        scored = vdb.similarity_search_with_relevance_scores(query, k=max(k, 10), **filter_kw)
        score_map = {d.metadata.get("id",""): s for d, s in scored}
        return [(d, float(score_map.get(d.metadata.get("id",""), 0.0))) for d in docs]

    if strategy == "hybrid":
        fetch_k = max(20, k*5)
        vec = vdb.similarity_search_with_relevance_scores(query, k=fetch_k, **filter_kw)
        docs = [d for d, _ in vec]
        vec_scores = [s for _, s in vec]
        bm25_scores = _bm25_scores(query, [d.page_content for d in docs])
        vec_n = _normalize(vec_scores); bm_n = _normalize(bm25_scores)
        alpha = 0.6
        blended = [(docs[i], alpha*vec_n[i] + (1-alpha)*bm_n[i]) for i in range(len(docs))]
        blended.sort(key=lambda x: x[1], reverse=True)
        return blended[:k]

    if strategy == "rerank":
        fetch_k = max(20, k*5)
        cand = vdb.similarity_search_with_relevance_scores(query, k=fetch_k, **filter_kw)
        docs = [d for d, _ in cand]
        MAX_PER_DOC = 500
        items = []
        for d in docs:
            txt = d.page_content[:MAX_PER_DOC].replace("\n"," ")
            items.append({"id": d.metadata.get("id",""), "text": txt})
        prompt = ChatPromptTemplate.from_messages([
            ("system","Score each item 0..1 for relevance to the user query. "
                      "Return ONLY compact JSON: a list of objects {id, score} sorted by score desc."),
            ("human", "Query: {query}\n\nItems: {items}")
        ])
        chain = prompt | llm | StrOutputParser()
        try:
            out = chain.invoke({"query": query, "items": json.dumps(items)}).strip()
            if "[" in out and "]" in out:
                out = out[out.find("["): out.rfind("]")+1]
            ranked = json.loads(out)
            score_map = {r.get("id",""): float(r.get("score", 0)) for r in ranked if isinstance(r, dict)}
        except Exception:
            score_map = {}
        scored = [(d, float(score_map.get(d.metadata.get("id",""), 0.0))) for d in docs]
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:k]

    return vdb.similarity_search_with_relevance_scores(query, k=k, **filter_kw)

app = FastAPI(title="Dynamic Embeddings + Search Modes (LangChain)", version="1.0.0")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"]
)

@app.get("/health")
def health():
    return {
        "ok": True,
        "provider": PROVIDER,
        "collection": COLLECTION,
        "embedding_model": os.getenv("OLLAMA_EMBED_MODEL") if PROVIDER=="ollama" else os.getenv("EMBED_MODEL"),
        "llm_provider": os.getenv("PROVIDER", "ollama"),
        "llm_model": os.getenv("OLLAMA_LLM_MODEL") if PROVIDER=="ollama" else os.getenv("OPENAI_LLM_MODEL"),
    }

@app.post("/ingest")
def ingest(req: IngestRequest):
    try:
        hashes = load_hashes()
        added, skipped = [], []
        now = dt.datetime.utcnow().isoformat() + "Z"
        for d in req.docs:
            if d.id not in hashes:
                meta = d.metadata or {}
                meta.setdefault("id", d.id)
                meta.setdefault("updated_at", now)
                vdb.add_texts(texts=[d.text], metadatas=[meta], ids=[d.id])
                hashes[d.id] = md5(d.text)
                added.append(d.id)
            else:
                skipped.append(d.id)
        save_hashes(hashes)
        return {"ok": True, "added": added, "skipped": skipped, "total": len(hashes)}
    except Exception as e:
        return JSONResponse({"ok": False, "error": str(e)}, status_code=500)

@app.post("/update")
def update(req: UpdateRequest):
    try:
        hashes = load_hashes()
        created, reembedded, unchanged = [], [], []
        now = dt.datetime.utcnow().isoformat() + "Z"
        for d in req.docs:
            new_h = md5(d.text)
            old_h = hashes.get(d.id)
            meta = d.metadata or {}
            meta.setdefault("id", d.id)
            meta["updated_at"] = now
            if old_h is None:
                vdb.add_texts(texts=[d.text], metadatas=[meta], ids=[d.id])
                hashes[d.id] = new_h; created.append(d.id)
            elif old_h != new_h:
                vdb.delete(ids=[d.id])
                vdb.add_texts(texts=[d.text], metadatas=[meta], ids=[d.id])
                hashes[d.id] = new_h; reembedded.append(d.id)
            else:
                unchanged.append(d.id)
        save_hashes(hashes)
        return {"ok": True, "created": created, "reembedded": reembedded, "unchanged": unchanged, "total": len(hashes)}
    except Exception as e:
        return JSONResponse({"ok": False, "error": str(e)}, status_code=500)

@app.post("/search", response_model=List[QueryResult])
def search(req: QueryRequest):
    try:
        where = req.where or {}
        if req.updated_after:
            where = {"$and": [where, {"updated_at": {"$gt": req.updated_after}}]} if where else {"updated_at": {"$gt": req.updated_after}}
        pairs = _retrieve(req.query, req.k, where, req.strategy or "similarity")
        out = []
        for doc, score in pairs:
            out.append(QueryResult(
                id=doc.metadata.get("id",""),
                text=doc.page_content,
                score=float(score),
                metadata=doc.metadata
            ))
        return out
    except Exception as e:
        return JSONResponse({"ok": False, "error": str(e)}, status_code=500)

@app.post("/ask", response_model=AskResponse)
def ask(req: QueryRequest):
    try:
        where = req.where or {}
        if req.updated_after:
            where = {"$and": [where, {"updated_at": {"$gt": req.updated_after}}]} if where else {"updated_at": {"$gt": req.updated_after}}
        pairs = _retrieve(req.query, req.k, where, req.strategy or "similarity")
        docs = [d for d, _ in pairs]
        context = _format_docs(docs)
        chain = QA_PROMPT | llm | StrOutputParser()
        answer = chain.invoke({"question": req.query, "context": context})
        sources = []
        for d in docs:
            meta = d.metadata or {}
            src_id = meta.get("id", "")
            updated = meta.get("updated_at")
            snippet = d.page_content[:300] + ("..." if len(d.page_content) > 300 else "")
            sources.append({"id": src_id, "updated_at": updated, "snippet": snippet})
        return AskResponse(ok=True, answer=answer, sources=sources)
    except Exception as e:
        return AskResponse(ok=False, answer="", sources=[{"error": str(e)}])

@app.post("/warmup")
def warmup():
    try:
        vdb.add_texts(texts=["warmup"], metadatas=[{"id": "warmup", "updated_at": dt.datetime.utcnow().isoformat()+"Z"}], ids=["__warmup__"])
        vdb.delete(ids=["__warmup__"])
        prompt = ChatPromptTemplate.from_messages([("human","say 'ready'")])
        out = (prompt | llm | StrOutputParser()).invoke({})
        return {"ok": True, "llm": out[:50]}
    except Exception as e:
        return JSONResponse({"ok": False, "error": str(e)}, status_code=500)
