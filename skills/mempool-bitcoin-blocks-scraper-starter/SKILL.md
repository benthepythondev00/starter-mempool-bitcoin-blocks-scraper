---
name: mempool-bitcoin-blocks-scraper-starter
description: Fetch recent Bitcoin block data with the Mempool Bitcoin Blocks Scraper Apify Actor. Returns JSON rows with block_hash, height, version, timestamp, transaction_count, size, weight, previous_block_hash, median_time, difficulty, nonce, bits, source and scraped_at plus starter fields block_url, block_hash_short, bits_hex, timestamp_iso, median_time_iso, block_time_secs, size_kb, vsize_bytes, weight_pct, tx_per_kb, difficulty_trillions, parent_hash_present and run totals. Use for Bitcoin block monitoring, chain data exports, block-time and block-fill analysis and agent workflows in Python or Node.js. No mempool.space key or login needed.
---

# Mempool Bitcoin Blocks Scraper Starter

## What this skill does

This skill runs the public [Mempool Bitcoin Blocks Scraper Apify Actor](https://apify.com/benthepythondev/mempool-bitcoin-blocks-scraper) and returns recent Bitcoin blocks as structured JSON. Each row carries `block_hash`, `height`, `version`, `timestamp`, `transaction_count`, `size`, `weight`, `previous_block_hash`, `median_time`, `difficulty`, `nonce`, `bits`, `source` and `scraped_at`, plus starter fields `block_url`, `block_hash_short`, `bits_hex`, `timestamp_iso`, `median_time_iso`, `block_time_secs`, `size_kb`, `vsize_bytes`, `weight_pct`, `tx_per_kb`, `difficulty_trillions`, `parent_hash_present`, `records_returned`, `unique_heights`, `unique_block_hashes`, `highest_height`, `lowest_height`, `height_span`, `total_transactions`, `total_size_bytes`, `total_weight`, `avg_transactions`, `avg_size_bytes`, `max_transactions`, `min_transactions`, `avg_weight_pct` and `latest_timestamp_iso`. Only a free Apify token is needed.

Use it when a task asks for recent Bitcoin blocks, block height or block time history, transaction counts per block, block size and weight, or a CSV or JSON export of live chain data. The Actor calls the public `https://mempool.space/api/v1/blocks` endpoint once and keeps up to `maxResults` rows. On December 17, 2026 that endpoint returned 15 blocks (heights 980534 down to 980520), so a single run can never return more than 15 rows even when `maxResults` is 1000.

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/settings/integrations) and export it as `APIFY_TOKEN`.
2. Run the bundled starter from this repository:

```bash
python3 python/mempool_blocks_cli.py --max-results 3 --output blocks.json --csv blocks.csv
```

3. Or call the Actor directly:

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~mempool-bitcoin-blocks-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00605&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"maxResults":3}'
```

4. Or use the Node.js client with the same flags:

```bash
node node/mempool_blocks_cli.mjs --max-results 3 --output blocks.json --csv blocks.csv
```

## Inputs

| Field | Type | Notes |
| --- | --- | --- |
| `maxResults` | integer | Maximum rows, 1 to 1000. Schema default and prefill are 3. Upstream returns at most 15 blocks per call, so values above 15 do not add rows. |

The CLI also accepts `--max-charge`, `--timeout`, `--memory` (512 to 1024), `--token`, `--output`, `--csv` and `--dry-run`.

## Output fields

| Field | Meaning |
| --- | --- |
| `block_hash` | Block hash (`id` in the upstream feed). |
| `height` | Block height as an integer. |
| `version` | Raw block version integer. |
| `timestamp` | Block timestamp as Unix seconds. |
| `transaction_count` | Number of transactions in the block (`tx_count`). |
| `size` | Serialized block size in bytes. |
| `weight` | Block weight units. |
| `previous_block_hash` | Hash of the parent block (`previousblockhash`). |
| `median_time` | Median timestamp of the last 11 blocks, Unix seconds. |
| `difficulty` | Network difficulty at the block. |
| `nonce` | Block header nonce. |
| `bits` | Compact target bits as an integer. |
| `source` | Constant `mempool.space`. |
| `scraped_at` | UTC ISO timestamp when the Actor saved the row. |
| `block_url` | `https://mempool.space/block/<block_hash>`, else `null`. |
| `block_hash_short` | First 16 characters of `block_hash`, else `null`. |
| `bits_hex` | `bits` as 8-character lowercase hex, else `null`. |
| `timestamp_iso` | UTC ISO time from `timestamp`, else `null`. |
| `median_time_iso` | UTC ISO time from `median_time`, else `null`. |
| `block_time_secs` | `timestamp - median_time` in seconds. |
| `size_kb` | `size / 1024`, rounded to 2 decimals. |
| `vsize_bytes` | BIP141 virtual size: `ceil(weight / 4)`. |
| `weight_pct` | `weight / 4,000,000 * 100`, rounded to 2 decimals. |
| `tx_per_kb` | `transaction_count / (size / 1024)`, rounded to 2 decimals. |
| `difficulty_trillions` | `difficulty / 1e12`, rounded to 2 decimals. |
| `parent_hash_present` | True when `previous_block_hash` is a non-empty string. |
| `records_returned` | Number of block rows in the run. |
| `unique_heights`, `unique_block_hashes` | Distinct heights and hashes. |
| `highest_height`, `lowest_height`, `height_span` | Height bounds and difference. |
| `total_transactions`, `total_size_bytes`, `total_weight` | Sums across rows. |
| `avg_transactions`, `avg_size_bytes`, `avg_weight_pct` | Averages across rows. |
| `max_transactions`, `min_transactions` | Transaction count bounds. |
| `latest_timestamp_iso` | UTC ISO time of the newest block timestamp. |

## Cost rule

The Free Apify plan charges $0.002 per result ($2.00 per 1,000 results) plus a $0.00005 Actor Start event per GB of memory, minimum one event. Gold plans pay $0.0016 per result ($1.60 per 1,000 from the Store page) and $0.00004 per start event; Platinum $0.0015 and Diamond $0.0014 per result. The starter sends `memory=512` so the start event is charged once and computes `maxTotalChargeUsd` as `ceil(memory / 1024) * $0.00005 + maxResults * $0.002`. Default input caps at `$0.00605`; `maxResults=20` caps at `$0.04005`; `maxResults=1000` caps at `$2.00005`. Apify charges only for rows actually saved, so a run returning 15 blocks costs less than a 20 or 1000 cap.

## Limits and data quirks

The Actor sends one HTTPS GET to `https://mempool.space/api/v1/blocks` per run, retrying transient failures, and maps 12 upstream fields into 14 columns (`source` and `scraped_at` are added by the Actor). The endpoint returned 15 blocks per call on December 17, 2026, so `maxResults` above 15 has no effect and the effective ceiling is 15 rows per run. The Actor does not expose the upstream `merkle_root`, `stale`, `extras` (reward, fees, miner pool, fee range), mempool size, fee estimates or historical block-by-height queries; the starter never invents them. If the feed is unreachable after retries the Actor fails the run instead of saving partial rows. When no block rows are found, the Actor saves a single `{"status": "no_results", ...}` row, so filter rows that carry a `height`. Each run reads only the current tip window, so overlapping runs return overlapping blocks; deduplicate by `block_hash` or `height` when storing history.

## Data rights

The Mempool Open Source Project at [mempool/mempool](https://github.com/mempool/mempool) is licensed under the GNU Affero General Public License v3 with a trademark reservation (confirmed from its [LICENSE](https://raw.githubusercontent.com/mempool/mempool/master/LICENSE) on December 17, 2026). The public JSON endpoint at [https://mempool.space/api/v1/blocks](https://mempool.space/api/v1/blocks) answered HTTP 200 without a key on that date. Preserve `source`, `scraped_at` and the block hashes when reusing rows, check current mempool.space terms and trademark policy before redistribution, and do not imply endorsement. This is an independent MIT-licensed starter, not an official mempool.space or Apify product.

## Files

- `python/mempool_blocks_cli.py` and `node/mempool_blocks_cli.mjs`: zero-dependency CLIs with `--max-results`, `--dry-run`, `--output` and `--csv`
- `examples/sample-input.json` and `examples/sample-output.json`: real input and three rows from live run `zQJxUWsBzDXSLOA25`
- `docs/starter-research.md`: live pricing, adjacent listings, source behavior and verification notes
- `schema/`: input, dataset, output and actor snapshot JSON
- `llms.txt`: compact repository map
