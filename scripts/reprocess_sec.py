"""Reprocess locally stored SEC HTML after extraction changes."""
from pathlib import Path

from finsight.ingestion import store_raw
from finsight.storage import documents

for doc in documents():
    if doc["source_type"] == "SEC":
        result = store_raw(doc, Path(doc["local_path"]).read_bytes(), "html")
        print(result["id"], result["chunk_count"])
