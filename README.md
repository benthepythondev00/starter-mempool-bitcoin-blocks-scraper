# Mempool Bitcoin Blocks Scraper Starter: Python and Node.js CLI for Live Bitcoin Block Data

Fetch recent Bitcoin blocks with the [Mempool Bitcoin Blocks Scraper Apify Actor](https://apify.com/benthepythondev/mempool-bitcoin-blocks-scraper) in one terminal command. Each row returns `block_hash`, `height`, `version`, `timestamp`, `transaction_count`, `size`, `weight`, `previous_block_hash`, `median_time`, `difficulty`, `nonce`, `bits`, `source` and `scraped_at`, plus starter fields `block_url`, `block_hash_short`, `bits_hex`, `timestamp_iso`, `median_time_iso`, `block_time_secs`, `size_kb`, `vsize_bytes`, `weight_pct`, `tx_per_kb`, `difficulty_trillions`, `parent_hash_present` and run totals. Python 3.9+ and Node.js 18+ clients share the same flags and have no third-party dependencies. You need only a free Apify API token; the public mempool.space block feed needs no account or key.

The default input is `{"maxResults": 3}` and returns the first three blocks from the live feed on December 17, 2026: heights `980534` (4,517 transactions, 1,685,335 bytes), `980533` (2,957 transactions) and `980532` (4,323 transactions) from live run `zQJxUWsBzDXSLOA25`. The Actor sends one HTTPS GET to `https://mempool.space/api/v1/blocks`, which returned 15 blocks (heights 980534 down to 980520) on that date, so a single run cannot return more than 15 rows even when `maxResults` is 1000.

Last verified: December 17, 2026 against live Actor `HrlAtiacAtaIC0IeE`, build `1.0.2` (`WonIuBdKu3A0wTV34`), run `zQJxUWsBzDXSLOA25` (3 rows, dataset `WqhfdhJuxYtIjWUoK`).

## Quick start

1. Create a free Apify account and copy an API token from [Apify Console - API and Integrations](https://console.apify.com/settings/integrations). The Free plan includes $5 of monthly platform usage.
2. Export the token in your shell:

```bash
export APIFY_TOKEN="apify_api_..."
```

3. Fetch 3 recent blocks with Python or Node.js:

```bash
python3 python/mempool_blocks_cli.py
node node/mempool_blocks_cli.mjs
```

4. Fetch 10 blocks and write JSON plus CSV:

```bash
python3 python/mempool_blocks_cli.py --max-results 10 --output blocks.json --csv blocks.csv
```

5. Preview the request and worst-case charge without calling Apify or reading a token:

```bash
node node/mempool_blocks_cli.mjs --max-results 20 --dry-run
```

Both commands print a JSON array of block rows. Add `--output blocks.json` to save the full rows or `--csv blocks.csv` to write a flat table for a spreadsheet, database or join.

### curl equivalent

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~mempool-bitcoin-blocks-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00605&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"maxResults":3}'
```

For `maxResults=10` use `maxTotalChargeUsd=0.02005`. For `maxResults=20` use `maxTotalChargeUsd=0.04005`. For `maxResults=1000` use `maxTotalChargeUsd=2.00005`.

## What is included

| File | Purpose |
| --- | --- |
| `python/mempool_blocks_cli.py` | Zero-dependency Python 3.9+ CLI for `run-sync-get-dataset-items`, with `--max-results`, dry-run preview, computed charge cap, JSON and CSV output |
| `node/mempool_blocks_cli.mjs` | Zero-dependency Node.js 18+ ESM CLI with the same flags, validation, charge cap and dry-run output |
| `examples/sample-input.json` | Ready input for the default 3 blocks |
| `examples/sample-output.json` | Three real rows from live Actor run `zQJxUWsBzDXSLOA25` on December 17, 2026 (dataset `WqhfdhJuxYtIjWUoK`), plus starter derived fields |
| `tests/test_starter.py` | Offline unit tests for input clamping, cost caps, derived fields, CSV output, sample contracts and both CLIs in dry-run mode |
| `docs/starter-research.md` | Live pricing, adjacent listings, source behavior, data rights and verification notes |
| `schema/input-schema.json` | Input schema copied from the Actor package |
| `schema/dataset-schema.json` | Dataset view schema copied from the Actor package |
| `schema/output-schema.json` | Output schema copied from the Actor package |
| `schema/actor-snapshot.json` | Live Actor identity, per-plan pricing, latest build, source probe and sample run snapshot |
| `skills/mempool-bitcoin-blocks-scraper-starter/SKILL.md` | Agent Skill for coding assistants |
| `llms.txt` | Short machine-readable map for coding agents |

## CLI options

| Option | Python | Node.js | Description |
| --- | --- | --- | --- |
| Max results | `--max-results 3` | `--max-results 3` | Maximum rows, 1 to 1000 (default 3). The feed returns at most 15 blocks per call, so higher values do not add rows. |
| Spending cap | `--max-charge 0.01` | `--max-charge 0.01` | Sent as Apify `maxTotalChargeUsd`. Default: computed worst case from `maxResults` and memory. |
| Timeout | `--timeout 300` | `--timeout 300` | Apify run timeout in seconds. |
| Memory | `--memory 512` | `--memory 512` | Apify run memory in MB, 512 to 1024 (default 512, keeps `apify-actor-start` at one event). |
| Token | `--token ...` | `--token ...` | Apify token. Default: `APIFY_TOKEN` environment variable. |
| JSON file | `--output blocks.json` | `--output blocks.json` | Write full rows to a file. |
| CSV file | `--csv blocks.csv` | `--csv blocks.csv` | Write the flat block table. |
| Dry run | `--dry-run` | `--dry-run` | Print the exact request, input and charge cap without calling Apify. |

Examples:

```bash
# Preview the request and spending cap before running
python3 python/mempool_blocks_cli.py --dry-run

# Fetch the 15 available blocks and write JSON plus CSV
node node/mempool_blocks_cli.mjs --max-results 15 --output blocks.json --csv blocks.csv

# Cap a run at 10 rows and a $0.015 ceiling
python3 python/mempool_blocks_cli.py --max-results 10 --max-charge 0.015
```

The starter clamps `--max-results` to 1 to 1000. `--dry-run` never reads `APIFY_TOKEN`.

## Output and derived fields

Every row keeps the Actor fields:

| Field | Meaning |
| --- | --- |
| `block_hash` | Block hash (`id` in the upstream feed), for example `00000000000000000001d728cfcd2cef77179c705ce651485666fbfc16348dce`. |
| `height` | Block height as an integer, for example `980534`. |
| `version` | Raw block version integer, for example `580370432`. |
| `timestamp` | Block timestamp as Unix seconds, for example `1797499100`. |
| `transaction_count` | Number of transactions (`tx_count`), for example `4517`. |
| `size` | Serialized block size in bytes, for example `1685335`. |
| `weight` | Block weight units, for example `3993412`. |
| `previous_block_hash` | Parent block hash (`previousblockhash`). |
| `median_time` | Median timestamp of the last 11 blocks, Unix seconds. |
| `difficulty` | Network difficulty at the block. |
| `nonce` | Block header nonce. |
| `bits` | Compact target bits as an integer, for example `386012937`. |
| `source` | Constant `mempool.space`. |
| `scraped_at` | UTC ISO timestamp when the Actor saved the row. |

The starter adds fields that make an export easier to validate, join, filter and load into a spreadsheet or database:

| Field | Meaning |
| --- | --- |
| `block_url` | `https://mempool.space/block/<block_hash>` for the row hash, else `null`. |
| `block_hash_short` | First 16 characters of `block_hash`, else `null`. |
| `bits_hex` | `bits` as an 8-character lowercase hex string, for example `17021709`; `null` when out of range. |
| `timestamp_iso` | UTC ISO time for `timestamp`, for example `2026-12-17T09:18:20Z`, else `null`. |
| `median_time_iso` | UTC ISO time for `median_time`, else `null`. |
| `block_time_secs` | `timestamp - median_time` in seconds, for example `3066`. |
| `size_kb` | `size / 1024`, rounded to 2 decimals, for example `1645.83`. |
| `vsize_bytes` | BIP141 virtual size: `ceil(weight / 4)`, for example `998353`. |
| `weight_pct` | `weight / 4,000,000 * 100`, rounded to 2 decimals, for example `99.84`. |
| `tx_per_kb` | `transaction_count / (size / 1024)`, rounded to 2 decimals, for example `2.74`. |
| `difficulty_trillions` | `difficulty / 1e12`, rounded to 2 decimals, for example `134.68`. |
| `parent_hash_present` | `true` when `previous_block_hash` is a non-empty string. |
| `records_returned` | Number of block rows in the run. |
| `unique_heights` | Distinct non-empty `height` values in the run. |
| `unique_block_hashes` | Distinct non-empty `block_hash` values in the run. |
| `highest_height`, `lowest_height` | Maximum and minimum numeric `height` in the run, or `null`. |
| `height_span` | `highest_height - lowest_height`, or `null`. |
| `total_transactions`, `total_size_bytes`, `total_weight` | Sums across rows, `0` when absent. |
| `avg_transactions`, `avg_size_bytes`, `avg_weight_pct` | Averages across rows, rounded to 2 decimals, or `null`. |
| `max_transactions`, `min_transactions` | Transaction count bounds, or `null`. |
| `latest_timestamp_iso` | UTC ISO time of the newest block timestamp in the run, or `null`. |

The starter preserves every Actor field and adds the derived fields rather than rewriting Actor output. In CSV files, booleans are written as `true` or `false` and numeric strings keep their values.

## Behavior, coverage and limits

On each run the Actor sends one HTTPS `GET` to `https://mempool.space/api/v1/blocks` with a descriptive User-Agent, follows redirects, times out at 90 seconds and retries transient failures with backoff. It maps 12 upstream fields into the dataset row and adds `source` and `scraped_at`. On December 17, 2026 the feed returned 15 blocks (heights 980534 down to 980520) in descending height order. There is no pagination, offset, height filter or per-block detail request, so `maxResults` above 15 has no effect.

The Actor does not return fields present upstream in `extras` or elsewhere, including `merkle_root`, `stale`, `extras` (reward, fees, miner pool, fee range, coinbase address), mempool backlog, fee estimates, hash rate or historical block lookup by height. The starter only derives fields from what the Actor returns. If the feed is unreachable after retries, the Actor raises and fails the run. When no rows are found, the Actor saves one `{"status": "no_results", "message": ...}` row, so filter on `height` before normalizing. The Actor has no cross-run state and does not deduplicate; overlapping runs return overlapping blocks, so deduplicate by `block_hash` or `height` when storing history.

## Cost formula

The Actor uses pay-per-event pricing with no monthly fee:

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.002 | $0.0018 | $0.0017 | $0.0016 | $0.0015 | $0.0014 |

The Free plan price is $2.00 per 1,000 results. The Store page lists "from $1.60 / 1,000 results", which is the Gold plan rate; Platinum is $0.0015 and Diamond $0.0014 per result. The start event is charged once per GB of memory, minimum one event. The starter requests `memory=512`, so the start event is charged once.

The starter sends `maxTotalChargeUsd` equal to `ceil(memory / 1024) * $0.00005 + maxResults * $0.002` on the Free plan. Default input caps at `$0.00605`; `maxResults=20` caps at `$0.04005`; `maxResults=1000` caps at `$2.00005`. The cap is a ceiling, not a fixed charge: Apify charges only for the rows the Actor actually saves, and the feed returns at most 15 blocks per run. Use `--dry-run` to inspect the exact request and cap before running, and `--max-charge` to set your own lower ceiling.

## What the Actor does, and what it does not do

The Actor validates `maxResults`, downloads the current block list from the public mempool.space API, maps each block object to one flat row and saves up to `maxResults` rows with provenance fields `source` and `scraped_at`. It accepts one integer input per run.

It does not query historical blocks, block transactions, address balances, fee estimates, mempool statistics, mining pools or difficulty adjustments; it does not install anything, scrape the mempool.space website UI, run JavaScript, authenticate with mempool.space or use proxies. If you need fields the Actor does not expose, call the public `https://mempool.space/api/v1/blocks` endpoint directly and respect the project license and trademark terms below.

## Data rights and attribution

The Mempool Open Source Project at [mempool/mempool](https://github.com/mempool/mempool) is licensed under the GNU Affero General Public License v3 with a trademark reservation, confirmed from its [LICENSE](https://raw.githubusercontent.com/mempool/mempool/master/LICENSE) on December 17, 2026. The public JSON feed at [https://mempool.space/api/v1/blocks](https://mempool.space/api/v1/blocks) answered HTTP 200 without a key on that date. The Actor reads the public feed without signing in or bypassing access controls. Preserve `source`, `scraped_at` and block hashes when reusing rows, and check current mempool.space terms and trademark policy before redistributing data. This starter is an independent MIT-licensed project and is not affiliated with or endorsed by mempool.space or Apify.

## Who is this for?

Bitcoin analysts and market-data teams tracking block times, transaction counts and block fullness; developers who want a working Apify run-sync example with a computed charge cap instead of writing an API client by hand; and data engineers exporting live chain blocks to CSV or JSON for a spreadsheet, warehouse or monitoring job.

## FAQ

### What is the Mempool Bitcoin Blocks Scraper API?

It is an Apify Actor that returns recent Bitcoin blocks from mempool.space as normalized JSON. Each row contains `block_hash`, `height`, `version`, `timestamp`, `transaction_count`, `size`, `weight`, `previous_block_hash`, `median_time`, `difficulty`, `nonce`, `bits`, `source` and `scraped_at`. You call it with a free Apify API token, and the public mempool.space feed needs no key.

### What does the default input return?

The default input `{"maxResults": 3}` returns the first three blocks in the live feed. On December 17, 2026 run `zQJxUWsBzDXSLOA25` returned heights `980534`, `980533` and `980532`. Later runs can return different blocks as the chain advances; save the run ID and `scraped_at` with the export.

### How many blocks can one run return?

The feed at `https://mempool.space/api/v1/blocks` returned 15 blocks on December 17, 2026 (heights 980534 down to 980520). The input schema allows `maxResults` up to 1000, but the Actor reads one response with no pagination, so a single run cannot return more than 15 rows.

### Does the Actor need a mempool.space account or API key?

No. It calls the public JSON feed over HTTPS without an account, key, cookie or browser. You need only a free Apify API token.

### Does it return fees, miner pools, merkle roots or historical blocks?

Not on build `1.0.2`. The Actor output carries 14 fields (`block_hash`, `height`, `version`, `timestamp`, `transaction_count`, `size`, `weight`, `previous_block_hash`, `median_time`, `difficulty`, `nonce`, `bits`, `source`, `scraped_at`) and does not expose the upstream `extras` object, `merkle_root`, `stale`, fee estimates, mempool size or block-by-height lookups. The starter derives its extra fields only from those 14 fields and does not guess at missing values.

### How much does a run cost?

On the Apify Free plan, `$0.00005` for the Actor Start event plus `$0.002` per result row ($2.00 per 1,000 results), with one start event per GB of memory. The starter requests `memory=512`, so the start event is charged once. Default input caps at `$0.00605`; `maxResults=20` caps at `$0.04005`; `maxResults=1000` caps at `$2.00005`. The Store page shows "from $1.60 / 1,000 results" on the Gold plan. Preview the request with `--dry-run` before running.

### Can I export the rows to CSV?

Yes. Add `--csv blocks.csv`. The CSV columns are `block_hash, height, version, timestamp, transaction_count, size, weight, previous_block_hash, median_time, difficulty, nonce, bits, source, scraped_at, block_url, block_hash_short, bits_hex, timestamp_iso, median_time_iso, block_time_secs, size_kb, vsize_bytes, weight_pct, tx_per_kb, difficulty_trillions, parent_hash_present, records_returned, unique_heights, unique_block_hashes, highest_height, lowest_height, height_span, total_transactions, total_size_bytes, total_weight, avg_transactions, avg_size_bytes, max_transactions, min_transactions, avg_weight_pct, latest_timestamp_iso`.

### Can I schedule it or run it from a workflow?

Yes. Save an Apify Task with your `maxResults`, schedule it in Apify, or call the documented Apify API endpoint from your own service, cron job, n8n, Make or Zapier. Both scripts have no third-party dependencies and exit non-zero on input or API errors. Keep each run's dataset ID if you need a historical trail.

### What happens if the feed has no blocks or fails?

If the feed is unreachable after retries, the Actor raises an error and the run fails with no rows. When no rows are found, the Actor saves one `{"status": "no_results", ...}` row, so filter rows that carry a `height` before normalizing or exporting.

### Is this an official product of mempool.space or Apify?

No. This is an independent MIT-licensed starter and an independent Apify Actor that reads mempool.space's public JSON feed. It is not affiliated with or endorsed by mempool.space or Apify. Follow the mempool/mempool license and trademark policy when reusing data.

## Attribution and data source

- Apify Actor: [Mempool Bitcoin Blocks Scraper - Live Chain Data](https://apify.com/benthepythondev/mempool-bitcoin-blocks-scraper)
- Upstream source: [mempool.space blocks API](https://mempool.space/api/v1/blocks)
- Upstream repository: [mempool/mempool](https://github.com/mempool/mempool)
- Upstream license: [GNU Affero General Public License v3 with trademark reservation](https://raw.githubusercontent.com/mempool/mempool/master/LICENSE)
- Independent MIT-licensed starter, not an official mempool.space or Apify product.

## Related links

- [Mempool Bitcoin Blocks Scraper on Apify Store](https://apify.com/benthepythondev/mempool-bitcoin-blocks-scraper)
- [Actor markdown twin](https://apify.com/benthepythondev/mempool-bitcoin-blocks-scraper.md)
- [Actor OpenAPI definition](https://apify.com/benthepythondev/mempool-bitcoin-blocks-scraper/api/openapi)
- [Apify API token and integrations](https://console.apify.com/settings/integrations)
- [Apify run-sync-get-dataset-items API](https://docs.apify.com/api/v2#/reference/actors/run-collection/run-sync-get-dataset-items)
- [Other Apify Actors by benthepythondev](https://apify.com/benthepythondev)
- [Mempool Blocks Scraper](https://apify.com/benthepythondev/mempool-blocks-scraper)
- [Mempool Blocks List2 Scraper](https://apify.com/benthepythondev/mempool-blocks-list2-scraper)
- [Mempool Space Fees Scraper](https://apify.com/benthepythondev/mempool-space-fees-scraper)
- [Mempool Fees Recommended Scraper](https://apify.com/benthepythondev/mempool-fees-recommended-scraper)
- [Mempool Difficulty Scraper](https://apify.com/benthepythondev/mempool-difficulty-scraper)

## Development

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

The tests call no external API. Live checks use `APIFY_TOKEN`, and `--dry-run` never reads it. MIT licensed.
