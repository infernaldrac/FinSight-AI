# Using FinSight AI

## Start the dashboard

From PowerShell in the project folder run

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Open [the local dashboard](http://127.0.0.1:8501). If the command shows a different port, use the address printed in PowerShell. Keep that window open while using the app. Press Ctrl+C there to stop it.

## Walk through the dashboard

1. **Overview**. Select MSFT in the left sidebar. The cards show the number of documents, passages and matched risk themes. The local catalogue includes Microsoft annual reports and a quarterly filing.
2. **Document library**. Expand a document to see its date and source link. Fetch filings downloads recent 10-K and 10-Q documents. Build or refresh index updates semantic search after an import. The current Microsoft index has already been built.
3. **Research chat**. Enter “What drove revenue growth?” and click Research. Expand Evidence to see the source text and filing link. Without Gemini the app shows retrieved excerpts. Enable Gemini for a generated summary, which sends the question and retrieved passages to Google.
4. **Risk intelligence**. Choose a theme in the dropdown and expand a passage to inspect the source. The chart counts matching passages. A match can be an incidental mention.
5. **Sentiment**. Click Analyse commentary. The default uses word counts. Select Use FinBERT for model classification after its download finishes. The chart describes text tone and cannot predict performance.
6. **Period comparison**. Choose 10-K and select the earlier and later reports. Review added and removed themes and wording. Formatting changes can affect the result.
7. **Research brief**. Click Download research brief to save a Word report with excerpts and source references.

## What happens behind the scenes

The importer stores source documents and extracts text. The chunker breaks text into overlapping passages. Sentence Transformers turns passages into vectors and ChromaDB stores them. A question retrieves similar passages. The optional Gemini step summarizes those passages and the app checks citation IDs and numeric tokens. The source excerpts remain available for review.

Local documents and the index live in `data/`. The `.env` file supplies your SEC contact information and optional Gemini key. After changing `.env`, restart Streamlit.
