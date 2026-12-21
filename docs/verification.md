# Verification record

## Local environment

Windows, Python 3.13.3. Direct dependencies are pinned in `requirements.txt` to the versions used for verification.

## Automated checks

- `python -m pytest -q` returned **13 passed**.
- `python -m pip check` returned **No broken requirements found**.
- The Streamlit test harness navigated all seven dashboard views.
- The real `all-MiniLM-L6-v2` model indexed the five fictional passages in ChromaDB. A subsequent semantic query returned five passages.
- The index persistence test also exercises rebuilds using a deterministic test embedder. PDF page extraction and the Gemini adapter are covered by tests, with Gemini responses mocked.

## Fictional retrieval benchmark

`python evaluate.py` uses five questions with expected documents specified from the fictional source text. The keyword fallback retrieved all expected documents within its top three passages for four answerable questions, giving mean document recall of 1.0. The one unanswerable question returned no passages.

This small benchmark measures retrieval over synthetic data. It does not establish answer faithfulness, real-filing accuracy or performance on a broader dataset.

## External integrations

SEC metadata mapping is tested with a fixture. Live filing downloads require a configured contact email and network access. Gemini generation requires a user-provided API key and was not verified against a live account. FinBERT inference was not evaluated against a labeled financial dataset. No hosted deployment has been verified.

## Portfolio description

Built a Python and Streamlit financial research dashboard with SEC filing ingestion, persistent semantic retrieval, evidence-linked answers and DOCX reporting. Verified the local pipeline with 13 automated tests and a five-question fictional retrieval benchmark. The benchmark is a development check and does not represent production accuracy.
