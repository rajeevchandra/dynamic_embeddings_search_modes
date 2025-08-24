import os, json, requests, streamlit as st

API_BASE = os.getenv("API_BASE", "http://localhost:8000")

st.set_page_config(page_title="Search Modes RAG (LangChain)", layout="wide")
st.title("Search Modes over Dynamic Embeddings — LangChain")

def search_type_selector(key_prefix=''):
    return st.selectbox(
        "Search Type",
        ["similarity", "mmr", "filter", "hybrid", "rerank"],
        index=0,
        key=f"{key_prefix}_search_type"
    )

tabs = st.tabs(["Ingest", "Update", "Query", "Ask (RAG)", "Stats"])

with tabs[0]:
    st.subheader("Ingest")
    sample = [{"id":"reg1","text":"All banks must maintain capital reserves of 10%."}]
    docs_json = st.text_area("Docs JSON", json.dumps(sample, indent=2), height=200)
    if st.button("Ingest"):
        try:
            r = requests.post(f"{API_BASE}/ingest", json={"docs": json.loads(docs_json)})
            st.code(r.json())
        except Exception as e:
            st.error(str(e))

with tabs[1]:
    st.subheader("Update")
    sample = [{"id":"reg1","text":"All banks must maintain capital reserves of 12%."}]
    upd_json = st.text_area("Update JSON", json.dumps(sample, indent=2), height=200)
    if st.button("Apply Update"):
        try:
            r = requests.post(f"{API_BASE}/update", json={"docs": json.loads(upd_json)})
            st.code(r.json())
        except Exception as e:
            st.error(str(e))

with tabs[2]:
    st.subheader("Query (vector search)")
    q = st.text_input("Question", "What is the required capital reserve?")
    k = st.slider("Top K", 1, 20, 5)
    s_type = search_type_selector("q")
    col1, col2 = st.columns(2)
    updated_after = col1.text_input("updated_after (ISO, optional)", "")
    raw_where = col2.text_area("where filter JSON (optional)", "", height=80)
    if st.button("Search"):
        try:
            where = json.loads(raw_where) if raw_where.strip() else None
            payload = {"query": q, "k": k, "strategy": s_type, "updated_after": updated_after or None, "where": where}
            r = requests.post(f"{API_BASE}/search", json=payload)
            if r.headers.get("content-type","").startswith("application/json"):
                results = r.json()
            else:
                st.error("Non-JSON response from API")
                st.code(r.text[:1000]); st.stop()
            if isinstance(results, dict) and not results.get("ok", True):
                st.error(results.get("error")); st.stop()
            for row in results:
                header = f"ID: {row['id']}  •  Score: {row['score']:.4f}  •  updated: {row.get('metadata',{}).get('updated_at','?')}"
                with st.expander(header, expanded=False):
                    st.code(row["text"])
                    st.caption(row.get("metadata"))
        except Exception as e:
            st.error(str(e))

with tabs[3]:
    st.subheader("Ask a question (RAG)")
    q = st.text_input("Your question", "What is the required capital reserve?", key="ragq")
    k = st.slider("Top K (retrieval)", 1, 20, 5, key="ragk")
    s_type = search_type_selector("rag")
    col1, col2 = st.columns(2)
    updated_after = col1.text_input("updated_after (ISO, optional)", "", key="rag_after")
    raw_where = col2.text_area("where filter JSON (optional)", "", height=80, key="rag_where")
    show_chunks = st.checkbox("Show retrieved chunks", value=True)
    if st.button("Ask"):
        try:
            where = json.loads(raw_where) if raw_where.strip() else None
            payload = {"query": q, "k": k, "strategy": s_type, "updated_after": updated_after or None, "where": where}
            resp = requests.post(f"{API_BASE}/ask", json=payload)
            data = resp.json() if resp.headers.get("content-type","").startswith("application/json") else {"ok": False, "error": resp.text[:1000]}
            if not data.get("ok", True):
                st.error(f"/ask error: {data.get('error')}")
                st.stop()

            st.markdown("### Answer")
            st.write(data.get("answer",""))
            st.markdown("### Sources")
            for s in data.get("sources", []):
                with st.expander(f"Source: {s.get('id','')}  •  updated: {s.get('updated_at','?')}", expanded=False):
                    st.code(s.get("snippet",""))

            if show_chunks:
                st.markdown("### Retrieved Chunks")
                sr = requests.post(f"{API_BASE}/search", json=payload)
                chunks = sr.json() if sr.headers.get("content-type","").startswith("application/json") else []
                for row in chunks:
                    with st.expander(f"ID: {row['id']}  •  Score: {row['score']:.4f}  •  updated: {row.get('metadata',{}).get('updated_at','?')}", expanded=False):
                        st.code(row["text"])
                        st.caption(row.get("metadata"))
        except Exception as e:
            st.error(str(e))

with tabs[4]:
    st.subheader("Stats")
    if st.button("Warm up models"):
        try:
            st.code(requests.post(f"{API_BASE}/warmup").json())
        except Exception as e:
            st.error(str(e))
