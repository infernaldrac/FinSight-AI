import json

from finsight.ingestion import SecClient


def test_filings_filter_and_url(monkeypatch):
    data = {"filings": {"recent": {
        "form": ["8-K", "10-Q", "10-K"],
        "accessionNumber": ["0000000000-25-000001", "0000789019-25-000002", "0000789019-24-000003"],
        "primaryDocument": ["a.htm", "q.htm", "k.htm"],
        "filingDate": ["2025-05-01", "2025-04-01", "2024-08-01"],
        "reportDate": ["", "2025-03-31", "2024-06-30"],
    }}}
    client = SecClient("FinSight test@example.com")
    monkeypatch.setattr(client, "fetch", lambda _: json.dumps(data).encode())
    filings = client.filings("MSFT", 2)
    assert [d["form"] for d in filings] == ["10-Q", "10-K"]
    assert filings[0]["source_url"].endswith("/789019/000078901925000002/q.htm")
