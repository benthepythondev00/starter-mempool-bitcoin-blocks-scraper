#!/usr/bin/env node
// Zero-dependency CLI starter for the Mempool Bitcoin Blocks Scraper Apify Actor.
//
// Usage:
//   export APIFY_TOKEN="apify_api_..."
//   node node/mempool_blocks_cli.mjs
//   node node/mempool_blocks_cli.mjs --max-results 10
//   node node/mempool_blocks_cli.mjs --output blocks.json --csv blocks.csv
//   node node/mempool_blocks_cli.mjs --dry-run

import { writeFileSync } from "node:fs";

const ACTOR_ID = "benthepythondev~mempool-bitcoin-blocks-scraper";
const API_BASE = "https://api.apify.com/v2";
const PRODUCT_URL = "https://apify.com/benthepythondev/mempool-bitcoin-blocks-scraper";
const TOKEN_URL = "https://console.apify.com/settings/integrations";
const BLOCK_PAGE_BASE = "https://mempool.space/block";
const DEFAULT_MAX_RESULTS = 3;
const MAX_RESULTS_LIMIT = 1000;
const START_EVENT_USD = 0.00005;
const RESULT_EVENT_USD = 0.002;
const DEFAULT_MEMORY_MB = 512;
const MIN_MEMORY_MB = 512;
const MAX_MEMORY_MB = 1024;
const MAX_BLOCK_WEIGHT = 4000000;

const ACTOR_FIELDS = [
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
];

const DERIVED_FIELDS = [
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
];

const CSV_COLUMNS = [...ACTOR_FIELDS, ...DERIVED_FIELDS];

function parseIntStrict(value, fallback) {
  if (typeof value === "number" && Number.isFinite(value)) return Math.trunc(value);
  if (typeof value === "string" && /^[+-]?\d+$/.test(value.trim())) {
    return Number.parseInt(value.trim(), 10);
  }
  return fallback;
}

function buildInput(maxResults = DEFAULT_MAX_RESULTS) {
  const maxInt = parseIntStrict(maxResults, DEFAULT_MAX_RESULTS);
  return { maxResults: Math.max(1, Math.min(MAX_RESULTS_LIMIT, maxInt)) };
}

function maxRows(actorInput) {
  return Math.max(0, parseIntStrict(actorInput.maxResults, 0));
}

function estimateCap(actorInput, memoryMb = DEFAULT_MEMORY_MB) {
  const rows = maxRows(actorInput);
  const startEvents = Math.max(1, Math.ceil(Number(memoryMb) / 1024));
  return Number((startEvents * START_EVENT_USD + rows * RESULT_EVENT_USD).toFixed(6));
}

function buildRunUrl(maxChargeUsd = null, timeoutSecs = null, memoryMb = null, apiBase = API_BASE) {
  const params = new URLSearchParams();
  if (maxChargeUsd !== null) params.set("maxTotalChargeUsd", Number(maxChargeUsd).toFixed(5));
  if (timeoutSecs !== null) params.set("timeout", String(Number.parseInt(timeoutSecs, 10)));
  if (memoryMb !== null) params.set("memory", String(Number.parseInt(memoryMb, 10)));
  const query = params.toString();
  return `${apiBase}/acts/${ACTOR_ID}/run-sync-get-dataset-items${query ? `?${query}` : ""}`;
}

function blockHashText(row) {
  return typeof row.block_hash === "string" && row.block_hash.trim() ? row.block_hash.trim() : null;
}

function hashText(blockHash) {
  if (typeof blockHash !== "string") return null;
  const text = blockHash.trim();
  return text || null;
}

function blockUrl(blockHash) {
  const text = hashText(blockHash);
  if (!text) return null;
  return `${BLOCK_PAGE_BASE}/${text}`;
}

function blockHashShort(blockHash) {
  const text = hashText(blockHash);
  if (!text) return null;
  return text.slice(0, 16);
}

function bitsHex(bits) {
  if (typeof bits !== "number" || !Number.isInteger(bits)) return null;
  if (bits < 0 || bits > 0xffffffff) return null;
  return bits.toString(16).padStart(8, "0");
}

function unixIso(value) {
  if (typeof value !== "number" || !Number.isFinite(value) || value <= 0) return null;
  const date = new Date(Math.trunc(value) * 1000);
  if (Number.isNaN(date.getTime())) return null;
  return date.toISOString().replace(".000Z", "Z");
}

function blockTimeSecs(row) {
  if (typeof row.timestamp !== "number" || typeof row.median_time !== "number") return null;
  if (row.timestamp <= 0 || row.median_time <= 0) return null;
  return Math.trunc(row.timestamp) - Math.trunc(row.median_time);
}

function sizeKb(size) {
  if (typeof size !== "number" || !Number.isFinite(size) || size <= 0) return null;
  return Number((size / 1024).toFixed(2));
}

function vsizeBytes(weight) {
  if (typeof weight !== "number" || !Number.isFinite(weight) || weight <= 0) return null;
  return Math.ceil(weight / 4);
}

function weightPct(weight) {
  if (typeof weight !== "number" || !Number.isFinite(weight) || weight <= 0) return null;
  return Number(((weight / MAX_BLOCK_WEIGHT) * 100).toFixed(2));
}

function txPerKb(row) {
  if (typeof row.transaction_count !== "number" || typeof row.size !== "number") return null;
  if (row.size <= 0) return null;
  return Number((row.transaction_count / (row.size / 1024)).toFixed(2));
}

function difficultyTrillions(difficulty) {
  if (typeof difficulty !== "number" || !Number.isFinite(difficulty) || difficulty <= 0) return null;
  return Number((difficulty / 1e12).toFixed(2));
}

function parentHashPresent(row) {
  return typeof row.previous_block_hash === "string" && Boolean(row.previous_block_hash.trim());
}

function rowFields(row) {
  const blockHash = blockHashText(row);
  return {
    block_url: blockUrl(blockHash),
    block_hash_short: blockHashShort(blockHash),
    bits_hex: bitsHex(row.bits),
    timestamp_iso: unixIso(row.timestamp),
    median_time_iso: unixIso(row.median_time),
    block_time_secs: blockTimeSecs(row),
    size_kb: sizeKb(row.size),
    vsize_bytes: vsizeBytes(row.weight),
    weight_pct: weightPct(row.weight),
    tx_per_kb: txPerKb(row),
    difficulty_trillions: difficultyTrillions(row.difficulty),
    parent_hash_present: parentHashPresent(row),
  };
}

function numeric(row, key) {
  const value = row[key];
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function runStats(rows) {
  const heights = rows.map((row) => numeric(row, "height")).filter((v) => v !== null).map(Math.trunc);
  const hashes = new Set(rows.map(blockHashText).filter(Boolean));
  const timestamps = rows.map((row) => numeric(row, "timestamp")).filter((v) => v !== null).map(Math.trunc);
  const transactions = rows.map((row) => numeric(row, "transaction_count")).filter((v) => v !== null);
  const sizes = rows.map((row) => numeric(row, "size")).filter((v) => v !== null && v > 0);
  const weights = rows.map((row) => numeric(row, "weight")).filter((v) => v !== null && v > 0);
  const weightPcts = rows
    .map((row) => (typeof row.weight_pct === "number" ? row.weight_pct : weightPct(row.weight)))
    .filter((v) => v !== null);
  const avg = (values) =>
    values.length ? Number((values.reduce((a, b) => a + b, 0) / values.length).toFixed(2)) : null;
  return {
    records_returned: rows.length,
    unique_heights: new Set(heights).size,
    unique_block_hashes: hashes.size,
    highest_height: heights.length ? Math.max(...heights) : null,
    lowest_height: heights.length ? Math.min(...heights) : null,
    height_span: heights.length ? Math.max(...heights) - Math.min(...heights) : null,
    total_transactions: transactions.length ? Math.trunc(transactions.reduce((a, b) => a + b, 0)) : 0,
    total_size_bytes: sizes.length ? Math.trunc(sizes.reduce((a, b) => a + b, 0)) : 0,
    total_weight: weights.length ? Math.trunc(weights.reduce((a, b) => a + b, 0)) : 0,
    avg_transactions: avg(transactions),
    avg_size_bytes: avg(sizes),
    max_transactions: transactions.length ? Math.trunc(Math.max(...transactions)) : null,
    min_transactions: transactions.length ? Math.trunc(Math.min(...transactions)) : null,
    avg_weight_pct: avg(weightPcts),
    latest_timestamp_iso: timestamps.length ? unixIso(Math.max(...timestamps)) : null,
  };
}

function normalizeRows(rows) {
  const normalized = [];
  for (const row of rows) {
    if (row === null || typeof row !== "object" || Array.isArray(row)) continue;
    normalized.push({ ...row, ...rowFields(row) });
  }
  const stats = runStats(normalized);
  return normalized.map((row) => ({ ...row, ...stats }));
}

function csvCell(value) {
  if (value === null || value === undefined) return "";
  if (typeof value === "boolean") return value ? "true" : "false";
  if (Array.isArray(value)) {
    if (value.some((item) => item !== null && typeof item === "object")) {
      return JSON.stringify(value);
    }
    return value
      .filter((item) => item !== null && item !== undefined)
      .map(csvCell)
      .join("; ");
  }
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function csvValue(text) {
  if (/[",\r\n]/.test(text)) return `"${text.replaceAll('"', '""')}"`;
  return text;
}

function writeCsv(rows, path) {
  const lines = [CSV_COLUMNS.join(",")];
  for (const row of rows) {
    lines.push(CSV_COLUMNS.map((column) => csvValue(csvCell(row[column]))).join(","));
  }
  writeFileSync(path, `${lines.join("\n")}\n`, "utf8");
}

function summarize(rows) {
  if (!rows.length) return "0 Bitcoin block records returned";
  const stats = runStats(rows);
  return (
    `${stats.records_returned} Bitcoin block record(s), ` +
    `heights ${stats.highest_height} down to ${stats.lowest_height}, ` +
    `${stats.total_transactions} transactions`
  );
}

function parseArgs(argv) {
  const args = {
    maxResults: DEFAULT_MAX_RESULTS,
    maxCharge: null,
    timeout: null,
    memory: DEFAULT_MEMORY_MB,
    token: null,
    output: null,
    csvPath: null,
    dryRun: false,
  };
  const valueFlags = new Map([
    ["--max-results", "maxResults"],
    ["--max-charge", "maxCharge"],
    ["--timeout", "timeout"],
    ["--memory", "memory"],
    ["--token", "token"],
    ["--output", "output"],
    ["--csv", "csvPath"],
  ]);
  for (let i = 0; i < argv.length; i += 1) {
    const item = argv[i];
    if (item === "--dry-run") {
      args.dryRun = true;
      continue;
    }
    if (item === "--help" || item === "-h") {
      printHelp();
      process.exit(0);
    }
    if (!valueFlags.has(item)) {
      fail(`unknown option ${item}`);
    }
    const key = valueFlags.get(item);
    i += 1;
    if (i >= argv.length) fail(`${item} requires a value`);
    const raw = argv[i];
    if (["maxResults", "timeout", "memory"].includes(key)) {
      if (!/^-?\d+$/.test(raw)) fail(`${item} requires an integer`);
      args[key] = Number.parseInt(raw, 10);
    } else if (key === "maxCharge") {
      const num = Number(raw);
      if (!Number.isFinite(num)) fail(`${item} requires a number`);
      args[key] = num;
    } else {
      args[key] = raw;
    }
  }
  return args;
}

function printHelp() {
  console.log(
    [
      "Fetch recent Bitcoin blocks with the Mempool Bitcoin Blocks Scraper Apify Actor.",
      "",
      "Options:",
      "  --max-results N      Maximum rows to return, 1-1000 (default 3, upstream returns at most 15 blocks)",
      "  --max-charge USD     Apify maxTotalChargeUsd cap; defaults to the computed worst case",
      "  --timeout SECS       Apify run timeout in seconds",
      "  --memory MB          Apify run memory in MB, 512-1024 (default 512)",
      "  --token TOKEN        Apify token (default: APIFY_TOKEN environment variable)",
      "  --output FILE        Write the full JSON rows to this file",
      "  --csv FILE           Write a flat CSV to this file",
      "  --dry-run            Print the request without calling Apify",
      "",
      `Actor page: ${PRODUCT_URL}`,
    ].join("\n"),
  );
}

function fail(message) {
  console.error(`Input error: ${message}`);
  process.exit(2);
}

async function fetchRows(actorInput, token, maxChargeUsd, timeoutSecs, memoryMb) {
  const url = buildRunUrl(maxChargeUsd, timeoutSecs, memoryMb);
  let response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        "User-Agent": "starter-mempool-bitcoin-blocks-scraper/1.0",
      },
      body: JSON.stringify(actorInput),
    });
  } catch (error) {
    throw new Error(`Could not reach the Apify API: ${error.message}`);
  }
  const text = await response.text();
  if (!response.ok) {
    throw new Error(`Apify API returned HTTP ${response.status}: ${text.slice(0, 500)}`);
  }
  let payload;
  try {
    payload = JSON.parse(text);
  } catch {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  if (!Array.isArray(payload)) {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  return payload;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.memory < MIN_MEMORY_MB || args.memory > MAX_MEMORY_MB) {
    fail(`--memory must be between ${MIN_MEMORY_MB} and ${MAX_MEMORY_MB}`);
  }
  const payload = buildInput(args.maxResults);
  const computedCap = estimateCap(payload, args.memory);
  const cap = args.maxCharge !== null ? args.maxCharge : computedCap;
  if (!(cap > 0)) fail("--max-charge must be greater than 0");
  const url = buildRunUrl(cap, args.timeout, args.memory);
  if (args.dryRun) {
    console.log(
      JSON.stringify(
        {
          url,
          input: payload,
          max_total_charge_usd: cap,
          estimated_max_charge_usd: computedCap,
          estimated_max_rows: maxRows(payload),
        },
        null,
        2,
      ),
    );
    return;
  }
  const token = args.token || process.env.APIFY_TOKEN || "";
  if (!token) {
    console.error(
      `Missing APIFY_TOKEN. Get a free token at ${TOKEN_URL} and export APIFY_TOKEN.`,
    );
    process.exit(2);
  }
  let rows;
  try {
    rows = await fetchRows(payload, token, cap, args.timeout, args.memory);
  } catch (error) {
    console.error(error.message);
    process.exit(1);
  }
  const normalized = normalizeRows(rows);
  if (args.output) {
    writeFileSync(args.output, `${JSON.stringify(normalized, null, 2)}\n`, "utf8");
  }
  if (args.csvPath) {
    writeCsv(normalized, args.csvPath);
  }
  if (args.output || args.csvPath) {
    console.error(summarize(normalized));
    if (args.output) console.error(`JSON: ${args.output}`);
    if (args.csvPath) console.error(`CSV: ${args.csvPath}`);
  } else {
    console.log(JSON.stringify(normalized, null, 2));
  }
}

await main();
