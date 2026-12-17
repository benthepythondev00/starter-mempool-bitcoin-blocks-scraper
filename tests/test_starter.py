import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import mempool_blocks_cli  # noqa: E402

SAMPLE = json.loads((ROOT / "examples/sample-output.json").read_text(encoding="utf-8"))
RAW_ROWS = [
    {key: row[key] for key in mempool_blocks_cli.ACTOR_FIELDS if key in row}
    for row in SAMPLE
]

EDGE_ROW = {
    "block_hash": "0000000000000000000abcdef1234567890abcdef1234567890abcdef1234567",
    "height": 900000,
    "version": "not-an-int",
    "timestamp": 1700000000,
    "transaction_count": "many",
    "size": 0,
    "weight": 4000001,
    "previous_block_hash": "  ",
    "median_time": 1699997000,
    "difficulty": "hard",
    "nonce": None,
    "bits": 0,
    "source": "mempool.space",
    "scraped_at": "2026-12-17T00:00:00+00:00",
}

MISSING_ROW = {
    "status": "no_results",
    "message": "The run finished and found no results for this input.",
}

ODD_ROW = {
    "block_hash": "   ",
    "height": "980000",
    "version": None,
    "timestamp": -5,
    "transaction_count": True,
    "size": -1,
    "weight": None,
    "previous_block_hash": None,
    "median_time": 0,
    "difficulty": 0,
    "nonce": None,
    "bits": 4294967296,
    "source": "mempool.space",
    "scraped_at": "2026-12-17T00:00:00+00:00",
}


class MempoolBlocksStarterTests(unittest.TestCase):
    def test_input_clamping(self) -> None:
        self.assertEqual(mempool_blocks_cli.build_input(), {"maxResults": 3})
        self.assertEqual(mempool_blocks_cli.build_input(5000), {"maxResults": 1000})
        self.assertEqual(mempool_blocks_cli.build_input(0), {"maxResults": 1})
        self.assertEqual(mempool_blocks_cli.build_input("-4"), {"maxResults": 1})
        self.assertEqual(mempool_blocks_cli.build_input("not-a-number"), {"maxResults": 3})
        self.assertEqual(mempool_blocks_cli.build_input(10.9), {"maxResults": 10})
        self.assertEqual(mempool_blocks_cli.build_input(True), {"maxResults": 3})
        self.assertEqual(mempool_blocks_cli.build_input(None), {"maxResults": 3})

    def test_estimate_cap_and_run_url(self) -> None:
        default = mempool_blocks_cli.build_input()
        self.assertAlmostEqual(mempool_blocks_cli.estimate_cap(default), 0.00605, places=6)
        fifteen = mempool_blocks_cli.build_input(15)
        self.assertAlmostEqual(mempool_blocks_cli.estimate_cap(fifteen), 0.03005, places=6)
        twenty = mempool_blocks_cli.build_input(20)
        self.assertAlmostEqual(mempool_blocks_cli.estimate_cap(twenty), 0.04005, places=6)
        maximum = mempool_blocks_cli.build_input(1000)
        self.assertAlmostEqual(mempool_blocks_cli.estimate_cap(maximum), 2.00005, places=6)
        self.assertAlmostEqual(
            mempool_blocks_cli.estimate_cap(default, memory_mb=1024),
            0.00605,
            places=6,
        )
        self.assertAlmostEqual(
            mempool_blocks_cli.estimate_cap(default, memory_mb=2048),
            0.0061,
            places=6,
        )
        url = mempool_blocks_cli.build_run_url(max_charge_usd=0.00605, memory_mb=512)
        self.assertIn(
            "/acts/benthepythondev~mempool-bitcoin-blocks-scraper/run-sync-get-dataset-items?",
            url,
        )
        self.assertIn("maxTotalChargeUsd=0.00605", url)
        self.assertIn("memory=512", url)

    def test_block_helpers(self) -> None:
        first = RAW_ROWS[0]
        self.assertEqual(
            mempool_blocks_cli.block_url(first["block_hash"]),
            "https://mempool.space/block/" + first["block_hash"],
        )
        self.assertEqual(mempool_blocks_cli.block_hash_short(first["block_hash"]), "0000000000000000")
        self.assertIsNone(mempool_blocks_cli.block_url(None))
        self.assertIsNone(mempool_blocks_cli.block_hash_short("  "))
        self.assertEqual(mempool_blocks_cli.bits_hex(386012937), "17021709")
        self.assertEqual(mempool_blocks_cli.bits_hex(0), "00000000")
        self.assertEqual(mempool_blocks_cli.bits_hex(0xFFFFFFFF), "ffffffff")
        self.assertIsNone(mempool_blocks_cli.bits_hex(4294967296))
        self.assertIsNone(mempool_blocks_cli.bits_hex(-1))
        self.assertIsNone(mempool_blocks_cli.bits_hex(True))
        self.assertIsNone(mempool_blocks_cli.bits_hex("386012937"))
        self.assertEqual(mempool_blocks_cli.unix_iso(1797499100), "2026-12-17T09:18:20Z")
        for bad in (None, -5, 0, True, "1797499100", float("inf")):
            self.assertIsNone(mempool_blocks_cli.unix_iso(bad), bad)
        self.assertEqual(mempool_blocks_cli.block_time_secs(first), 3066)
        self.assertIsNone(mempool_blocks_cli.block_time_secs({"timestamp": 1}))
        self.assertIsNone(mempool_blocks_cli.block_time_secs({"timestamp": True, "median_time": 1}))
        self.assertEqual(mempool_blocks_cli.size_kb(1685335), 1645.83)
        self.assertIsNone(mempool_blocks_cli.size_kb(0))
        self.assertIsNone(mempool_blocks_cli.size_kb(True))
        self.assertEqual(mempool_blocks_cli.vsize_bytes(3993412), 998353)
        self.assertEqual(mempool_blocks_cli.vsize_bytes(1), 1)
        self.assertIsNone(mempool_blocks_cli.vsize_bytes(0))
        self.assertEqual(mempool_blocks_cli.weight_pct(3993412), 99.84)
        self.assertEqual(mempool_blocks_cli.weight_pct(4000001), 100.0)
        self.assertIsNone(mempool_blocks_cli.weight_pct(None))
        self.assertEqual(mempool_blocks_cli.tx_per_kb(first), 2.74)
        self.assertIsNone(mempool_blocks_cli.tx_per_kb({"transaction_count": 5, "size": 0}))
        self.assertIsNone(mempool_blocks_cli.tx_per_kb({"transaction_count": True, "size": 100}))
        self.assertEqual(mempool_blocks_cli.difficulty_trillions(134676186573113.9), 134.68)
        self.assertIsNone(mempool_blocks_cli.difficulty_trillions(0))
        self.assertIsNone(mempool_blocks_cli.difficulty_trillions(True))
        self.assertTrue(mempool_blocks_cli.parent_hash_present(first))
        self.assertFalse(mempool_blocks_cli.parent_hash_present({"previous_block_hash": "   "}))

    def test_normalize_rows_adds_derived_fields_and_run_stats(self) -> None:
        normalized = mempool_blocks_cli.normalize_rows(RAW_ROWS)
        self.assertEqual(normalized, SAMPLE)
        first = normalized[0]
        self.assertEqual(
            first["block_url"],
            "https://mempool.space/block/00000000000000000001d728cfcd2cef77179c705ce651485666fbfc16348dce",
        )
        self.assertEqual(first["block_hash_short"], "0000000000000000")
        self.assertEqual(first["bits_hex"], "17021709")
        self.assertEqual(first["timestamp_iso"], "2026-12-17T09:18:20Z")
        self.assertEqual(first["median_time_iso"], "2026-12-17T08:27:14Z")
        self.assertEqual(first["block_time_secs"], 3066)
        self.assertEqual(first["size_kb"], 1645.83)
        self.assertEqual(first["vsize_bytes"], 998353)
        self.assertEqual(first["weight_pct"], 99.84)
        self.assertEqual(first["tx_per_kb"], 2.74)
        self.assertEqual(first["difficulty_trillions"], 134.68)
        self.assertTrue(first["parent_hash_present"])
        self.assertEqual(first["records_returned"], 3)
        self.assertEqual(first["unique_heights"], 3)
        self.assertEqual(first["unique_block_hashes"], 3)
        self.assertEqual(first["highest_height"], 980534)
        self.assertEqual(first["lowest_height"], 980532)
        self.assertEqual(first["height_span"], 2)
        self.assertEqual(first["total_transactions"], 11797)
        self.assertEqual(first["total_size_bytes"], 5439361)
        self.assertEqual(first["total_weight"], 11980606)
        self.assertEqual(first["avg_transactions"], 3932.33)
        self.assertEqual(first["avg_size_bytes"], 1813120.33)
        self.assertEqual(first["max_transactions"], 4517)
        self.assertEqual(first["min_transactions"], 2957)
        self.assertEqual(first["avg_weight_pct"], 99.84)
        self.assertEqual(first["latest_timestamp_iso"], "2026-12-17T09:18:20Z")

        edge = mempool_blocks_cli.normalize_rows([EDGE_ROW, MISSING_ROW, ODD_ROW])
        self.assertEqual(edge[0]["records_returned"], 3)
        self.assertEqual(edge[0]["unique_heights"], 1)
        self.assertEqual(edge[0]["unique_block_hashes"], 1)
        self.assertEqual(edge[0]["highest_height"], 900000)
        self.assertEqual(edge[0]["lowest_height"], 900000)
        self.assertEqual(edge[0]["height_span"], 0)
        self.assertEqual(edge[0]["total_transactions"], 0)
        self.assertEqual(edge[0]["total_size_bytes"], 0)
        self.assertEqual(edge[0]["total_weight"], 4000001)
        self.assertIsNone(edge[0]["avg_transactions"])
        self.assertIsNone(edge[0]["avg_size_bytes"])
        self.assertEqual(edge[0]["avg_weight_pct"], 100.0)
        self.assertEqual(edge[0]["max_transactions"], None)
        self.assertEqual(edge[0]["min_transactions"], None)
        self.assertEqual(edge[0]["latest_timestamp_iso"], "2023-11-14T22:13:20Z")
        self.assertEqual(
            edge[0]["block_url"],
            "https://mempool.space/block/0000000000000000000abcdef1234567890abcdef1234567890abcdef1234567",
        )
        self.assertEqual(edge[0]["block_hash_short"], "0000000000000000")
        self.assertEqual(edge[0]["bits_hex"], "00000000")
        self.assertIsNone(edge[0]["size_kb"])
        self.assertEqual(edge[0]["vsize_bytes"], 1000001)
        self.assertEqual(edge[0]["block_time_secs"], 3000)
        self.assertFalse(edge[0]["parent_hash_present"])
        self.assertEqual(edge[0]["timestamp_iso"], "2023-11-14T22:13:20Z")
        self.assertIsNone(edge[2]["block_url"])
        self.assertIsNone(edge[2]["block_hash_short"])
        self.assertIsNone(edge[2]["bits_hex"])
        self.assertIsNone(edge[2]["timestamp_iso"])
        self.assertIsNone(edge[2]["block_time_secs"])
        self.assertIsNone(edge[2]["difficulty_trillions"])
        self.assertFalse(edge[2]["parent_hash_present"])
        self.assertEqual(edge[1]["block_url"], None)
        self.assertEqual(edge[1]["records_returned"], 3)
        self.assertEqual(mempool_blocks_cli.normalize_rows([]), [])
        self.assertEqual(
            mempool_blocks_cli.normalize_rows([{"not": "a block"}])[0]["records_returned"],
            1,
        )
        self.assertIsNone(mempool_blocks_cli.normalize_row([]))

    def test_csv_output(self) -> None:
        rows = mempool_blocks_cli.normalize_rows(RAW_ROWS)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "blocks.csv"
            mempool_blocks_cli.write_csv(rows, str(path))
            with path.open(encoding="utf-8", newline="") as handle:
                parsed = list(csv.DictReader(handle))
        self.assertEqual(len(parsed), 3)
        self.assertEqual(
            list(parsed[0].keys()),
            mempool_blocks_cli.ACTOR_FIELDS + mempool_blocks_cli.DERIVED_FIELDS,
        )
        self.assertEqual(parsed[0]["block_hash"], RAW_ROWS[0]["block_hash"])
        self.assertEqual(parsed[0]["height"], "980534")
        self.assertEqual(parsed[0]["bits_hex"], "17021709")
        self.assertEqual(parsed[0]["size_kb"], "1645.83")
        self.assertEqual(parsed[0]["parent_hash_present"], "true")
        self.assertEqual(parsed[0]["records_returned"], "3")
        self.assertEqual(parsed[2]["height"], "980532")
        self.assertEqual(parsed[2]["timestamp_iso"], "2026-12-17T08:51:40Z")

    def test_cli_dry_run_matches_python_and_node(self) -> None:
        args = [
            "--max-results",
            "20",
            "--max-charge",
            "0.05",
            "--timeout",
            "120",
            "--dry-run",
        ]
        py = subprocess.run(
            [sys.executable, "python/mempool_blocks_cli.py", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        node = subprocess.run(
            ["node", "node/mempool_blocks_cli.mjs", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        py_payload = json.loads(py.stdout)
        node_payload = json.loads(node.stdout)
        self.assertEqual(py_payload, node_payload)
        self.assertEqual(py_payload["input"], {"maxResults": 20})
        self.assertAlmostEqual(py_payload["max_total_charge_usd"], 0.05, places=6)
        self.assertAlmostEqual(py_payload["estimated_max_charge_usd"], 0.04005, places=6)
        self.assertEqual(py_payload["estimated_max_rows"], 20)
        self.assertIn("memory=512", py_payload["url"])
        self.assertIn("maxTotalChargeUsd=0.05000", py_payload["url"])
        self.assertIn("timeout=120", py_payload["url"])

    def test_cli_default_dry_run_and_errors(self) -> None:
        for cmd in (
            [sys.executable, "python/mempool_blocks_cli.py", "--dry-run"],
            ["node", "node/mempool_blocks_cli.mjs", "--dry-run"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=True)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["input"], {"maxResults": 3})
            self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00605, places=6)
            self.assertEqual(payload["estimated_max_rows"], 3)
        for cmd in (
            [sys.executable, "python/mempool_blocks_cli.py", "--memory", "2048", "--dry-run"],
            ["node", "node/mempool_blocks_cli.mjs", "--memory", "2048", "--dry-run"],
            [sys.executable, "python/mempool_blocks_cli.py", "--max-charge", "0", "--dry-run"],
            ["node", "node/mempool_blocks_cli.mjs", "--max-charge", "0", "--dry-run"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("Input error", result.stderr)
        env = {key: value for key, value in os.environ.items() if key != "APIFY_TOKEN"}
        for cmd in (
            [sys.executable, "python/mempool_blocks_cli.py"],
            ["node", "node/mempool_blocks_cli.mjs"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, env=env)
            self.assertEqual(result.returncode, 2)
            self.assertIn("Missing APIFY_TOKEN", result.stderr)

    def test_sample_output_and_snapshot_contract(self) -> None:
        self.assertEqual(
            json.loads((ROOT / "examples/sample-input.json").read_text(encoding="utf-8")),
            {"maxResults": 3},
        )
        self.assertEqual(len(SAMPLE), 3)
        self.assertEqual([row["height"] for row in SAMPLE], [980534, 980533, 980532])
        self.assertEqual(
            [row["block_hash_short"] for row in SAMPLE],
            ["0000000000000000", "0000000000000000", "0000000000000000"],
        )
        self.assertEqual([row["bits_hex"] for row in SAMPLE], ["17021709", "17021709", "17021709"])
        snapshot = json.loads(
            (ROOT / "schema/actor-snapshot.json").read_text(encoding="utf-8")
        )
        self.assertEqual(snapshot["actor"]["id"], "HrlAtiacAtaIC0IeE")
        self.assertEqual(snapshot["actor"]["fullName"], "benthepythondev/mempool-bitcoin-blocks-scraper")
        self.assertEqual(snapshot["actor"]["title"], "Mempool Bitcoin Blocks Scraper - Live Chain Data")
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-actor-start"]["FREE"], 0.00005, places=7
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-actor-start"]["DIAMOND"], 0.000035, places=7
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["FREE"], 0.002, places=7
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["GOLD"], 0.0016, places=7
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["DIAMOND"], 0.0014, places=7
        )
        self.assertEqual(snapshot["storeOffer"], "from $1.60 / 1,000 results")
        self.assertEqual(snapshot["sampleRun"]["runId"], "zQJxUWsBzDXSLOA25")
        self.assertEqual(snapshot["sampleRun"]["datasetId"], "WqhfdhJuxYtIjWUoK")
        self.assertEqual(snapshot["sampleRun"]["rows"], 3)
        self.assertEqual(snapshot["sampleRun"]["buildNumber"], "1.0.2")
        self.assertEqual(snapshot["latestBuild"]["buildId"], "WonIuBdKu3A0wTV34")
        self.assertEqual(snapshot["sourceProbe"]["blocksReturned"], 15)
        self.assertEqual(snapshot["defaultRunOptions"]["memoryMbytes"], 512)
        self.assertEqual(snapshot["defaultRunOptions"]["timeoutSecs"], 300)
        self.assertEqual(snapshot["verifiedAt"], "2026-12-17")

    def test_schema_copies_are_valid(self) -> None:
        input_schema = json.loads(
            (ROOT / "schema/input-schema.json").read_text(encoding="utf-8")
        )
        self.assertEqual(input_schema["properties"]["maxResults"]["default"], 3)
        self.assertEqual(input_schema["properties"]["maxResults"]["prefill"], 3)
        self.assertEqual(input_schema["properties"]["maxResults"]["minimum"], 1)
        self.assertEqual(input_schema["properties"]["maxResults"]["maximum"], 1000)
        self.assertEqual(input_schema["required"], [])
        self.assertEqual(list(input_schema["properties"].keys()), ["maxResults"])
        dataset_schema = json.loads(
            (ROOT / "schema/dataset-schema.json").read_text(encoding="utf-8")
        )
        fields = dataset_schema["views"]["overview"]["transformation"]["fields"]
        self.assertEqual(
            fields,
            [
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
            ],
        )
        output_schema = json.loads(
            (ROOT / "schema/output-schema.json").read_text(encoding="utf-8")
        )
        self.assertIn("results", output_schema["properties"])

    def test_readme_and_skill_contract(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "https://apify.com/benthepythondev/mempool-bitcoin-blocks-scraper",
            "python/mempool_blocks_cli.py",
            "node/mempool_blocks_cli.mjs",
            "maxTotalChargeUsd",
            "maxResults",
            "mempool.space/api/v1/blocks",
            "block_url",
            "bits_hex",
            "0.00605",
            "0.04005",
            "2.00005",
            "980534",
            "15 blocks",
        ):
            self.assertIn(needle, readme)
        skill = (
            ROOT / "skills/mempool-bitcoin-blocks-scraper-starter/SKILL.md"
        ).read_text(encoding="utf-8")
        self.assertTrue(skill.startswith("---\nname: mempool-bitcoin-blocks-scraper-starter\n"))
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertIn("Mempool Bitcoin Blocks Scraper", llms)
        self.assertIn("maxResults", llms)
        self.assertIn("block_url", llms)
        self.assertIn("mempool.space/api/v1/blocks", llms)


if __name__ == "__main__":
    unittest.main()
