"""Runtime settings loaded from the environment."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()
DATA_DIR = Path(os.getenv("FINSIGHT_DATA_DIR", "data"))
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
COMPANIES = {
    "MSFT": (789019, "Microsoft Corporation"),
    "AAPL": (320193, "Apple Inc."),
    "NVDA": (1045810, "NVIDIA Corporation"),
    "AMZN": (1018724, "Amazon.com, Inc."),
    "GOOGL": (1652044, "Alphabet Inc."),
}
