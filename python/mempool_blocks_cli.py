#!/usr/bin/env python3
"""Zero-dependency CLI starter for the Mempool Bitcoin Blocks Scraper Apify Actor.

Usage:
    export APIFY_TOKEN="apify_api_..."
    python3 python/mempool_blocks_cli.py
    python3 python/mempool_blocks_cli.py --max-results 10
    python3 python/mempool_blocks_cli.py --output blocks.json --csv blocks.csv
    python3 python/mempool_blocks_cli.py --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ACTOR_ID = "benthepythondev~mempool-bitcoin-blocks-scraper"
API_BASE = "https://api.apify.com/v2"
PRODUCT_URL = "https://apify.com/benthepythondev/mempool-bitcoin-blocks-scraper"
TOKEN_URL = "https://console.apify.com/settings/integrations"
BLOCK_PAGE_BASE = "https://mempool.space/block"
DEFAULT_MAX_RESULTS = 3
MAX_RESULTS_LIMIT = 1000
START_EVENT_USD = 0.00005
RESULT_EVENT_USD = 0.002
DEFAULT_MEMORY_MB = 512
MIN_MEMORY_MB = 512
MAX_MEMORY_MB = 1024
MAX_BLOCK_WEIGHT = 4_000_000

ACTOR_FIELDS = [
    "block_hash",
    "height",
    "version",
    "timestamp",
    "transaction_count",
    "size",
    "weight",
    "previous_block_hash",
    "median_time",
    "difficulty",
    "nonce",
    "bits",
    "source",
    "scraped_at",
]

DERIVED_FIELDS = [
    "block_url",
    "block_hash_short",
    "bits_hex",
    "timestamp_iso",
    "median_time_iso",
    "block_time_secs",
    "size_kb",
    "vsize_bytes",
    "weight_pct",
    "tx_per_kb",
    "difficulty_trillions",
    "parent_hash_present",
    "records_returned",
    "unique_heights",
    "unique_block_hashes",
    "highest_height",
    "lowest_height",
    "height_span",
    "total_transactions",
    "total_size_bytes",
    "total_weight",
    "avg_transactions",
    "avg_size_bytes",
    "max_transactions",
    "min_transactions",
    "avg_weight_pct",
    "latest_timestamp_iso",
]

CSV_COLUMNS = ACTOR_FIELDS + DERIVED_FIELDS


def parse_int_strict(value: Any, fallback: int) -> int:
    if isinstance(value, bool):
        return fallback
    if isinstance(value, int):
        return value
    if isinstance(value, float) and math.isfinite(value):
        return int(value)
    if isinstance(value, str) and re.fullmatch(r"[+-]?\d+", value.strip()):
        return int(value.strip())
    return fallback


def build_input(max_results: Any = DEFAULT_MAX_RESULTS) -> Dict[str, Any]:
    """Build the Actor input object, keeping only values the input schema accepts."""
    max_int = parse_int_strict(max_results, DEFAULT_MAX_RESULTS)
    return {"maxResults": max(1, min(MAX_RESULTS_LIMIT, max_int))}


def max_rows(actor_input: Dict[str, Any]) -> int:
    """The Actor saves at most maxResults rows, and upstream returns at most 15 blocks."""
    try:
        limit = int(actor_input.get("maxResults") or 0)
    except (TypeError, ValueError):
        limit = 0
    return max(0, limit)


def estimate_cap(actor_input: Dict[str, Any], memory_mb: int = DEFAULT_MEMORY_MB) -> float:
    """Worst-case Free-plan charge: start events plus at most maxResults rows."""
    rows = max_rows(actor_input)
    start_events = max(1, math.ceil(int(memory_mb) / 1024))
    return round(start_events * START_EVENT_USD + rows * RESULT_EVENT_USD, 6)


def build_run_url(
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
    api_base: str = API_BASE,
) -> str:
    params: Dict[str, Any] = {}
    if max_charge_usd is not None:
        params["maxTotalChargeUsd"] = f"{float(max_charge_usd):.5f}"
    if timeout_secs is not None:
        params["timeout"] = int(timeout_secs)
    if memory_mb is not None:
        params["memory"] = int(memory_mb)
    query = f"?{urlencode(params)}" if params else ""
    return f"{api_base}/acts/{ACTOR_ID}/run-sync-get-dataset-items{query}"


def block_hash_text(row: Dict[str, Any]) -> Optional[str]:
    value = row.get("block_hash")
    if not isinstance(value, str) or not value.strip():
        return None
    return value.strip()


def _hash_text(block_hash: Optional[str]) -> Optional[str]:
    if not isinstance(block_hash, str):
        return None
    text = block_hash.strip()
    return text or None


def block_url(block_hash: Optional[str]) -> Optional[str]:
    text = _hash_text(block_hash)
    if not text:
        return None
    return f"{BLOCK_PAGE_BASE}/{text}"


def block_hash_short(block_hash: Optional[str]) -> Optional[str]:
    text = _hash_text(block_hash)
    if not text:
        return None
    return text[:16]


def bits_hex(bits: Any) -> Optional[str]:
    if isinstance(bits, bool) or not isinstance(bits, int):
        return None
    if bits < 0 or bits > 0xFFFFFFFF:
        return None
    return f"{bits:08x}"


def unix_iso(value: Any) -> Optional[str]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not math.isfinite(value) or value <= 0:
        return None
    try:
        return datetime.fromtimestamp(int(value), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (OverflowError, OSError, ValueError):
        return None


def block_time_secs(row: Dict[str, Any]) -> Optional[int]:
    timestamp = row.get("timestamp")
    median_time = row.get("median_time")
    if isinstance(timestamp, bool) or isinstance(median_time, bool):
        return None
    if not isinstance(timestamp, (int, float)) or not isinstance(median_time, (int, float)):
        return None
    if timestamp <= 0 or median_time <= 0:
        return None
    return int(timestamp) - int(median_time)


def size_kb(size: Any) -> Optional[float]:
    if isinstance(size, bool) or not isinstance(size, (int, float)) or size <= 0:
        return None
    return round(float(size) / 1024, 2)


def vsize_bytes(weight: Any) -> Optional[int]:
    """BIP141 virtual size: ceil(weight / 4)."""
    if isinstance(weight, bool) or not isinstance(weight, (int, float)) or weight <= 0:
        return None
    return math.ceil(float(weight) / 4)


def weight_pct(weight: Any) -> Optional[float]:
    if isinstance(weight, bool) or not isinstance(weight, (int, float)) or weight <= 0:
        return None
    return round(float(weight) / MAX_BLOCK_WEIGHT * 100, 2)


def tx_per_kb(row: Dict[str, Any]) -> Optional[float]:
    count = row.get("transaction_count")
    size = row.get("size")
    if isinstance(count, bool) or isinstance(size, bool):
        return None
    if not isinstance(count, (int, float)) or not isinstance(size, (int, float)) or size <= 0:
        return None
    return round(float(count) / (float(size) / 1024), 2)


def difficulty_trillions(difficulty: Any) -> Optional[float]:
    if isinstance(difficulty, bool) or not isinstance(difficulty, (int, float)) or difficulty <= 0:
        return None
    return round(float(difficulty) / 1e12, 2)


def parent_hash_present(row: Dict[str, Any]) -> bool:
    value = row.get("previous_block_hash")
    return isinstance(value, str) and bool(value.strip())


def _row_fields(row: Dict[str, Any]) -> Dict[str, Any]:
    block_hash = block_hash_text(row)
    return {
        "block_url": block_url(block_hash),
        "block_hash_short": block_hash_short(block_hash),
        "bits_hex": bits_hex(row.get("bits")),
        "timestamp_iso": unix_iso(row.get("timestamp")),
        "median_time_iso": unix_iso(row.get("median_time")),
        "block_time_secs": block_time_secs(row),
        "size_kb": size_kb(row.get("size")),
        "vsize_bytes": vsize_bytes(row.get("weight")),
        "weight_pct": weight_pct(row.get("weight")),
        "tx_per_kb": tx_per_kb(row),
        "difficulty_trillions": difficulty_trillions(row.get("difficulty")),
        "parent_hash_present": parent_hash_present(row),
    }


def _numeric(row: Dict[str, Any], key: str) -> Optional[float]:
    value = row.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not math.isfinite(value):
        return None
    return value


def run_stats(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    heights = [_numeric(row, "height") for row in rows]
    heights = [int(h) for h in heights if h is not None]
    hashes = {block_hash for block_hash in (block_hash_text(row) for row in rows) if block_hash}
    timestamps = [_numeric(row, "timestamp") for row in rows]
    timestamps = [int(t) for t in timestamps if t is not None]
    transactions = [_numeric(row, "transaction_count") for row in rows]
    transactions = [t for t in transactions if t is not None]
    sizes = [_numeric(row, "size") for row in rows]
    sizes = [s for s in sizes if s is not None and s > 0]
    weights = [_numeric(row, "weight") for row in rows]
    weights = [w for w in weights if w is not None and w > 0]
    weight_pcts = [
        pct
        for pct in (
            row.get("weight_pct")
            if isinstance(row.get("weight_pct"), (int, float)) and not isinstance(row.get("weight_pct"), bool)
            else weight_pct(row.get("weight"))
            for row in rows
        )
        if pct is not None
    ]
    average_transactions = round(sum(transactions) / len(transactions), 2) if transactions else None
    average_size = round(sum(sizes) / len(sizes), 2) if sizes else None
    average_weight_pct = round(sum(weight_pcts) / len(weight_pcts), 2) if weight_pcts else None
    return {
        "records_returned": len(rows),
        "unique_heights": len(set(heights)),
        "unique_block_hashes": len(hashes),
        "highest_height": max(heights) if heights else None,
        "lowest_height": min(heights) if heights else None,
        "height_span": (max(heights) - min(heights)) if heights else None,
        "total_transactions": int(sum(transactions)) if transactions else 0,
        "total_size_bytes": int(sum(sizes)) if sizes else 0,
        "total_weight": int(sum(weights)) if weights else 0,
        "avg_transactions": average_transactions,
        "avg_size_bytes": average_size,
        "max_transactions": int(max(transactions)) if transactions else None,
        "min_transactions": int(min(transactions)) if transactions else None,
        "avg_weight_pct": average_weight_pct,
        "latest_timestamp_iso": unix_iso(max(timestamps)) if timestamps else None,
    }


def normalize_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Keep every Actor field and add derived block fields plus run totals."""
    normalized: List[Dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        normalized.append({**row, **_row_fields(row)})
    stats = run_stats(normalized)
    return [{**row, **stats} for row in normalized]


def normalize_row(row: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    rows = normalize_rows([row])
    return rows[0] if rows else None


def _csv_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, tuple)):
        if any(isinstance(item, (dict, list, tuple)) for item in value):
            return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        return "; ".join(_csv_cell(item) for item in value if item is not None)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return str(value)


def write_csv(rows: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(CSV_COLUMNS)
        for row in rows:
            writer.writerow([_csv_cell(row.get(column)) for column in CSV_COLUMNS])


def fetch(
    actor_input: Dict[str, Any],
    token: str,
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
) -> List[Dict[str, Any]]:
    url = build_run_url(
        max_charge_usd=max_charge_usd,
        timeout_secs=timeout_secs,
        memory_mb=memory_mb,
    )
    body = json.dumps(actor_input).encode("utf-8")
    request = Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "starter-mempool-bitcoin-blocks-scraper/1.0",
        },
    )
    try:
        with urlopen(request, timeout=900) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Apify API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach the Apify API: {exc.reason}") from exc
    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected response from the Apify API: {str(payload)[:500]}")
    return payload


def summarize(rows: List[Dict[str, Any]]) -> str:
    if not rows:
        return "0 Bitcoin block records returned"
    stats = run_stats(rows)
    return (
        f"{stats['records_returned']} Bitcoin block record(s), "
        f"heights {stats['highest_height']} down to {stats['lowest_height']}, "
        f"{stats['total_transactions']} transactions"
    )


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch recent Bitcoin blocks with the Mempool Bitcoin Blocks Scraper Apify Actor.",
        epilog=f"Actor page: {PRODUCT_URL}",
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=DEFAULT_MAX_RESULTS,
        help="Maximum rows to return, 1-1000 (default 3, upstream returns at most 15 blocks)",
    )
    parser.add_argument(
        "--max-charge",
        type=float,
        default=None,
        help="Apify maxTotalChargeUsd cap; defaults to the computed worst case",
    )
    parser.add_argument("--timeout", type=int, default=None, help="Apify run timeout in seconds")
    parser.add_argument(
        "--memory",
        type=int,
        default=DEFAULT_MEMORY_MB,
        help="Apify run memory in MB, 512-1024 (default 512)",
    )
    parser.add_argument(
        "--token",
        default=None,
        help="Apify token (default: APIFY_TOKEN environment variable)",
    )
    parser.add_argument("--output", default=None, help="Write the full JSON rows to this file")
    parser.add_argument("--csv", dest="csv_path", default=None, help="Write a flat CSV to this file")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the request without calling Apify",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.memory < MIN_MEMORY_MB or args.memory > MAX_MEMORY_MB:
        print(
            f"Input error: --memory must be between {MIN_MEMORY_MB} and {MAX_MEMORY_MB}",
            file=sys.stderr,
        )
        return 2
    payload = build_input(max_results=args.max_results)
    computed_cap = estimate_cap(payload, args.memory)
    cap = args.max_charge if args.max_charge is not None else computed_cap
    if cap <= 0:
        print("Input error: --max-charge must be greater than 0", file=sys.stderr)
        return 2
    url = build_run_url(max_charge_usd=cap, timeout_secs=args.timeout, memory_mb=args.memory)
    if args.dry_run:
        print(
            json.dumps(
                {
                    "url": url,
                    "input": payload,
                    "max_total_charge_usd": cap,
                    "estimated_max_charge_usd": computed_cap,
                    "estimated_max_rows": max_rows(payload),
                },
                indent=2,
            )
        )
        return 0
    token = args.token or os.environ.get("APIFY_TOKEN", "")
    if not token:
        print(
            f"Missing APIFY_TOKEN. Get a free token at {TOKEN_URL} and export APIFY_TOKEN.",
            file=sys.stderr,
        )
        return 2
    try:
        rows = fetch(
            payload,
            token,
            max_charge_usd=cap,
            timeout_secs=args.timeout,
            memory_mb=args.memory,
        )
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    normalized = normalize_rows(rows)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(normalized, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    if args.csv_path:
        write_csv(normalized, args.csv_path)
    if args.output or args.csv_path:
        print(summarize(normalized), file=sys.stderr)
        if args.output:
            print(f"JSON: {args.output}", file=sys.stderr)
        if args.csv_path:
            print(f"CSV: {args.csv_path}", file=sys.stderr)
    else:
        print(json.dumps(normalized, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
