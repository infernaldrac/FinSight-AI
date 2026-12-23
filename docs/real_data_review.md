# Real data and evaluation

The bootstrap imports Microsoft's [2024](https://www.microsoft.com/investor/reports/ar24/download-center/) and [2025](https://www.microsoft.com/investor/reports/ar25/download-center/) annual reports and its [FY 2026 Q4 earnings call](https://www.microsoft.com/en-us/investor/events/fy-2026/earnings-fy-2026-q4). These source documents are downloaded locally. SEC filings can also be fetched using the dashboard.

## Evaluation

FinQA by Chen et al. contains expert-annotated questions and supporting evidence over real financial reports. The [dataset](https://finqasite.github.io/) is distributed under CC BY 4.0. `python -m scripts.evaluate_finqa --limit 100 --semantic` measures passage recall after relevance filtering within each report. Omit `--semantic` for keyword retrieval. The deterministic sample uses seed 42.

On the 100-example semantic run, mean evidence recall at five was 0.542 and 73 questions returned passages. This is a retrieval check within individual reports. It does not measure generated-answer accuracy or performance on unanswerable questions.

The [Microsoft reference questions](microsoft_reference_questions.json) use figures from the [2025 annual report](https://www.microsoft.com/investor/reports/ar25/index.html). They were checked against the published table and await independent human sign-off. Run `python -m scripts.evaluate_microsoft` after importing and indexing MSFT to check whether expected values appear in retrieved passages.

## FinBERT

Run `python -m scripts.fetch_finbert`, set `FINBERT_MODEL` to `data/models/finbert`, then run `python -m scripts.evaluate_finbert`. The script uses human-labeled Financial PhraseBank sentences. FinBERT was trained on PhraseBank, so this is a smoke check with possible training overlap. It is not an independent accuracy estimate. See the [FinBERT model card](https://huggingface.co/ProsusAI/finbert) and [PhraseBank dataset](https://huggingface.co/datasets/takala/financial_phrasebank) for attribution and terms.

The seed-42 balanced sample of 60 AllAgree sentences produced 60 correct predictions, accuracy 1.000 and macro F1 1.000. Each class had 20 correct predictions and no errors. These results do not establish performance on unseen earnings calls.

The Microsoft reference retrieval check found 2 of 6 expected values in the top five passages. It checks numeric text presence only and does not verify the period or answer correctness.

Table extraction preserves row text and year headings where recognizable. Complex tables, source entailment, and generated answers still require review against the original filings.
