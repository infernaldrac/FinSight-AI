"""Populate a fresh deployment with public Microsoft source documents."""
from finsight.storage import documents
from finsight.transcripts import import_msft_transcript
from scripts.import_microsoft_filings import import_filings


def bootstrap():
    existing = {doc["id"] for doc in documents("MSFT")}
    if not {"msft-ir-10k-2024", "msft-ir-10k-2025"} <= existing:
        import_filings()
    if "msft-fy26-q4-transcript" not in existing:
        import_msft_transcript()


if __name__ == "__main__":
    bootstrap()
