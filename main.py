"""Command-line entry point for ingestion and indexing."""
import argparse

from finsight.config import COMPANIES
from finsight.demo import seed_demo
from finsight.ingestion import SecClient
from finsight.search import index_company
from finsight.storage import documents


def main():
    parser = argparse.ArgumentParser(description="FinSight AI research toolkit")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="Create the fictional offline demo")
    fetch = sub.add_parser("fetch", help="Download recent SEC filings")
    fetch.add_argument("ticker", choices=COMPANIES)
    fetch.add_argument("--limit", type=int, default=2)
    index = sub.add_parser("index", help="Build a semantic index")
    index.add_argument("ticker", choices=[*COMPANIES, "DEMO"])
    sub.add_parser("list", help="List imported documents")
    args = parser.parse_args()
    if args.command == "demo":
        seed_demo()
        print("Fictional demo ready.")
    elif args.command == "fetch":
        for doc in SecClient().ingest(args.ticker, args.limit):
            print(doc["form"], doc["filing_date"], doc["chunk_count"])
    elif args.command == "index":
        print("Indexed chunks:", index_company(args.ticker))
    else:
        for doc in documents():
            print(doc["ticker"], doc["form"], doc["filing_date"], doc["status"])


if __name__ == "__main__":
    main()
