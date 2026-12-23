# Verification record

## Local checks

The Windows Python 3.13 environment ran `python -m pytest -q` with **16 tests passed**. Tests cover document parsing, chunking, storage, retrieval, report generation, citation validation, and Streamlit views. Some integrations use test doubles.

The local Microsoft catalogue contained five documents and 1,622 passages. Public Microsoft annual reports and an earnings transcript were imported alongside SEC filings. The catalogue and downloaded model weights are generated locally.

## Evaluation results

| Evaluation | Result | Scope |
| --- | --- | --- |
| FinQA keyword retrieval | 0.542 mean evidence recall@5 | 100 public test examples, seed 42 |
| FinQA gated semantic retrieval | 0.542 mean evidence recall@5 | Same sample |
| FinBERT sentiment | 1.000 accuracy, 1.000 macro F1 | 60 balanced PhraseBank AllAgree sentences |
| Microsoft reference retrieval | 2/6 values found | Six source-checked questions |

FinQA retrieval operates within each source report. It does not measure generated-answer correctness. FinBERT was trained on PhraseBank, making this a smoke check with potential training overlap. The Microsoft check searches for numeric values and awaits independent human review. See [the data record](real_data_review.md) for details and reproduction instructions in the [README](../README.md).

## Deployment

The dashboard runs locally. Hosted deployment has not been verified. Follow the [deployment guide](deployment.md) to configure Streamlit Community Cloud.
