# FinSight AI

FinSight AI is a Streamlit workspace for researching public company filings and earnings calls. It brings document ingestion, evidence retrieval, financial commentary analysis, period comparison, and report export into one interface.

![FinSight AI research overview](docs/screenshots/overview.jpg)

## Project highlights

- **Real financial data** — Import SEC 10-K and 10-Q filings, Microsoft Investor Relations annual reports and the FY 2026 Q4 earnings transcript. Local PDFs and text transcripts are also supported.
- **Document processing** — Extract text and table rows, preserve recognizable year headings, and split documents into traceable passages stored in SQLite.
- **Evidence retrieval** — Index passages with Sentence Transformers and ChromaDB. Keyword retrieval remains available without an index. Research chat checks relevance and explicitly requested years before returning evidence.
- **Financial analysis** — Explore matching risk themes, potential guidance, numeric disclosures, commentary sentiment, and changes between filings.
- **Optional models** — FinBERT classifies commentary. Gemini can summarize retrieved passages with citation and numeric checks.
- **Reporting** — Export a Word research brief with source references.

## Architecture

```mermaid
flowchart LR
    A[Filings and transcripts] --> B[Extract tables and text]
    B --> C[Chunk and store in SQLite]
    C --> D[Sentence Transformers]
    D --> E[ChromaDB index]
    Q[Research question] --> F[Retrieve and check evidence]
    E --> F
    C --> F
    F --> G[Source excerpts or Gemini summary]
    C --> H[Themes, sentiment and comparisons]
    G --> I[Streamlit dashboard]
    H --> I
    I --> J[Word research brief]
```

## Results and metrics

### Retrieval on real financial reports

The [FinQA dataset](https://finqasite.github.io/) contains expert-annotated financial questions and evidence. The project evaluated a deterministic sample of 100 public test examples using seed 42. Retrieval was limited to each question's source report.

| Method | Mean evidence recall@5 | Questions returning passages | Sample |
| --- | ---: | ---: | ---: |
| Keyword retrieval | 54.2% | 75 | 100 |
| Semantic retrieval with relevance checks | 54.2% | 73 | 100 |

Recall@5 is the fraction of annotated evidence passages retrieved in the top five, averaged across questions. The two methods tied on this sample. Passage return counts do not establish answer correctness or abstention accuracy. The benchmark does not measure end-to-end generated-answer accuracy.

### FinBERT sentiment

FinBERT classifies positive, neutral, and negative financial language. The evaluation uses a balanced sample of 60 human-labeled Financial PhraseBank AllAgree sentences, with 20 examples per class and seed 42. Model results are recorded in the evaluation section below.

| Metric | Result |
| --- | ---: |
| Accuracy | 100.0% (60/60) |
| Macro F1 | 1.000 |
| Positive precision / recall | 1.000 / 1.000 |
| Neutral precision / recall | 1.000 / 1.000 |
| Negative precision / recall | 1.000 / 1.000 |

The confusion matrix contained 20 correct predictions per class and zero errors. This small, balanced sample can overlap model training data.

FinBERT was trained on PhraseBank, so this is an inference smoke check with potential training overlap. It cannot establish independent generalization to earnings calls. See the [model card](https://huggingface.co/ProsusAI/finbert) and [PhraseBank dataset](https://huggingface.co/datasets/takala/financial_phrasebank).

### Verification and data coverage

| Check | Result |
| --- | --- |
| Automated tests | 16 passed |
| Local Microsoft catalogue | 5 documents, 1,622 passages |
| Real sources | Two Microsoft IR annual reports, one SEC 10-K, one SEC 10-Q, one earnings transcript |
| Microsoft reference retrieval | 2/6 expected values found in the top five passages |
| Microsoft reference review | 6 source-checked questions, independent human sign-off pending |

The local catalogue is generated from downloaded sources and is not included in the repository. The bootstrap imports the two Microsoft IR reports and transcript. SEC downloads can add further filings. The Microsoft check looks for the expected number in retrieved text and does not verify the answer or its year. Its low hit rate highlights a retrieval limitation. See the [data and evaluation record](docs/real_data_review.md) for provenance and limitations.

## Run locally

On Windows, open PowerShell in the project directory and use Python 3.13.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m scripts.bootstrap
.\.venv\Scripts\python.exe main.py index MSFT
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the URL printed by Streamlit. Select **MSFT** in the sidebar. In **Research chat**, ask a question such as “What drove revenue growth?” and expand the evidence to inspect its source. Use **Risk intelligence**, **Sentiment**, **Period comparison**, and **Research brief** to explore the remaining views.

The first document and model downloads require internet access. Without bootstrap, the fictional demonstration dataset is available. On macOS and Linux use `.venv/bin/python`.

Set `SEC_USER_AGENT` in `.env` to your application name and real contact email before fetching SEC filings. The optional `GEMINI_API_KEY` enables generated summaries. Enabling this feature sends the question and retrieved passages to Google and may incur API charges.

## Reproduce the evaluations

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m scripts.evaluate_finqa --limit 100
.\.venv\Scripts\python.exe -m scripts.evaluate_finqa --limit 100 --semantic
.\.venv\Scripts\python.exe -m scripts.evaluate_microsoft
.\.venv\Scripts\python.exe -m scripts.fetch_finbert
$env:FINBERT_MODEL = "data/models/finbert"
.\.venv\Scripts\python.exe -m scripts.evaluate_finbert
```

The FinQA scripts download the public test set and save results under `data/evaluation/`. Microsoft reference evaluation checks whether expected values occur in retrieved passages. FinBERT evaluation reports accuracy, macro F1, per-class metrics, and a confusion matrix.

## Dashboard screenshots

### Research chat

![Research chat dashboard](docs/screenshots/research-chat.jpg)

### Risk intelligence

![Risk intelligence dashboard](docs/screenshots/risk-intelligence.jpg)

## Deployment

Follow the [Streamlit Community Cloud deployment guide](docs/deployment.md). Set `FINSIGHT_BOOTSTRAP=1` in the host environment to import public Microsoft documents on startup. Build the semantic index in **Document library** after startup. Hosted storage may be temporary. No live hosted URL has been verified.

## Limitations

Retrieval checks can reject paraphrases or accept incidental matches. Citation and numeric checks cannot prove that a generated claim is supported by its source. Risk themes and guidance use matching rules. Complex tables and merged cells require checking against the original report. Sentiment describes language and does not predict investment returns.

FinSight AI is a research aid. Verify financial figures and conclusions against the original filings.
