"""FinSight AI Streamlit dashboard."""
import os
from collections import Counter

import pandas as pd
import plotly.express as px
import streamlit as st

from finsight.config import COMPANIES
from finsight.demo import DEMO_NAME, seed_demo
from finsight.ingestion import SecClient, import_upload
from finsight.intelligence import compare, guidance_statements, numeric_facts, risk_themes, sentiment
from finsight.rag import answer
from finsight.reporting import make_report
from finsight.search import index_company
from finsight.storage import chunks_for, documents
from finsight.transcripts import import_msft_transcript

st.set_page_config(page_title="FinSight AI", page_icon="📊", layout="wide")
st.markdown("""<style>
.block-container {max-width: 1250px; padding-top: 2rem;}
[data-testid="stMetric"] {border:1px solid #34445a44; border-radius:12px; padding:14px;}
.brand {font-size:2.5rem; font-weight:750; letter-spacing:-.06em; color:#168b87;}
</style>""", unsafe_allow_html=True)
seed_demo()
if os.getenv("FINSIGHT_BOOTSTRAP") == "1" and not st.session_state.get("bootstrap_attempted"):
    st.session_state["bootstrap_attempted"] = True
    try:
        from scripts.bootstrap import bootstrap
        with st.spinner("Loading public Microsoft documents…"):
            bootstrap()
    except Exception as exc:
        st.warning(f"Public document import failed. Restart the app to retry. {exc}")
names = {"DEMO": DEMO_NAME, **{t: n for t, (_, n) in COMPANIES.items()}}
st.sidebar.markdown("## FinSight AI")
company_options = list(names)
default_company = company_options.index("MSFT") if documents("MSFT") else 0
ticker = st.sidebar.selectbox("Company", company_options, index=default_company,
                              format_func=lambda t: f"{t} · {names[t]}")
page = st.sidebar.radio("Workspace", ["Overview", "Document library", "Research chat", "Risk intelligence",
                                      "Sentiment", "Period comparison", "Research brief"])
docs = documents(ticker)
chunks = sorted(chunks_for(ticker), key=lambda c: (c["document_id"], c["chunk_index"]))
lookup = {d["id"]: d for d in docs}
st.sidebar.caption("Financial research workspace · v1.0")


def source(chunk):
    doc = lookup.get(chunk["document_id"])
    if not doc:
        return
    label = f'{doc["form"]} · {doc["filing_date"]} · {chunk["section"]} · {chunk["location"]}'
    st.caption(label)
    if doc.get("source_url"):
        st.link_button("Open original filing", doc["source_url"])


def require_docs():
    if not docs:
        st.info("No documents yet. Open Document library to fetch or import a document.")
        st.stop()


st.markdown('<div class="brand">FinSight AI</div>', unsafe_allow_html=True)
st.caption(f"{names[ticker]}  ·  {page}")
if ticker == "DEMO":
    st.info("Fictional demonstration data. Select a listed company and fetch SEC filings for real research.")

if page == "Overview":
    st.header("Research overview")
    a, b, c = st.columns(3)
    a.metric("Documents", len(docs))
    b.metric("Passages", len(chunks))
    c.metric("Risk themes", len({r["theme"] for r in risk_themes(chunks)}))
    st.subheader("Recent documents")
    if docs:
        st.dataframe([{k: d.get(k, "") for k in ("form", "filing_date", "period_end", "source_type", "status")}
                      for d in docs], width="stretch", hide_index=True)
    else:
        st.info("Add a filing in Document library to begin.")
    st.subheader("Research workflow")
    st.write("1. Select a company and import documents.\n2. Build the semantic index in Document library.\n3. Ask questions and inspect supporting passages.\n4. Compare periods and export a brief.")

elif page == "Document library":
    st.header("Document library")
    if docs:
        for d in docs:
            with st.expander(f'{d["form"]} · {d["filing_date"]} · {d["source_type"]}'):
                if d.get("title"):
                    st.write(d["title"])
                st.write(f'Passages: {d["chunk_count"]}  ·  Status: {d["status"]}')
                if d.get("source_url"):
                    st.link_button("Open original filing", d["source_url"])
    if ticker != "DEMO":
        if ticker == "MSFT":
            st.subheader("Microsoft earnings call")
            st.caption("Import the FY 2026 Q4 transcript from Microsoft Investor Relations for local research.")
            if st.button("Import official transcript"):
                try:
                    with st.spinner("Importing transcript…"):
                        transcript = import_msft_transcript()
                    st.success(f'Imported {transcript["chunk_count"]} passages. Refresh the index below.')
                except Exception as exc:
                    st.error(f"Transcript import failed: {exc}")
        st.subheader("Fetch SEC filings")
        limit = st.number_input("Number of recent 10-K and 10-Q filings", 1, 10, 2)
        if st.button("Fetch filings"):
            try:
                with st.spinner("Downloading and processing filings…"):
                    result = SecClient().ingest(ticker, int(limit))
                st.success(f"Processed {len(result)} filings.")
                st.rerun()
            except Exception as exc:
                st.error(f"Filing import failed: {exc}")
        st.subheader("Import a permitted document")
        upload = st.file_uploader("PDF or UTF-8 transcript", type=["pdf", "txt"])
        title = st.text_input("Document title")
        day = st.date_input("Document date")
        permitted = st.checkbox("I have permission to use this document.")
        if st.button("Import document", disabled=not (upload and title.strip() and permitted)):
            try:
                import_upload(ticker, upload.getvalue(), upload.name.rsplit(".", 1)[-1].lower(), title, day.isoformat())
                st.success("Document processed.")
                st.rerun()
            except Exception as exc:
                st.error(f"Import failed: {exc}")
    st.subheader("Semantic index")
    st.caption("The first build downloads the embedding model and may take several minutes.")
    if st.button("Build or refresh index", disabled=not chunks):
        try:
            with st.spinner("Embedding passages…"):
                count = index_company(ticker)
            st.success(f"Indexed {count} passages.")
        except Exception as exc:
            st.error(f"Index build failed: {exc}")

elif page == "Research chat":
    st.header("Evidence-based research")
    require_docs()
    use_gemini = st.checkbox("Generate a summary with Gemini", value=False,
                             disabled=not bool(os.getenv("GEMINI_API_KEY")),
                             help="Requires an API key. Retrieved passages are sent to Google when enabled.")
    st.caption("Without Gemini, results are verbatim excerpts. Keyword search is used until a semantic index is built.")
    question = st.text_input("Ask a question", placeholder="What risks affect demand?")
    if st.button("Research", disabled=not question.strip()):
        try:
            with st.spinner("Retrieving evidence…"):
                result = answer(ticker, question, use_gemini)
            st.caption(f'Retrieval: {result["method"]}')
            if result["abstained"]:
                st.warning("The available evidence is insufficient to answer this question.")
            for claim in result["claims"]:
                st.write(claim["text"] + " " + " ".join(f"[{r}]" for r in claim["citations"]))
            for i, chunk in enumerate(result["evidence"], 1):
                with st.expander(f"Evidence [{i}]"):
                    st.write(chunk["text"])
                    source(chunk)
        except Exception as exc:
            st.error(f"Research failed: {exc}")

elif page == "Risk intelligence":
    st.header("Risk intelligence")
    require_docs()
    risks = risk_themes(chunks)
    st.caption("Keyword-matched themes. Mentions may include context beyond a specific risk disclosure.")
    counts = Counter(r["theme"] for r in risks)
    if counts:
        st.plotly_chart(px.bar(pd.DataFrame(counts.items(), columns=["Theme", "Passages"]),
                              x="Theme", y="Passages"), width="stretch")
        selected = st.selectbox("Theme", sorted(counts))
        for r in [r for r in risks if r["theme"] == selected][:15]:
            with st.expander(f'{r["location"]} · {lookup[r["document_id"]]["filing_date"]}'):
                st.write(r["excerpt"])
                source(next(c for c in chunks if c["id"] == r["chunk_id"]))
    else:
        st.info("No matching themes found.")
    with st.expander("Extracted numeric disclosures"):
        facts = numeric_facts(chunks)
        for f in facts[:20]:
            st.write(f['value'], "·", f['excerpt'])
    with st.expander("Potential guidance statements"):
        for g in guidance_statements(chunks)[:20]:
            st.write(g["text"])
            source(next(c for c in chunks if c["id"] == g["chunk_id"]))

elif page == "Sentiment":
    st.header("Management commentary sentiment")
    require_docs()
    use_finbert = st.checkbox("Use FinBERT", help="Downloads a model on first use. The default is a simple word-count heuristic.")
    if st.button("Analyse commentary"):
        try:
            with st.spinner("Analysing commentary…"):
                results = sentiment(chunks, use_finbert)
            if not results:
                st.info("No management commentary matched the selection rules.")
            else:
                frame = pd.DataFrame([{"Date": lookup[r["document_id"]]["filing_date"], "Label": r["label"]} for r in results])
                st.plotly_chart(px.histogram(frame, x="Date", color="Label", barmode="group"), width="stretch")
                for r in results[:20]:
                    with st.expander(f'{r["label"].title()} · {r["method"]}'):
                        st.write(r["excerpt"])
                        source(next(c for c in chunks if c["id"] == r["chunk_id"]))
        except Exception as exc:
            st.error(f"Analysis failed: {exc}")
    st.caption("Sentiment describes language in selected passages. It is not a forecast or investment signal.")

elif page == "Period comparison":
    st.header("Period comparison")
    require_docs()
    form = st.selectbox("Document type", sorted({d["form"] for d in docs}))
    choices = [d for d in docs if d["form"] == form]
    labels = {d["id"]: f'{d["filing_date"]} · {d["form"]}' for d in choices}
    if len(choices) < 2:
        st.info("Two documents of the same type are required.")
    else:
        old = st.selectbox("Earlier document", list(labels)[1:], format_func=labels.get)
        new = st.selectbox("Later document", [i for i in labels if i != old and lookup[i]["filing_date"] > lookup[old]["filing_date"]], format_func=labels.get) if any(d["filing_date"] > lookup[old]["filing_date"] for d in choices) else None
        if new:
            result = compare([c for c in chunks if c["document_id"] == old], [c for c in chunks if c["document_id"] == new])
            st.write("Added themes", result["added_themes"] or "None")
            st.write("Removed themes", result["removed_themes"] or "None")
            st.write("Shared themes", result["shared_themes"] or "None")
            st.metric("Identical passage sequence similarity", f'{result["chunk_similarity"]:.1%}')
            st.caption("Theme changes reflect keyword matches. Passage similarity uses exact text fingerprints and is sensitive to formatting.")
            with st.expander("Changed wording excerpts"):
                st.write("Added wording")
                for sentence in result["added_sentences"]:
                    st.write(sentence)
                st.write("Removed wording")
                for sentence in result["removed_sentences"]:
                    st.write(sentence)
        else:
            st.info("No later document is available for this selection.")

elif page == "Research brief":
    st.header("Research brief")
    require_docs()
    st.write("Export a Word brief containing matched risk themes, commentary and source references.")
    st.download_button("Download research brief", make_report(names[ticker], docs, chunks),
                       file_name=f"FinSight-{ticker}-brief.docx",
                       mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")

st.divider()
st.caption("Research aid only. Verify statements against original documents. Generated summaries may contain errors.")
