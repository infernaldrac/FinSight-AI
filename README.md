# FinSight AI

An evidence-linked financial research dashboard for exploring company filings and earnings commentary. Built with Python, Streamlit, SQLite, Sentence Transformers and ChromaDB.

![FinSight research overview](docs/screenshots/overview.jpg)

## What it does

- Imports SEC 10-K and 10-Q filings, permitted local PDFs and transcripts, and Microsoft's official FY 2026 Q4 earnings transcript.
- Extracts text and financial table rows with year context, then indexes traceable passages.
- Retrieves evidence for research questions and abstains when retrieval fails its relevance and requested-year checks.
- Shows risk themes, possible guidance, numeric disclosures, sentiment and period comparisons.
- Offers optional FinBERT classification and Gemini summaries with citation and numeric checks.
- Exports a Word research brief.

![Research chat](docs/screenshots/research-chat.jpg)

![Risk intelligence](docs/screenshots/risk-intelligence.jpg)

## Run locally

From PowerShell in the project directory, using Python 3.13 on Windows

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m scripts.bootstrap
.\.venv\Scripts\python.exe main.py index MSFT
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the address printed by Streamlit. Select MSFT and follow the [dashboard guide](docs/user_guide.md). Bootstrap downloads public Microsoft reports and a transcript. Internet access is required for the initial model and document downloads. Without bootstrap, the fictional demo is available immediately. On macOS and Linux use `.venv/bin/python`.

Set `SEC_USER_AGENT` in `.env` to the application name and your real contact email before fetching SEC filings. Optional `GEMINI_API_KEY` enables summaries, which send the question and retrieved passages to Google. API usage may incur charges.

## Evaluation

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m scripts.evaluate_finqa --limit 100
.\.venv\Scripts\python.exe -m scripts.evaluate_finqa --limit 100 --semantic
.\.venv\Scripts\python.exe -m scripts.evaluate_microsoft
.\.venv\Scripts\python.exe -m scripts.fetch_finbert
$env:FINBERT_MODEL = "data/models/finbert"
.\.venv\Scripts\python.exe -m scripts.evaluate_finbert
```

See the [data and evaluation record](docs/real_data_review.md) for results, attribution and limitations. FinQA contains expert-annotated questions over real reports. The Microsoft reference questions are source checked and await independent human sign-off. PhraseBank overlaps FinBERT training data, so its score is a smoke check.

## Hosting

See the [deployment guide](docs/deployment.md) for Streamlit Community Cloud. Set `FINSIGHT_BOOTSTRAP=1` in the host environment to import public Microsoft documents on startup. Hosting storage can be temporary. Build the semantic index from Document library after startup.

## Architecture

```mermaid
flowchart LR
    A[Filings and transcripts] --> B[Extract and chunk]
    B --> C[SQLite catalogue]
    C --> D[Embedding model]
    D --> E[Chroma index]
    Q[Question] --> F[Retrieve and check relevance]
    E --> F
    C --> F
    F --> G[Excerpts or Gemini summary]
    G --> H[Streamlit dashboard]
    C --> I[Themes, sentiment and comparison]
    I --> H
    H --> J[Word brief]
```

The catalogue holds passage text and metadata. Rebuild the index after imports. HTML locations refer to extracted lines and headings. PDF locations refer to pages. Scanned PDFs require OCR before import.

## Limitations

Relevance gates can reject useful paraphrases or accept incidental matches. Citation and numeric checks cannot establish that a claim is entailed by its source. Risk themes and guidance use matching rules. Table extraction preserves many rows and years, but merged cells and complex layouts still require checking against the original. Sentiment describes language and does not predict returns. This project is a research aid.
