#!/usr/bin/env python3
"""
NorthStar-Suite v4.0.0 — Live HTTP Control-Plane End-to-End Test.

Spawns `northstar_suite.server.create_server` on an ephemeral port (port=0),
exercises all 7 HTTP endpoints via `urllib.request`:
  1. GET /
  2. GET /health
  3. GET /api/bundle
  4. GET /api/runtime
  5. GET /api/engines
  6. GET /api/summary
  7. GET /api/proof/<repo>/<oracle_basename>
Verifies a live O(log N) RFC-6962 Merkle inclusion proof returned by the server
passes `verify_inclusion_proof` AND a tampered proof fails, then cleanly shuts
down the server.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import re
import sys
import threading
import unittest
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import urlopen

SUITE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUITE_ROOT / "python"))

from northstar_suite.merkle import verify_inclusion_proof  # noqa: E402
from northstar_suite.server import create_server  # noqa: E402


class TestControlPlaneServerE2E(unittest.TestCase):
    def setUp(self) -> None:
        self.server = create_server(SUITE_ROOT, host="127.0.0.1", port=0, quiet=True)
        self.host, self.port = self.server.server_address
        self.base_url = f"http://{self.host}:{self.port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5.0)

    def _get(self, path: str) -> tuple[int, str, bytes]:
        with urlopen(f"{self.base_url}{path}", timeout=5.0) as resp:
            return resp.status, resp.headers.get("Content-Type", ""), resp.read()

    def test_all_seven_endpoints_and_live_merkle_proof(self) -> None:
        # 1. GET / -> Zero-CDN interactive portal
        status, ctype, raw_html = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", ctype)
        html_text = raw_html.decode("utf-8")
        self.assertIn("NorthStar-Suite v5.0.0", html_text)
        self.assertIn("NorthStar-EDA", html_text)
        self.assertIn("Merkle Inclusion Verifier", html_text)
        self.assertIn("NorthStar-Quantum", html_text)
        self.assertIn("Live C-ABI Engine Latency Breakdown", html_text)
        self.assertIsNone(re.search(r"https?://", html_text, re.IGNORECASE))

        # 2. GET /health
        status, ctype, raw_health = self._get("/health")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        health = json.loads(raw_health.decode("utf-8"))
        self.assertEqual(health["status"], "ok")
        self.assertEqual(health["suite_version"], "5.0.0")
        self.assertEqual(health["overall_status"], "PASS")
        self.assertRegex(health["merkle_root"], r"^[0-9a-f]{64}$")
        self.assertGreaterEqual(health["oracles_passed"], 1)
        self.assertEqual(health["oracles_failed"], 0)
        self.assertGreaterEqual(health["engines_loaded"], 4)
        self.assertEqual(health["engines_passed"], health["engines_loaded"])
        self.assertEqual(len(health["loaded_engines"]), 6)

        # 3. GET /api/bundle
        status, ctype, raw_bundle = self._get("/api/bundle")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        bundle = json.loads(raw_bundle.decode("utf-8"))
        self.assertEqual(bundle["schema"], "northstar_master_proof_bundle.v5")
        self.assertEqual(bundle["suite_version"], "5.0.0")
        self.assertEqual(bundle["summary"]["merkle_root"], health["merkle_root"])
        self.assertTrue(len(bundle["oracle_registry"]) >= 1)

        # 4. GET /api/runtime
        status, ctype, raw_rt = self._get("/api/runtime")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        runtime = json.loads(raw_rt.decode("utf-8"))
        self.assertEqual(runtime["schema"], "northstar_cross_domain_runtime.v5")
        self.assertEqual(runtime["suite_version"], "5.0.0")
        self.assertEqual(runtime["overall_status"], "PASS")
        self.assertEqual(runtime["engines_total"], 6)

        # 5. GET /api/engines
        status, ctype, raw_eng = self._get("/api/engines")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        eng_payload = json.loads(raw_eng.decode("utf-8"))
        self.assertEqual(eng_payload["suite_version"], "5.0.0")
        self.assertEqual(eng_payload["overall_status"], "PASS")
        self.assertEqual(eng_payload["engines_total"], 6)
        self.assertEqual(len(eng_payload["engines"]), 6)
        for e in eng_payload["engines"]:
            if e["loaded"]:
                self.assertEqual(e["status"], "PASS")
                self.assertRegex(e["library_sha256"], r"^[0-9a-f]{64}$")
                self.assertGreaterEqual(e["latency_ms"], 0.0)
                self.assertGreaterEqual(e["checks_passed"], 1)
                self.assertEqual(e["checks_passed"], e["checks_total"])

        # 6. GET /api/summary
        status, ctype, raw_sum = self._get("/api/summary")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        summary = json.loads(raw_sum.decode("utf-8"))
        self.assertEqual(summary["suite_version"], "5.0.0")
        self.assertEqual(summary["schema"], "northstar_master_proof_bundle.v5")
        self.assertEqual(summary["overall_status"], "PASS")
        self.assertEqual(summary["repos_total"], 7)
        self.assertEqual(summary["frozen_oracles_failed"], 0)
        self.assertGreaterEqual(summary["frozen_oracles_passed"], 1)
        self.assertGreater(summary["verified_checks"], 0)
        self.assertEqual(summary["merkle_root"], health["merkle_root"])
        self.assertGreater(summary["total_live_pipeline_ms"], 0.0)

        # 7. GET /api/proof/<repo>/<oracle_basename>
        target = bundle["oracle_registry"][0]
        repo = target["repo"]
        oracle_base = Path(str(target["oracle_file"])).name
        proof_url = f"/api/proof/{quote(repo)}/{quote(oracle_base)}"
        status, ctype, raw_proof = self._get(proof_url)
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        proof = json.loads(raw_proof.decode("utf-8"))

        self.assertTrue(proof["verified"])
        self.assertEqual(proof["repo"], repo)
        self.assertEqual(proof["oracle_basename"], oracle_base)
        self.assertEqual(proof["merkle_root"], health["merkle_root"])
        expected_hops = math.ceil(math.log2(proof["tree_size"])) if proof["tree_size"] > 1 else 0
        self.assertEqual(proof["proof_length"], expected_hops)
        self.assertEqual(len(proof["proof_path"]), expected_hops)

        # Standalone cryptographic verification MUST pass
        self.assertTrue(
            verify_inclusion_proof(
                proof["leaf_hash"],
                proof["proof_path"],
                proof["merkle_root"],
            )
        )

        # Tampering with the leaf hash MUST fail
        tampered_leaf = ("0" if proof["leaf_hash"][0] != "0" else "1") + proof["leaf_hash"][1:]
        self.assertFalse(
            verify_inclusion_proof(
                tampered_leaf,
                proof["proof_path"],
                proof["merkle_root"],
            )
        )

        # Tampering with a sibling hash in proof_path MUST fail
        if proof["proof_path"]:
            tampered_path = [dict(step) for step in proof["proof_path"]]
            orig = tampered_path[0]["hash"]
            tampered_path[0]["hash"] = ("0" if orig[0] != "0" else "1") + orig[1:]
            self.assertFalse(
                verify_inclusion_proof(
                    proof["leaf_hash"],
                    tampered_path,
                    proof["merkle_root"],
                )
            )

        # Unknown oracle MUST return 404 JSON
        with self.assertRaises(HTTPError) as ctx:
            urlopen(f"{self.base_url}/api/proof/northstar-cae/does_not_exist.hpp", timeout=5.0)
        self.assertEqual(ctx.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
