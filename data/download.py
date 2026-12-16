# Purpose: download the source CSVs and save them under data/raw/.
#
# This step only fetches files. Cutting columns and years happens in
# src/rag/01_load_data.py. Raw CSVs stay out of git (see .gitignore).
#
# Sources:
#   - OWID CO₂ (main): country × year. Pinned garden release.
#   - Epoch notable AI models: one row per model. This is the file behind
#     the OWID notable-AI-models chart.
#   - OWID energy (optional): country × year. Pinned garden release.
#
# Usage (from the repo root):
#   python data/download.py
#   python data/download.py --skip-energy

import argparse
import hashlib
import json
import sys
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
MANIFEST_PATH = RAW_DIR / "manifest.json"

# Pinned catalog releases, not the moving "latest" URLs, so a later run
# can fetch the same tables. The AI file is the notable-models extract
# Epoch publishes for the OWID chart; Epoch does not pin a release id.
SOURCES = {
    "co2": {
        "filename": "owid_co2.csv",
        "version": "2026-11-10",
        "optional": False,
        "url": (
            "https://catalog.ourworldindata.org/garden/emissions/"
            "2026-11-10/owid_co2/owid_co2.csv"
        ),
        "page": "https://catalog.ourworldindata.org/emissions/owid_co2/",
        "note": "OWID CO₂ and greenhouse gas emissions, country × year.",
    },
    "ai_models": {
        "filename": "notable_ai_models.csv",
        "version": "notable-models CSV (no numbered release; sha256 is the snapshot)",
        "optional": False,
        "url": "https://epoch.ai/data/notable_ai_models.csv",
        "page": "https://ourworldindata.org/grapher/notable-ai-models",
        "note": (
            "One row per notable model. OWID's chart uses this Epoch AI file."
        ),
    },
    "energy": {
        "filename": "owid_energy.csv",
        "version": "2026-09-10",
        "optional": True,
        "url": (
            "https://catalog.ourworldindata.org/garden/energy/"
            "2026-09-10/owid_energy/owid_energy.csv"
        ),
        "page": "https://catalog.ourworldindata.org/energy/owid_energy/",
        "note": "OWID energy, country × year. Optional extra check.",
    },
}


def download_file(url, dest):
    """Save url to dest. Return Last-Modified, sha256, and size in bytes."""
    request = urllib.request.Request(
        url, headers={"User-Agent": "rag-statqa/1.0"}
    )
    with urllib.request.urlopen(request, timeout=180) as response:
        last_modified = response.headers.get("Last-Modified")
        payload = response.read()
    dest.write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    return last_modified, digest, len(payload)


def download_sources(skip_energy=False):
    """Fetch each source into data/raw/ and write manifest.json."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    retrieved_at = date.today().isoformat()
    datasets = {}

    for name, source in SOURCES.items():
        if skip_energy and name == "energy":
            print(f"skip {name} (optional)")
            continue
        dest = RAW_DIR / source["filename"]
        print(f"download {name} -> {dest.relative_to(ROOT)}")
        last_modified, digest, size = download_file(source["url"], dest)
        version = source["version"]
        if name == "ai_models" and last_modified:
            version = f"{source['version']}; Last-Modified: {last_modified}"
        datasets[name] = {
            "filename": source["filename"],
            "url": source["url"],
            "page": source["page"],
            "note": source["note"],
            "version": version,
            "optional": source["optional"],
            "sha256": digest,
            "bytes": size,
        }
        print(f"  {size} bytes  sha256={digest}")

    manifest = {"retrieved_at": retrieved_at, "datasets": datasets}
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"wrote {MANIFEST_PATH.relative_to(ROOT)}")
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description="Download source CSVs into data/raw/.")
    parser.add_argument(
        "--skip-energy",
        action="store_true",
        help="Skip the optional OWID energy CSV.",
    )
    args = parser.parse_args(argv)
    download_sources(skip_energy=args.skip_energy)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"download failed: {exc}", file=sys.stderr)
        sys.exit(1)
