#!/usr/bin/env python3
"""Generate ``src/globalPlugins/rapidOcr/catalog.json`` from upstream metadata.

The catalog is *not* used to download models at runtime.  It only provides:

* identification data (task / OCR version / language / model type),
* the expected SHA256 of official ONNX files (for optional verification),
* the character dictionary file name that a recognition model needs,
* provenance information shown in the model manager and diagnostics.

Inputs (development time only):
  * the checked-in ``catalog.json`` (used as the seed list of model keys,
    URLs, sizes and SHA-256 values),
  * RapidOCR upstream ``python/rapidocr/default_models.yaml`` (downloaded on
    demand into ``scripts/upstream/``; use ``--offline`` for the pinned copy).

Usage:
    python scripts/gen_catalog.py --offline
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
UPSTREAM_DIR = PROJECT_ROOT / "scripts" / "upstream"
UPSTREAM_YAML = UPSTREAM_DIR / "default_models.yaml"
UPSTREAM_URL = (
    "https://raw.githubusercontent.com/RapidAI/RapidOCR/main/python/rapidocr/default_models.yaml"
)
OUTPUT = PROJECT_ROOT / "src" / "globalPlugins" / "rapidOcr" / "catalog.json"

# Models that ship inside the add-on as the minimal example set.
BUNDLED_KEYS = {"multi_PP-OCRv6_det_tiny", "multi_PP-OCRv6_rec_tiny"}


def download_upstream() -> str:
    UPSTREAM_DIR.mkdir(parents=True, exist_ok=True)
    if UPSTREAM_YAML.exists() and UPSTREAM_YAML.stat().st_size > 0:
        return UPSTREAM_YAML.read_text(encoding="utf-8")
    print(f"downloading {UPSTREAM_URL} ...")
    with urllib.request.urlopen(UPSTREAM_URL, timeout=120) as response:
        text = response.read().decode("utf-8")
    UPSTREAM_YAML.write_text(text, encoding="utf-8")
    return text


def parse_dict_urls(yaml_text: str) -> dict[str, str]:
    """Map ``model_key`` -> dictionary URL from the upstream YAML.

    The YAML is regular enough to scan with a small line parser; we avoid a
    hard PyYAML dependency so the tool also runs in a bare Python install.
    """
    dict_urls: dict[str, str] = {}
    current_key: str | None = None
    key_re = re.compile(r"^ {4,8}([A-Za-z0-9_.\-]+):\s*$")
    dict_url_re = re.compile(r"^\s+dict_url:\s*(\S+)\s*$")
    for line in yaml_text.splitlines():
        key_match = key_re.match(line)
        if key_match:
            current_key = key_match.group(1)
            continue
        url_match = dict_url_re.match(line)
        if url_match and current_key:
            dict_urls.setdefault(current_key, url_match.group(1))
    return dict_urls


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_catalog(upstream_text: str, seed: list[dict]) -> dict:
    dict_urls = parse_dict_urls(upstream_text)
    models = []
    seen: set[str] = set()
    for entry in seed:
        key = entry["key"]
        if key in seen:
            raise SystemExit(f"duplicate model_key in seed catalog: {key}")
        seen.add(key)
        url = entry["url"]
        fileName = url.rsplit("/", 1)[-1]
        dict_file = entry.get("dictFile")
        dict_url = dict_urls.get(key) or entry.get("dictUrl")
        if dict_url:
            dict_file = dict_url.rsplit("/", 1)[-1]
        models.append(
            {
                "key": key,
                "task": entry["task"],
                "ocrVersion": entry["ocrVersion"],
                "lang": entry["lang"],
                "modelType": entry["modelType"],
                "paddleModel": entry["paddleModel"],
                "fileName": fileName,
                "url": url,
                "sizeBytes": int(entry["sizeBytes"]),
                "sha256": entry["sha256"],
                "dictFile": dict_file,
                "dictUrl": dict_url,
                "engine": "onnxruntime",
                "bundled": key in BUNDLED_KEYS,
            }
        )
    models.sort(
        key=lambda item: (item["ocrVersion"], item["task"], item["lang"], item["modelType"])
    )
    return {
        "schemaVersion": 1,
        "source": "RapidOCR default_models.yaml @ v3.10.0",
        "upstreamYamlSha256": hashlib.sha256(upstream_text.encode("utf-8")).hexdigest(),
        "models": models,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline", action="store_true", help="use scripts/upstream/default_models.yaml only"
    )
    args = parser.parse_args(argv)

    if not OUTPUT.exists():
        print(f"missing seed catalog: {OUTPUT}", file=sys.stderr)
        return 2
    seed = json.loads(OUTPUT.read_text(encoding="utf-8"))["models"]
    if args.offline:
        if not UPSTREAM_YAML.exists():
            print(f"missing upstream yaml: {UPSTREAM_YAML}", file=sys.stderr)
            return 2
        upstream_text = UPSTREAM_YAML.read_text(encoding="utf-8")
    else:
        upstream_text = download_upstream()

    catalog = build_catalog(upstream_text, seed)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    bundled = [m["key"] for m in catalog["models"] if m["bundled"]]
    print(f"wrote {OUTPUT}")
    print(f"models: {len(catalog['models'])}  bundled: {bundled}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
