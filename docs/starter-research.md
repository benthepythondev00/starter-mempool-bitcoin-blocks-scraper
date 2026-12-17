# Mempool Bitcoin Blocks Scraper starter: research and verification notes

Checked on 2026-12-17 against the live Apify API, the live Actor build, the Actor source, the public mempool.space block feed, the mempool/mempool repository and three live Actor runs.

## Product facts

- Actor: `benthepythondev/mempool-bitcoin-blocks-scraper` (id `HrlAtiacAtaIC0IeE`), page https://apify.com/benthepythondev/mempool-bitcoin-blocks-scraper
- Live title: "Mempool Bitcoin Blocks Scraper - Live Chain Data"
- Actor stats from the live API on 2026-12-17 before this job's runs: 134 total runs, 2 total users, 0 users in the last 30 days, 27 of 27 public runs succeeded in the last 30 days, 0 ratings, 0 reviews, 0 bookmarks
- Default run options: build `latest`, timeout 300 seconds, memory 512 MB
- Latest build is `1.0.2` (`WonIuBdKu3A0wTV34`), finished 2026-11-22T22:42:49.305Z, SUCCEEDED; beta tag points at the same build
- Input schema: `maxResults` (integer 1 to 1000, default 3, prefill 3); `required` is empty
- Output: one row per recent block with `block_hash`, `height`, `version`, `timestamp`, `transaction_count`, `size`, `weight`, `previous_block_hash`, `median_time`, `difficulty`, `nonce`, `bits`, `source` and `scraped_at`
- Live sample run used for example rows: run `zQJxUWsBzDXSLOA25`, dataset `WqhfdhJuxYtIjWUoK`, started 2026-12-17T09:20:20.471Z, finished 2026-12-17T09:20:23.899Z, build `WonIuBdKu3A0wTV34` (`1.0.2`), SUCCEEDED, 3 rows for `{"maxResults":3}` with `memory=512`
- A second live run `GKxIqeY3zo4yU7rOe` on 2026-12-17 with `{"maxResults":20}` and a $0.03005 cap saved 15 rows (heights 980534 down to 980520), confirming the source returns 15 blocks per call
- Store markdown twin on 2026-12-17 reports "from $1.60 / 1,000 results" and 100.0% runs succeeded

### Live pricing (pay per event, per plan)

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.002 | $0.0018 | $0.0017 | $0.0016 | $0.0015 | $0.0014 |

The Free plan price is $2.00 per 1,000 results. The Store page offer "from $1.60 / 1,000 results" is the Gold plan rate; Platinum is $0.0015 and Diamond $0.0014 per result. The start event is charged once per GB of memory, minimum one event. Tiered pricing started on 2026-07-18.

## Source behavior verified from mempool-bitcoin-blocks-scraper/apify-actor/src/main.py

- Reads `maxResults`, clamped to 1 to 1000, default 3.
- Sends `GET https://mempool.space/api/v1/blocks` with a descriptive User-Agent, follows redirects, times out at 90 seconds and retries up to four attempts with linear backoff for transient failures or non-200 responses.
- Maps 12 upstream JSON fields into the dataset row: `id` to `block_hash`, `height`, `version`, `timestamp`, `tx_count` to `transaction_count`, `size`, `weight`, `previousblockhash` to `previous_block_hash`, `mediantime` to `median_time`, `difficulty`, `nonce` and `bits`. It adds `source` (`mempool.space`) and `scraped_at` (UTC ISO timestamp).
- If the feed is unreachable after retries it raises and fails the run instead of saving partial rows. When no usable rows are found it saves a single `{"status": "no_results", "message": ...}` row and finishes SUCCEEDED, so consumers must filter on `height`.
- Does not return upstream `merkle_root`, `stale`, `extras` (reward, fees, fee range, miner pool, coinbase addresses), mempool backlog, fee estimates, hash rate, historical blocks, transaction details, address lookups or difficulty adjustments. No proxy, no upstream key, no JavaScript execution, no cross-run state.
- On a successful run with rows it sets the terminal status line pointing to the Actor reviews page.

## Observed fields on the live sample run

- Row 1: height `980534`, hash `00000000000000000001d728cfcd2cef77179c705ce651485666fbfc16348dce`, 4,517 transactions, 1,685,335 bytes, weight 3,993,412 (99.84% of 4,000,000), timestamp `2026-12-17T09:18:20Z`, median time `2026-12-17T08:27:14Z`, difficulty 134,676,186,573,113.9, bits 386,012,937 (`17021709`), nonce 1,254,109,242.
- Row 2: height `980533`, hash `00000000000000000000644de3c531404404e4911a79b8b5109fca01f6e2a9dd`, 2,957 transactions, 1,720,641 bytes, weight 3,994,092, timestamp `2026-12-17T09:13:28Z`.
- Row 3: height `980532`, hash `00000000000000000000051f8b6e05fb2af64b97c8301939fbadbd9019e64866`, 4,323 transactions, 2,033,385 bytes, weight 3,993,102, timestamp `2026-12-17T08:51:40Z`.
- All three rows had `source: "mempool.space"`, a `scraped_at` around `2026-12-17T09:20:23Z` and a non-null `previous_block_hash`.

## Live upstream probes (2026-12-17)

- `https://mempool.space/api/v1/blocks` answered HTTP 200 with 29,496 bytes and 15 block objects, heights 980534 down to 980520.
- The block page `https://mempool.space/block/<hash>` answered HTTP 200.
- `https://mempool.space/robots.txt` answered HTTP 200 with an HTML shell (the SPA serves the app for unknown paths), so no robots rules are claimed.
- `https://github.com/mempool/mempool` answered HTTP 200 and the GitHub API reports 2,906 stars and license "NOASSERTION"; `https://raw.githubusercontent.com/mempool/mempool/master/LICENSE` answered HTTP 200 with the GNU Affero General Public License v3 and a trademark reservation.
- `https://apify.com/benthepythondev/mempool-bitcoin-blocks-scraper`, its `.md` twin, `/api/openapi`, `/reviews` and `https://apify.com/benthepythondev` answered HTTP 200.
- `https://console.apify.com/settings/integrations` and `https://docs.apify.com/api/v2#/reference/actors/run-collection/run-sync-get-dataset-items` answered HTTP 200.

## Adjacent and competing Store listings (Apify Store API, 2026-12-17)

The Store search for `mempool` returned 25 listings. Only one competitor had a written rating (5.00 from 1 review, text not readable from the public page); all others had no ratings or reviews. Monthly users are the 30-day Store stats.

| Actor | Monthly users | Rating | Price | Notes |
| --- | --- | --- | --- | --- |
| https://apify.com/parseforge/mempool-bitcoin-scraper | 0 | 5.0 from 1 review | $0.003 per result on Free; from $2.00 / 1,000 results | 177 total runs; blocks, fees, mempool summaries, difficulty, address and transaction lookups |
| https://apify.com/yadroo/bitcoin-mempool | 1 | 0 ratings | $0.001 start + $0.002 per item on Free; from $1.40 / 1,000 results | 530 total runs; fees, mempool, blocks, address balance |
| https://apify.com/scrapemint/bitcoin-network-data | 0 | 0 ratings | $4.00 / 1,000 rows ($0.004 per row) | 123 total runs; network metrics, pools, blocks, hashrate |
| https://apify.com/chrisp1211/bitcoin-mempool-scraper-max | 0 | 0 ratings | $0.001 per record ($1.00 / 1,000 records) | 127 total runs; fees, blocks, mempool stats, price and address balances |
| https://apify.com/kaitoeasyapi/bitcoin-mempool-onchain-fees-whales-blocks-scraper | 0 | 0 ratings | $0.0008 per result on Free; $0.60 / 1,000 on Gold | 4 total runs; fees, blocks, wallet balances and transactions |
| https://apify.com/benthepythondev/mempool-bitcoin-blocks-scraper (this Actor) | 0 | 0 ratings | from $1.60 / 1,000 results ($2.00 per 1,000 on Free) | 134 total runs at check time; blocks only |

The niche is small and crowded with multi-endpoint scraper bundles priced from $0.60 to $4.00 per 1,000 results, plus five sibling mempool Actors by the same publisher. This Actor is the narrow blocks-only option with a free Python and Node.js CLI starter that adds a dry-run preview, a computed worst-case charge cap, derived block fields, CSV export and a documented 15-row feed ceiling.

## Voice of the customer and market context

- GitHub issue [mempool/mempool#3192](https://github.com/mempool/mempool/issues/3192) reports: "Currently the REST API documentation for `GET Block` is wrong and `Get Blocks` is incomplete." This is why the starter maps only the fields the Actor actually returns and documents each one.
- GitHub issue [mempool/mempool#4762](https://github.com/mempool/mempool/issues/4762) asks for a blocks count endpoint and states the motive: "Reduce number of request, e.g. \"GET /api/block/:hash\"".
- GitHub issue [mempool/mempool#4073](https://github.com/mempool/mempool/issues/4073) reports inconsistent block reward values from the API over time, a reminder to keep the run date and block hash with any export.
- No written reviews exist on this Actor or the compared mempool listings that the public pages expose; ratings counts above come from the Store API. Apify buyer preferences recorded in the engine playbook: buyers value clean data, per-run spending caps and easy API or n8n use, and dislike costs that climb at scale and runs without a cost estimate. Exact category revenue and conversion rates are not public, so this research makes no revenue claim.

## Data rights and attribution

- [mempool/mempool](https://github.com/mempool/mempool) is licensed under the GNU Affero General Public License v3 with a trademark reservation, confirmed from the raw [LICENSE](https://raw.githubusercontent.com/mempool/mempool/master/LICENSE) on 2026-12-17. The license reserves the project's trademarks, so the starter uses plain factual names and links and claims no affiliation or endorsement.
- The public JSON feed at `https://mempool.space/api/v1/blocks` answered HTTP 200 without a key. The Actor reads the public feed without signing in or bypassing access controls.
- Every row preserves `source`, `scraped_at` and `block_hash`. The starter tells users to check current mempool.space terms and trademark policy before redistributing data.

## Why a starter for this Actor

- No public starter repository existed for this Actor: `gh api repos/benthepythondev00/starter-mempool-bitcoin-blocks-scraper` returned 404 on 2026-12-17, and no starter directory existed under `_marketing/ecosystem/`.
- The Actor had 0 monthly users and 134 total runs before this job while 27 of 27 public runs succeeded in the last 30 days. The gap is discovery and a clear first run rather than reliability.
- The feed returns 15 blocks per call, so `maxResults=1000` still saves only 15 rows and charges only for those. The starter states that ceiling, computes the worst-case cap from `maxResults`, and exposes a `--max-results 15` example for the full feed window.
- The Actor returns 14 flat columns and omits the `extras` object and block-level analysis helpers. The starter adds `block_url`, `block_hash_short`, `bits_hex`, `timestamp_iso`, `median_time_iso`, `block_time_secs`, `size_kb`, `vsize_bytes`, `weight_pct`, `tx_per_kb`, `difficulty_trillions`, `parent_hash_present` and run totals so monitoring, joins and spreadsheet exports need less glue code.
- The Actor saves a `no_results` sentinel row on an empty run, which has no `height`; the starter's field helpers return nulls for it and the docs tell callers to filter on `height`.

## What the starter adds beyond the raw Actor

| Field | Rule |
| --- | --- |
| `block_url` | `https://mempool.space/block/<block_hash>` when `block_hash` is non-empty, else null |
| `block_hash_short` | First 16 characters of `block_hash`, else null |
| `bits_hex` | `bits` as 8-character lowercase hex when an integer in 0 to 4294967295, else null |
| `timestamp_iso` | UTC ISO time from `timestamp` seconds (`YYYY-MM-DDTHH:MM:SSZ`), else null |
| `median_time_iso` | UTC ISO time from `median_time` seconds, else null |
| `block_time_secs` | `timestamp - median_time`, else null |
| `size_kb` | `size / 1024` rounded to 2 decimals when positive, else null |
| `vsize_bytes` | BIP141 virtual size `ceil(weight / 4)` when positive, else null |
| `weight_pct` | `weight / 4,000,000 * 100` rounded to 2 decimals, else null |
| `tx_per_kb` | `transaction_count / (size / 1024)` rounded to 2 decimals, else null |
| `difficulty_trillions` | `difficulty / 1e12` rounded to 2 decimals, else null |
| `parent_hash_present` | True when `previous_block_hash` is a non-empty string |
| `records_returned` | Number of block rows in the run |
| `unique_heights`, `unique_block_hashes` | Distinct non-empty heights and hashes |
| `highest_height`, `lowest_height`, `height_span` | Height bounds and difference, or null |
| `total_transactions`, `total_size_bytes`, `total_weight` | Sums across rows, 0 when absent |
| `avg_transactions`, `avg_size_bytes`, `avg_weight_pct` | Averages across rows rounded to 2 decimals, or null |
| `max_transactions`, `min_transactions` | Transaction count bounds, or null |
| `latest_timestamp_iso` | UTC ISO time of the newest block timestamp, or null |

The CLIs clamp `--max-results` to 1 to 1000, validate memory between 512 and 1024 MB, compute the Free-plan worst-case `maxTotalChargeUsd` from `maxResults` and memory, support JSON and CSV output and print the exact request with `--dry-run` without reading `APIFY_TOKEN`.

## Verified commands

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
python3 python/mempool_blocks_cli.py --max-results 20 --dry-run
node node/mempool_blocks_cli.mjs --max-results 20 --dry-run
```

## Sources

- https://apify.com/benthepythondev/mempool-bitcoin-blocks-scraper
- https://api.apify.com/v2/acts/HrlAtiacAtaIC0IeE
- https://apify.com/benthepythondev/mempool-bitcoin-blocks-scraper.md
- https://apify.com/benthepythondev/mempool-bitcoin-blocks-scraper/api/openapi
- https://mempool.space/api/v1/blocks
- https://mempool.space/block/00000000000000000001d728cfcd2cef77179c705ce651485666fbfc16348dce
- https://github.com/mempool/mempool
- https://raw.githubusercontent.com/mempool/mempool/master/LICENSE
- https://github.com/mempool/mempool/issues/3192
- https://github.com/mempool/mempool/issues/4762
- https://github.com/mempool/mempool/issues/4073
- https://apify.com/parseforge/mempool-bitcoin-scraper
- https://apify.com/yadroo/bitcoin-mempool
- https://apify.com/scrapemint/bitcoin-network-data
- https://apify.com/chrisp1211/bitcoin-mempool-scraper-max
- https://apify.com/kaitoeasyapi/bitcoin-mempool-onchain-fees-whales-blocks-scraper
- https://apify.com/benthepythondev/mempool-blocks-scraper
- https://apify.com/benthepythondev/mempool-blocks-list2-scraper
- https://apify.com/benthepythondev/mempool-space-fees-scraper
- https://apify.com/benthepythondev/mempool-fees-recommended-scraper
- https://apify.com/benthepythondev/mempool-difficulty-scraper
