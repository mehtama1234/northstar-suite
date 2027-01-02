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

    def test_all_thirteen_endpoints_and_live_merkle_proof(self) -> None:
        # 1. GET / -> Zero-CDN interactive portal
        status, ctype, raw_html = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", ctype)
        html_text = raw_html.decode("utf-8")
        self.assertIn("NorthStar-Suite v13.0.0", html_text)
        self.assertIn("NorthStar-EDA", html_text)
        self.assertIn("NorthStar-OR", html_text)
        self.assertIn("100 MW AI Campus End-to-End Co-Design Pipeline", html_text)
        self.assertIn("Multi-Scenario Pareto Frontier", html_text)
        self.assertIn("pareto-frontier-svg", html_text)
        self.assertIn("Closed-Loop SLA Auto-Tuner", html_text)
        self.assertIn("autotune-run-btn", html_text)
        self.assertIn("Campus Resilience &amp; 6-Shock Failure-Mode Stress Matrix", html_text)
        self.assertIn("resilience-run-btn", html_text)
        self.assertIn("24-Hour Digital-Twin Telemetry &amp; Drift-Monitor Engine", html_text)
        self.assertIn("twin-timeline-svg", html_text)
        self.assertIn("twin-run-btn", html_text)
        self.assertIn("Auditable Engineering Compliance Certificate (v11.0.0)", html_text)
        self.assertIn("cert-run-btn", html_text)
        self.assertIn("Next-Gen AI + Solid-State + Quantum Hardware Roadmap (v12.0.0)", html_text)
        self.assertIn("roadmap-run-btn", html_text)
        self.assertIn("Extreme Stress &amp; Reliability Envelope (v13.0.0)", html_text)
        self.assertIn("envelope-run-btn", html_text)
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
        self.assertEqual(health["version"], "13.0.0")
        self.assertEqual(health["suite_version"], "13.0.0")
        self.assertEqual(health["endpoints_total"], 15)
        self.assertEqual(health["overall_status"], "PASS")
        self.assertRegex(health["merkle_root"], r"^[0-9a-f]{64}$")
        self.assertEqual(health["oracles_passed"], 58)
        self.assertEqual(health["oracles_failed"], 0)
        self.assertGreaterEqual(health["engines_loaded"], 4)
        self.assertEqual(health["engines_passed"], health["engines_loaded"])
        self.assertEqual(len(health["loaded_engines"]), 6)
        self.assertEqual(health["campus_pareto_status"], "PASS")
        self.assertEqual(health["campus_autotune_status"], "PASS")
        self.assertTrue(health["campus_autotune_sla_satisfied"])
        self.assertEqual(health["campus_resilience_status"], "PASS")
        self.assertEqual(health["campus_resilience_shocks_passed"], 6)
        self.assertEqual(health["campus_twin_status"], "PASS")
        self.assertEqual(health["campus_twin_hours_total"], 24)
        self.assertEqual(health["campus_twin_drift_hours"], 0)
        self.assertEqual(health["campus_certificate_status"], "PASS")
        self.assertTrue(health["campus_certificate_passed"])
        self.assertEqual(health["campus_certificate_checks_passed"], 6)
        self.assertRegex(health["certificate_merkle_root_sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(health["campus_roadmap_status"], "PASS")
        self.assertTrue(health["campus_roadmap_passed"])
        self.assertEqual(health["campus_roadmap_checks_passed"], 6)
        self.assertRegex(health["roadmap_merkle_root_sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(health["campus_envelope_status"], "PASS")
        self.assertTrue(health["campus_envelope_passed"])
        self.assertEqual(health["campus_envelope_checks_passed"], 6)
        self.assertRegex(health["envelope_merkle_root_sha256"], r"^[0-9a-f]{64}$")

        # 3. GET /api/bundle
        status, ctype, raw_bundle = self._get("/api/bundle")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        bundle = json.loads(raw_bundle.decode("utf-8"))
        self.assertEqual(bundle["schema"], "northstar_master_proof_bundle.v13")
        self.assertEqual(bundle["suite_version"], "13.0.0")
        self.assertEqual(bundle["summary"]["merkle_root"], health["merkle_root"])
        self.assertEqual(len(bundle["oracle_registry"]), 58)

        # 4. GET /api/runtime
        status, ctype, raw_rt = self._get("/api/runtime")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        runtime = json.loads(raw_rt.decode("utf-8"))
        self.assertEqual(runtime["schema"], "northstar_cross_domain_runtime.v13")
        self.assertEqual(runtime["suite_version"], "13.0.0")
        self.assertEqual(runtime["overall_status"], "PASS")
        self.assertEqual(runtime["engines_total"], 6)

        # 5. GET /api/engines
        status, ctype, raw_eng = self._get("/api/engines")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        eng_payload = json.loads(raw_eng.decode("utf-8"))
        self.assertEqual(eng_payload["version"], "13.0.0")
        self.assertEqual(eng_payload["suite_version"], "13.0.0")
        self.assertEqual(eng_payload["endpoints_total"], 15)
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
        self.assertEqual(summary["version"], "13.0.0")
        self.assertEqual(summary["suite_version"], "13.0.0")
        self.assertEqual(summary["endpoints_total"], 15)
        self.assertEqual(summary["schema"], "northstar_master_proof_bundle.v13")
        self.assertEqual(summary["overall_status"], "PASS")
        self.assertEqual(summary["repos_total"], 8)
        self.assertEqual(summary["frozen_oracles_failed"], 0)
        self.assertEqual(summary["frozen_oracles_passed"], 58)
        self.assertGreater(summary["verified_checks"], 0)
        self.assertEqual(summary["merkle_root"], health["merkle_root"])
        self.assertGreater(summary["total_live_pipeline_ms"], 0.0)
        self.assertEqual(summary["campus_pareto_status"], "PASS")
        self.assertEqual(summary["campus_pareto_points_total"], 6)
        self.assertEqual(summary["campus_autotune_status"], "PASS")
        self.assertTrue(summary["campus_autotune_sla_satisfied"])
        self.assertEqual(summary["campus_resilience_status"], "PASS")
        self.assertEqual(summary["campus_resilience_shocks_passed"], 6)
        self.assertEqual(summary["campus_twin_status"], "PASS")
        self.assertEqual(summary["campus_twin_hours_total"], 24)
        self.assertEqual(summary["campus_twin_drift_hours"], 0)
        self.assertEqual(summary["campus_certificate_status"], "PASS")
        self.assertTrue(summary["campus_certificate_passed"])
        self.assertEqual(summary["campus_certificate_checks_passed"], 6)
        self.assertEqual(summary["certificate_merkle_root_sha256"], health["certificate_merkle_root_sha256"])
        self.assertEqual(summary["campus_roadmap_status"], "PASS")
        self.assertTrue(summary["campus_roadmap_passed"])
        self.assertEqual(summary["campus_roadmap_checks_passed"], 6)
        self.assertEqual(summary["roadmap_merkle_root_sha256"], health["roadmap_merkle_root_sha256"])
        self.assertEqual(summary["campus_envelope_status"], "PASS")
        self.assertTrue(summary["campus_envelope_passed"])
        self.assertEqual(summary["campus_envelope_checks_passed"], 6)
        self.assertEqual(summary["envelope_merkle_root_sha256"], health["envelope_merkle_root_sha256"])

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
        self.assertEqual(cd_resp["schema"], "northstar_campus_codesign.v13")
        self.assertEqual(cd_resp["suite_version"], "13.0.0")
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
        self.assertEqual(par_resp["schema"], "northstar_campus_pareto.v13")
        self.assertEqual(par_resp["suite_version"], "13.0.0")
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
        self.assertEqual(at_resp["schema"], "northstar_campus_autotune.v13")
        self.assertEqual(at_resp["suite_version"], "13.0.0")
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

        # 11. POST /api/codesign/resilience (Live 6-Shock Campus Resilience & Failure-Mode Stress-Test Suite)
        status, ctype, raw_rs = self._post_json("/api/codesign/resilience", b"{}")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        rs_resp = json.loads(raw_rs.decode("utf-8"))
        self.assertEqual(rs_resp["schema"], "northstar_campus_resilience.v13")
        self.assertEqual(rs_resp["suite_version"], "13.0.0")
        self.assertTrue(rs_resp["all_shocks_passed"])
        self.assertEqual(rs_resp["overall_status"], "PASS")
        self.assertEqual(rs_resp["shocks_total"], 6)
        self.assertEqual(rs_resp["shocks_passed"], 6)
        self.assertTrue(rs_resp["measured_on_silicon"])
        self.assertFalse(rs_resp["gpu_measured"])
        rs_receipt = rs_resp["merkle_receipt"]
        self.assertRegex(rs_receipt["merkle_root"], r"^[0-9a-f]{64}$")
        self.assertTrue(rs_receipt["all_shock_proofs_verified"])
        for sp in rs_receipt["shock_proofs"]:
            self.assertTrue(
                verify_inclusion_proof(sp["leaf_hash"], sp["proof_path"], rs_receipt["merkle_root"])
            )

        # Custom shock profile via POST /api/codesign/resilience
        custom_rs_payload = json.dumps({"blackstart_buses": 14, "busbar_current_A": 1200.0}).encode("utf-8")
        status, ctype, raw_rs2 = self._post_json("/api/codesign/resilience", custom_rs_payload)
        self.assertEqual(status, 200)
        rs2_resp = json.loads(raw_rs2.decode("utf-8"))
        self.assertTrue(rs2_resp["all_shocks_passed"])
        self.assertEqual(rs2_resp["shock_profile"]["blackstart_buses"], 14)
        self.assertEqual(rs2_resp["shock_profile"]["busbar_current_A"], 1200.0)

        # Malformed JSON on POST /api/codesign/resilience MUST return 400
        with self.assertRaises(HTTPError) as ctx_bad_rs:
            self._post_json("/api/codesign/resilience", b"{bad json")
        self.assertEqual(ctx_bad_rs.exception.code, 400)

        # 12. POST /api/codesign/twin (Live 24-Hour Digital-Twin Telemetry & Drift-Monitor Engine)
        status, ctype, raw_tw = self._post_json("/api/codesign/twin", b"{}")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        tw_resp = json.loads(raw_tw.decode("utf-8"))
        self.assertEqual(tw_resp["schema"], "northstar_campus_twin.v13")
        self.assertEqual(tw_resp["suite_version"], "13.0.0")
        self.assertEqual(tw_resp["overall_status"], "PASS")
        self.assertTrue(tw_resp["all_hours_within_sla"])
        self.assertEqual(tw_resp["hours_total"], 24)
        self.assertEqual(len(tw_resp["hourly_telemetry"]), 24)
        self.assertEqual(tw_resp["summary"]["drift_hours"], 0)
        self.assertGreater(tw_resp["summary"]["total_te_recovered_kwh"], 1000.0)
        self.assertTrue(tw_resp["measured_on_silicon"])
        self.assertFalse(tw_resp["gpu_measured"])
        tw_receipt = tw_resp["merkle_receipt"]
        self.assertRegex(tw_receipt["merkle_root"], r"^[0-9a-f]{64}$")
        self.assertEqual(tw_receipt["leaf_count"], 24)
        self.assertEqual(tw_receipt["tree_height"], 5)
        self.assertTrue(tw_receipt["all_hour_proofs_verified"])
        for hp in tw_receipt["hour_proofs"]:
            self.assertTrue(
                verify_inclusion_proof(hp["leaf_hash"], hp["proof_path"], tw_receipt["merkle_root"])
            )

        # Custom diurnal profile via POST /api/codesign/twin
        custom_tw_payload = json.dumps({"peak_solar_mw": 36.0, "base_ai_load_mw": 74.0}).encode("utf-8")
        status, ctype, raw_tw2 = self._post_json("/api/codesign/twin", custom_tw_payload)
        self.assertEqual(status, 200)
        tw2_resp = json.loads(raw_tw2.decode("utf-8"))
        self.assertTrue(tw2_resp["all_hours_within_sla"])
        self.assertEqual(tw2_resp["profile"]["peak_solar_mw"], 36.0)
        self.assertEqual(tw2_resp["profile"]["base_ai_load_mw"], 74.0)

        # Malformed JSON on POST /api/codesign/twin MUST return 400
        with self.assertRaises(HTTPError) as ctx_bad_tw:
            self._post_json("/api/codesign/twin", b"{bad json")
        self.assertEqual(ctx_bad_tw.exception.code, 400)

        # 13a. GET /api/codesign/certificate (cached or on-demand Compliance Certificate)
        status, ctype, raw_cert_get = self._get("/api/codesign/certificate")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        cert_get = json.loads(raw_cert_get.decode("utf-8"))
        self.assertEqual(cert_get["schema"], "northstar_campus_certificate.v13")
        self.assertEqual(cert_get["suite_version"], "13.0.0")
        self.assertTrue(cert_get["certificate_passed"])
        self.assertEqual(cert_get["checks_passed"], 6)
        self.assertEqual(cert_get["certificate_merkle_root_sha256"], health["certificate_merkle_root_sha256"])

        # 13b. POST /api/codesign/certificate (Live Auditable AI-Campus Engineering Compliance Certificate)
        status, ctype, raw_cert = self._post_json("/api/codesign/certificate", b"{}")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        cert_resp = json.loads(raw_cert.decode("utf-8"))
        self.assertEqual(cert_resp["schema"], "northstar_campus_certificate.v13")
        self.assertEqual(cert_resp["suite_version"], "13.0.0")
        self.assertEqual(cert_resp["overall_status"], "PASS")
        self.assertTrue(cert_resp["certificate_passed"])
        self.assertEqual(cert_resp["checks_total"], 6)
        self.assertEqual(cert_resp["checks_passed"], 6)
        self.assertTrue(cert_resp["measured_on_silicon"])
        self.assertFalse(cert_resp["gpu_measured"])
        cert_root = cert_resp["certificate_merkle_root_sha256"]
        self.assertRegex(cert_root, r"^[0-9a-f]{64}$")
        cert_receipt = cert_resp["merkle_receipt"]
        self.assertEqual(cert_receipt["merkle_root"], cert_root)
        self.assertEqual(cert_receipt["leaf_count"], 9)
        self.assertTrue(cert_receipt["all_check_proofs_verified"])
        for cp in cert_receipt["check_proofs"] + cert_receipt["oracle_proofs"]:
            self.assertTrue(verify_inclusion_proof(cp["leaf_hash"], cp["proof_path"], cert_root))

        # Malformed JSON on POST /api/codesign/certificate MUST return 400
        with self.assertRaises(HTTPError) as ctx_bad_cert:
            self._post_json("/api/codesign/certificate", b"{bad json")
        self.assertEqual(ctx_bad_cert.exception.code, 400)

        # 14a. GET /api/codesign/roadmap (cached or on-demand Frontier Hardware Roadmap)
        status, ctype, raw_road_get = self._get("/api/codesign/roadmap")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        road_get = json.loads(raw_road_get.decode("utf-8"))
        self.assertEqual(road_get["schema"], "northstar_frontier_roadmap.v13")
        self.assertEqual(road_get["suite_version"], "13.0.0")
        self.assertTrue(road_get["roadmap_passed"])
        self.assertEqual(road_get["checks_passed"], 6)
        self.assertEqual(road_get["roadmap_merkle_root_sha256"], health["roadmap_merkle_root_sha256"])

        # 14b. POST /api/codesign/roadmap (Live Next-Gen Frontier Hardware Roadmap)
        status, ctype, raw_road = self._post_json("/api/codesign/roadmap", b"{}")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        road_resp = json.loads(raw_road.decode("utf-8"))
        self.assertEqual(road_resp["schema"], "northstar_frontier_roadmap.v13")
        self.assertEqual(road_resp["suite_version"], "13.0.0")
        self.assertEqual(road_resp["overall_status"], "PASS")
        self.assertTrue(road_resp["roadmap_passed"])
        self.assertEqual(road_resp["checks_total"], 6)
        self.assertEqual(road_resp["checks_passed"], 6)
        self.assertTrue(road_resp["measured_on_silicon"])
        self.assertFalse(road_resp["gpu_measured"])
        road_root = road_resp["roadmap_merkle_root_sha256"]
        self.assertRegex(road_root, r"^[0-9a-f]{64}$")
        road_receipt = road_resp["merkle_receipt"]
        self.assertEqual(road_receipt["merkle_root"], road_root)
        self.assertEqual(road_receipt["leaf_count"], 9)
        self.assertTrue(road_receipt["all_check_proofs_verified"])
        for rp in road_receipt["check_proofs"] + road_receipt["oracle_proofs"]:
            self.assertTrue(verify_inclusion_proof(rp["leaf_hash"], rp["proof_path"], road_root))

        # Malformed JSON on POST /api/codesign/roadmap MUST return 400
        with self.assertRaises(HTTPError) as ctx_bad_road:
            self._post_json("/api/codesign/roadmap", b"{bad json")
        self.assertEqual(ctx_bad_road.exception.code, 400)

        # 15a. GET /api/codesign/envelope (cached or on-demand Extreme Stress & Reliability Envelope)
        status, ctype, raw_env_get = self._get("/api/codesign/envelope")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        env_get = json.loads(raw_env_get.decode("utf-8"))
        self.assertEqual(env_get["schema"], "northstar_campus_envelope.v13")
        self.assertEqual(env_get["suite_version"], "13.0.0")
        self.assertTrue(env_get["envelope_passed"])
        self.assertEqual(env_get["checks_passed"], 6)
        self.assertEqual(env_get["envelope_merkle_root_sha256"], health["envelope_merkle_root_sha256"])

        # 15b. POST /api/codesign/envelope (Live Extreme Stress & Reliability Envelope)
        status, ctype, raw_env = self._post_json("/api/codesign/envelope", b"{}")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        env_resp = json.loads(raw_env.decode("utf-8"))
        self.assertEqual(env_resp["schema"], "northstar_campus_envelope.v13")
        self.assertEqual(env_resp["suite_version"], "13.0.0")
        self.assertEqual(env_resp["overall_status"], "PASS")
        self.assertTrue(env_resp["envelope_passed"])
        self.assertEqual(env_resp["checks_total"], 6)
        self.assertEqual(env_resp["checks_passed"], 6)
        self.assertTrue(env_resp["measured_on_silicon"])
        self.assertFalse(env_resp["gpu_measured"])
        env_root = env_resp["envelope_merkle_root_sha256"]
        self.assertRegex(env_root, r"^[0-9a-f]{64}$")
        env_receipt = env_resp["merkle_receipt"]
        self.assertEqual(env_receipt["merkle_root"], env_root)
        self.assertEqual(env_receipt["leaf_count"], 9)
        self.assertTrue(env_receipt["all_check_proofs_verified"])
        for ep in env_receipt["check_proofs"] + env_receipt["oracle_proofs"]:
            self.assertTrue(verify_inclusion_proof(ep["leaf_hash"], ep["proof_path"], env_root))

        # Malformed JSON on POST /api/codesign/envelope MUST return 400
        with self.assertRaises(HTTPError) as ctx_bad_env:
            self._post_json("/api/codesign/envelope", b"{bad json")
        self.assertEqual(ctx_bad_env.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
