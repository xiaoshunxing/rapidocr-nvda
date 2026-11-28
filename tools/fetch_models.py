#!/usr/bin/env python3
"""Download every model listed in the generated catalog (development only).

Downloads the 42 ONNX models plus recognition dictionaries into
``dev/models/<task>/`` and verifies each SHA256 against the catalog.  The
downloaded tree is used by the test suite; it is never shipped in the add-on.

``--bundled`` only fetches the minimal bundled set into
``addon/models/bundled/`` (used when building the add-on).

Usage:
    python tools/fetch_models.py [--bundled] [--jobs 4] [--check-only]
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ADDON = PROJECT_ROOT / "addon"
CATALOG = ADDON / "globalPlugins" / "rapidOcr" / "catalog.json"
DEV_MODELS = PROJECT_ROOT / "dev" / "models"
BUNDLED_DIR = ADDON / "models" / "bundled"
USER_AGENT = "rapidocr-nvda-dev/0.1 (+test fixture fetcher)"


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download(url: str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(target.suffix + ".part")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=300) as response, partial.open("wb") as handle:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            handle.write(chunk)
    partial.replace(target)


def fetch_item(item: dict, target_dir: Path, check_only: bool) -> str:
    target = target_dir / item["task"] / item["fileName"]
    if target.exists():
        actual = sha256_of(target)
        if item["sha256"] and actual == item["sha256"]:
            return f"cached  {item['key']} ({target.stat().st_size / 1e6:.1f} MB)"
        if check_only:
            return f"MISMATCH {item['key']}: {actual[:12]} != {item['sha256'][:12]}"
        print(f"  re-download {item['key']} (hash mismatch)", flush=True)
        target.unlink()

    if check_only:
        return f"MISSING {item['key']}"

    started = time.time()
    download(item["url"], target)
    actual = sha256_of(target)
    if item["sha256"] and actual != item["sha256"]:
        return f"FAILED  {item['key']}: sha256 {actual[:12]} != {item['sha256'][:12]}"
    return f"ok      {item['key']} ({target.stat().st_size / 1e6:.1f} MB, {time.time() - started:.1f}s)"


def fetch_dict(item: dict, target_dir: Path, check_only: bool) -> str | None:
    dict_file = item.get("dictFile")
    dict_url = item.get("dictUrl")
    if not dict_file or not dict_url:
        return None
    target = target_dir / item["task"] / dict_file
    if target.exists() and target.stat().st_size > 0:
        return f"cached  dict {dict_file}"
    if check_only:
        return f"MISSING dict {dict_file}"
    try:
        download(dict_url, target)
    except Exception as exc:  # noqa: BLE001 - report and continue
        return f"FAILED dict {dict_file}: {exc.__class__.__name__}: {exc}"
    return f"ok      dict {dict_file} ({target.stat().st_size / 1024:.0f} KB)"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--bundled", action="store_true", help="only fetch the bundled example models"
    )
    parser.add_argument(
        "--dicts-only", action="store_true", help="only (re)fetch recognition dictionaries"
    )
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args(argv)

    if not CATALOG.exists():
        print(f"missing catalog: {CATALOG}; run tools/gen_catalog.py first", file=sys.stderr)
        return 2
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    items = catalog["models"]
    if args.bundled:
        items = [item for item in items if item.get("bundled")]
        target_dir = BUNDLED_DIR
    else:
        target_dir = DEV_MODELS
        target_dir.mkdir(parents=True, exist_ok=True)

    # Dictionary files are shared between several models; de-duplicate by
    # (task, file name) so parallel workers never race on the same target.
    seen_dicts: dict[tuple[str, str], dict] = {}
    for item in items:
        if item.get("dictFile") and item.get("dictUrl"):
            seen_dicts.setdefault((item["task"], item["dictFile"]), item)
    dict_items = list(seen_dicts.values())

    failures: list[str] = []
    if not args.dicts_only:
        jobs = args.bundled and 1 or args.jobs
        with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
            futures = [pool.submit(fetch_item, item, target_dir, args.check_only) for item in items]
            for future in concurrent.futures.as_completed(futures):
                try:
                    line = future.result()
                except Exception as exc:  # noqa: BLE001 - report and continue
                    line = f"FAILED  {exc.__class__.__name__}: {exc}"
                print(line, flush=True)
                if line.startswith(("FAILED", "MISMATCH")):
                    failures.append(line)

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        dict_futures = [
            pool.submit(fetch_dict, item, target_dir, args.check_only) for item in dict_items
        ]
        for future in concurrent.futures.as_completed(dict_futures):
            try:
                line = future.result()
            except Exception as exc:  # noqa: BLE001
                line = f"FAILED dict: {exc.__class__.__name__}: {exc}"
            if line:
                print(line, flush=True)
                if line.startswith(("MISSING", "FAILED")):
                    failures.append(line)

    total = sum(path.stat().st_size for path in target_dir.rglob("*") if path.is_file())
    print(
        f"\n{len(items)} models in {target_dir}  total {total / 1e6:.1f} MB ({total / (1024**3):.2f} GiB)"
    )
    if failures:
        print(f"{len(failures)} failures", file=sys.stderr)
        for failure in failures:
            print(f"  {failure}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
