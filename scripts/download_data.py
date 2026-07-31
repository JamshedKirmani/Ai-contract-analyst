"""
Downloads the CUAD legal-contracts dataset and extracts a 25-contract
dev subset as .txt files.
"""

import json
import os
import random
import re
import zipfile
import urllib.request

DATA_DIR = "data"
ZIP_URL = "https://github.com/TheAtticusProject/cuad/raw/main/data.zip"
ZIP_PATH = os.path.join(DATA_DIR, "cuad_data.zip")
EXTRACT_DIR = os.path.join(DATA_DIR, "cuad_extracted")
SUBSET_DIR = os.path.join(DATA_DIR, "contracts_dev_subset")
SUBSET_SIZE = 25


def safe_filename(title: str, idx: int) -> str:
    name = re.sub(r"[^A-Za-z0-9_\-]", "_", title)[:80]
    return f"{idx:03d}_{name}.txt"


def main():
    os.makedirs(DATA_DIR, exist_ok=True)

    if not os.path.exists(ZIP_PATH):
        print(f"Downloading CUAD dataset from {ZIP_URL} ...")
        urllib.request.urlretrieve(ZIP_URL, ZIP_PATH)
        print("Download complete.")
    else:
        print("CUAD zip already downloaded, skipping.")

    if not os.path.exists(os.path.join(EXTRACT_DIR, "CUADv1.json")):
        print("Extracting...")
        with zipfile.ZipFile(ZIP_PATH, "r") as zf:
            zf.extractall(EXTRACT_DIR)

    with open(os.path.join(EXTRACT_DIR, "CUADv1.json"), encoding="utf-8") as f:
        data = json.load(f)

    os.makedirs(SUBSET_DIR, exist_ok=True)

    random.seed(42)
    entries = random.sample(data["data"], SUBSET_SIZE)

    for idx, entry in enumerate(entries):
        title = entry["title"]
        full_text = "\n\n".join(p["context"] for p in entry["paragraphs"])
        fname = safe_filename(title, idx)
        with open(os.path.join(SUBSET_DIR, fname), "w", encoding="utf-8") as out:
            out.write(full_text)

    print(f"Wrote {len(entries)} contracts to {SUBSET_DIR}/")


if __name__ == "__main__":
    main()