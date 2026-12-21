"""Download the public FinBERT model into the local data directory."""
import requests
import time
from concurrent.futures import ThreadPoolExecutor

from finsight.config import DATA_DIR

BASE = "https://huggingface.co/ProsusAI/finbert/resolve/main/"


def fetch_range(start, end):
    import re
    for attempt in range(4):
        try:
            response = requests.get(BASE + "model.safetensors", headers={"Range": f"bytes={start}-{end}"}, timeout=(20, 90))
            response.raise_for_status()
            match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", response.headers.get("Content-Range", ""))
            if response.status_code != 206 or not match or int(match[1]) != start or len(response.content) != int(match[2]) - start + 1:
                raise ValueError("Server did not return the requested model range.")
            return response.content, int(match[2]) + 1, int(match[3])
        except (requests.RequestException, ValueError):
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)

if __name__ == "__main__":
    directory = DATA_DIR / "models" / "finbert"
    directory.mkdir(parents=True, exist_ok=True)
    for name in ("config.json", "tokenizer_config.json", "special_tokens_map.json", "vocab.txt", "model.safetensors"):
        target = directory / name
        if target.exists():
            continue
        temporary = target.with_suffix(target.suffix + ".part")
        if name == "model.safetensors":
            # Range requests allow interrupted downloads to resume.
            offset = temporary.stat().st_size if temporary.exists() else 0
            size = 4 * 1024 * 1024
            first, offset, total = fetch_range(offset, offset + size - 1)
            with temporary.open("ab") as output, ThreadPoolExecutor(max_workers=4) as pool:
                output.write(first)
                starts = range(offset, total, size)
                for content, end, _ in pool.map(lambda start: fetch_range(start, min(start + size, total) - 1), starts):
                    output.write(content)
                    output.flush()
                    print(f"Model download: {end}/{total}", flush=True)
            temporary.replace(target)
        else:
            response = requests.get(BASE + name, timeout=45)
            response.raise_for_status()
            target.write_bytes(response.content)
        print(name, target.stat().st_size, flush=True)
