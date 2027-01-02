#!/usr/bin/env python3
"""
NorthStar-Suite v8.0.0 — Live HTTP Control-Plane End-to-End Test (10 Endpoints).

Spawns `northstar_suite.server.create_server` on an ephemeral port (port=0),
exercises all 10 HTTP endpoints via `urllib.request`:
  1. GET  /
  2. GET  /health
  3. GET  /api/bundle
  4. GET  /api/runtime
  5. GET  /api/engines
  6. GET  /api/summary
  7. GET  /api/proof/<repo>/<oracle_basename>
  8. POST /api/codesign
  9. POST /api/codesign/pareto
 10. POST /api/codesign/autotune
Verifies live O(log N) RFC-6962 Merkle inclusion proofs (Master, Co-Design, Pareto, Auto-Tuner),
tamper detection, and error handling, then cleanly shuts down the server.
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
from urllib.request import Request, urlopen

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

    def _post_json(self, path: str, body: bytes = b"") -> tuple[int, str, bytes]:
        req = Request(
            f"{self.base_url}{path}",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(req, timeout=30.0) as resp:
            return resp.status, resp.headers.get("Content-Type", ""), resp.read()

    def test_all_ten_endpoints_and_live_merkle_proof(self) -> None:
        # 1. GET / -> Zero-CDN interactive portal
        status, ctype, raw_html = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", ctype)
        html_text = raw_html.decode("utf-8")
        self.assertIn("NorthStar-Suite v8.0.0", html_text)
        self.assertIn("NorthStar-EDA", html_text)
        self.assertIn("NorthStar-OR", html_text)
        self.assertIn("100 MW AI Campus End-to-End Co-Design Pipeline", html_text)
        self.assertIn("Multi-Scenario Pareto Frontier", html_text)
        self.assertIn("pareto-frontier-svg", html_text)
        self.assertIn("Closed-Loop SLA Auto-Tuner", html_text)
        self.assertIn("autotune-run-btn", html_text)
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
        self.assertEqual(health["suite_version"], "8.0.0")
        self.assertEqual(health["overall_status"], "PASS")
        self.assertRegex(health["merkle_root"], r"^[0-9a-f]{64}$")
        self.assertEqual(health["oracles_passed"], 43)
        self.assertEqual(health["oracles_failed"], 0)
        self.assertGreaterEqual(health["engines_loaded"], 4)
        self.assertEqual(health["engines_passed"], health["engines_loaded"])
        self.assertEqual(len(health["loaded_engines"]), 6)
        self.assertEqual(health["campus_pareto_status"], "PASS")
        self.assertEqual(health["campus_autotune_status"], "PASS")
        self.assertTrue(health["campus_autotune_sla_satisfied"])

        # 3. GET /api/bundle
        status, ctype, raw_bundle = self._get("/api/bundle")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        bundle = json.loads(raw_bundle.decode("utf-8"))
        self.assertEqual(bundle["schema"], "northstar_master_proof_bundle.v8")
        self.assertEqual(bundle["suite_version"], "8.0.0")
        self.assertEqual(bundle["summary"]["merkle_root"], health["merkle_root"])
        self.assertEqual(len(bundle["oracle_registry"]), 43)

        # 4. GET /api/runtime
        status, ctype, raw_rt = self._get("/api/runtime")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        runtime = json.loads(raw_rt.decode("utf-8"))
        self.assertEqual(runtime["schema"], "northstar_cross_domain_runtime.v8")
        self.assertEqual(runtime["suite_version"], "8.0.0")
        self.assertEqual(runtime["overall_status"], "PASS")
        self.assertEqual(runtime["engines_total"], 6)

        # 5. GET /api/engines
        status, ctype, raw_eng = self._get("/api/engines")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        eng_payload = json.loads(raw_eng.decode("utf-8"))
        self.assertEqual(eng_payload["suite_version"], "8.0.0")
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
        self.assertEqual(summary["suite_version"], "8.0.0")
        self.assertEqual(summary["schema"], "northstar_master_proof_bundle.v8")
        self.assertEqual(summary["overall_status"], "PASS")
        self.assertEqual(summary["repos_total"], 8)
        self.assertEqual(summary["frozen_oracles_failed"], 0)
        self.assertEqual(summary["frozen_oracles_passed"], 43)
        self.assertGreater(summary["verified_checks"], 0)
        self.assertEqual(summary["merkle_root"], health["merkle_root"])
        self.assertGreater(summary["total_live_pipeline_ms"], 0.0)
        self.assertEqual(summary["campus_pareto_status"], "PASS")
        self.assertEqual(summary["campus_pareto_points_total"], 6)
        self.assertEqual(summary["campus_autotune_status"], "PASS")
        self.assertTrue(summary["campus_autotune_sla_satisfied"])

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

        self.assertTrue(
            verify_inclusion_proof(
                proof["leaf_hash"],
                proof["proof_path"],
                proof["merkle_root"],
            )
        )

        tampered_leaf = ("0" if proof["leaf_hash"][0] != "0" else "1") + proof["leaf_hash"][1:]
        self.assertFalse(
            verify_inclusion_proof(
                tampered_leaf,
                proof["proof_path"],
                proof["merkle_root"],
            )
        )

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

        # 8. POST /api/codesign (live 7-stage 100 MW AI Campus Co-Design Pipeline)
        scenario_payload = json.dumps({"campus_power_mw": 120.0, "kv_context_len": 128}).encode("utf-8")
        status, ctype, raw_cd = self._post_json("/api/codesign", scenario_payload)
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        cd_resp = json.loads(raw_cd.decode("utf-8"))
        self.assertEqual(cd_resp["schema"], "northstar_campus_codesign.v8")
        self.assertEqual(cd_resp["suite_version"], "8.0.0")
        self.assertTrue(cd_resp["all_stages_passed"])
        self.assertTrue(cd_resp["measured_on_silicon"])
        self.assertFalse(cd_resp["gpu_measured"])
        self.assertEqual(cd_resp["stages_total"], 7)
        self.assertEqual(cd_resp["stages_passed"], 7)
        self.assertEqual(cd_resp["scenario"]["campus_power_mw"], 120.0)
        self.assertEqual(cd_resp["scenario"]["kv_context_len"], 128)
        cd_receipt = cd_resp["merkle_receipt"]
        self.assertRegex(cd_receipt["merkle_root"], r"^[0-9a-f]{64}$")
        self.assertTrue(cd_receipt["all_stage_proofs_verified"])
        for sp in cd_receipt["stage_proofs"]:
            self.assertTrue(
                verify_inclusion_proof(sp["leaf_hash"], sp["proof_path"], cd_receipt["merkle_root"])
            )

        # Malformed JSON on POST /api/codesign MUST return 400
        with self.assertRaises(HTTPError) as ctx_bad:
            self._post_json("/api/codesign", b"{bad json")
        self.assertEqual(ctx_bad.exception.code, 400)

        # 9. POST /api/codesign/pareto (Live Multi-Scenario Pareto Co-Design Engine)
        status, ctype, raw_par = self._post_json("/api/codesign/pareto", b"{}")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        par_resp = json.loads(raw_par.decode("utf-8"))
        self.assertEqual(par_resp["schema"], "northstar_campus_pareto.v8")
        self.assertEqual(par_resp["suite_version"], "8.0.0")
        self.assertTrue(par_resp["all_points_verified"])
        self.assertTrue(par_resp["measured_on_silicon"])
        self.assertFalse(par_resp["gpu_measured"])
        self.assertEqual(par_resp["points_total"], 6)
        self.assertGreaterEqual(par_resp["pareto_frontier_count"], 2)
        par_receipt = par_resp["merkle_receipt"]
        self.assertRegex(par_receipt["merkle_root"], r"^[0-9a-f]{64}$")
        self.assertTrue(par_receipt["all_point_proofs_verified"])
        for pp in par_receipt["point_proofs"]:
            self.assertTrue(
                verify_inclusion_proof(pp["leaf_hash"], pp["proof_path"], par_receipt["merkle_root"])
            )

        # Malformed JSON on POST /api/codesign/pareto MUST return 400
        with self.assertRaises(HTTPError) as ctx_bad_par:
            self._post_json("/api/codesign/pareto", b"{bad json")
        self.assertEqual(ctx_bad_par.exception.code, 400)

        # 10. POST /api/codesign/autotune (Live Closed-Loop Multi-Domain SLA Auto-Tuner)
        status, ctype, raw_at = self._post_json("/api/codesign/autotune", b"{}")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        at_resp = json.loads(raw_at.decode("utf-8"))
        self.assertEqual(at_resp["schema"], "northstar_campus_autotune.v8")
        self.assertEqual(at_resp["suite_version"], "8.0.0")
        self.assertTrue(at_resp["sla_satisfied"])
        self.assertEqual(at_resp["overall_status"], "PASS")
        self.assertTrue(at_resp["measured_on_silicon"])
        self.assertFalse(at_resp["gpu_measured"])
        self.assertIsNotNone(at_resp["winning_config"])
        self.assertEqual(at_resp["sla_margins"]["formal_violations"], 0)
        at_receipt = at_resp["merkle_receipt"]
        self.assertRegex(at_receipt["merkle_root"], r"^[0-9a-f]{64}$")
        self.assertTrue(at_receipt["all_candidate_proofs_verified"])
        for cp in at_receipt["candidate_proofs"]:
            self.assertTrue(
                verify_inclusion_proof(cp["leaf_hash"], cp["proof_path"], at_receipt["merkle_root"])
            )

        # Infeasible SLA via POST /api/codesign/autotune MUST return 200 with sla_satisfied=False
        infeas_payload = json.dumps({"max_cost_usd": 50000.0, "max_temp_c": 40.0}).encode("utf-8")
        status, ctype, raw_inf = self._post_json("/api/codesign/autotune", infeas_payload)
        self.assertEqual(status, 200)
        inf_resp = json.loads(raw_inf.decode("utf-8"))
        self.assertFalse(inf_resp["sla_satisfied"])
        self.assertEqual(inf_resp["overall_status"], "INFEASIBLE")
        self.assertIsNone(inf_resp["winning_config"])
        self.assertGreaterEqual(len(inf_resp["sla_violations"]), 1)

        # Malformed JSON on POST /api/codesign/autotune MUST return 400
        with self.assertRaises(HTTPError) as ctx_bad_at:
            self._post_json("/api/codesign/autotune", b"{bad json")
        self.assertEqual(ctx_bad_at.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
