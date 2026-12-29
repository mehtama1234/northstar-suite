#!/usr/bin/env python3
"""
NorthStar-Suite v3.0.0 — Live 6-Engine Cross-Domain C ABI Integration Test.

Runs the unified End-to-End AI Data-Center & Quantum Co-Design Pipeline in a
single Python process against the compiled sibling .so libraries and asserts
that every loaded engine returns exit 0 and satisfies exact mathematical,
physics, quantum, and formal verification bounds:
  - Grid:    ||r|| < 1e-11 (PF & CPF), margin_mw > 0, 0 cyber misses (+25σ WLS)
  - CAE:     ||r|| < 1e-11 (2D Thermal MG & Micro-Channel FSI), oracle_pass=True
  - Mat:     auto-detected (PASS with NaCl Ewald, Li+ CI-NEB, Cahn-Hilliard if .so built)
  - Kernel:  FP16 < 1e-5, AWQ INT4 g128 < 1e-4, StreamingLLM < 1e-5 & sinks intact
  - Verify:  100.0% formal certification (Lyapunov UNSAT & k-Induction Base+Step DRAT)
  - Quantum: auto-detected (PASS with GHZ, Stabilizer-1024, VQE H2, Surface-Code QEC if .so built, else pending)
"""

from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest

SUITE_ROOT = Path(__file__).resolve().parent.parent
BASE_DIR = Path("/home/antigravity")
sys.path.insert(0, str(SUITE_ROOT / "python"))

from northstar_suite.runtime import run_co_design_pipeline  # noqa: E402


class TestCrossDomainE2E(unittest.TestCase):
    def test_live_co_design_pipeline_all_loaded_engines(self) -> None:
        out_path = SUITE_ROOT / "results" / "cross_domain_runtime_v3.json"
        telemetry = run_co_design_pipeline(base_dir=BASE_DIR, output_path=out_path)

        # Output artifact written & valid JSON
        self.assertTrue(out_path.is_file())
        persisted = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertEqual(persisted["schema"], "northstar_cross_domain_runtime.v3")
        self.assertEqual(persisted["suite_version"], "3.0.0")
        self.assertEqual(telemetry["overall_status"], "PASS")
        self.assertEqual(telemetry["engines_total"], 6)
        self.assertEqual(telemetry["engines_failed"], 0)
        self.assertGreaterEqual(telemetry["engines_loaded"], 4)
        self.assertEqual(telemetry["engines_passed"], telemetry["engines_loaded"])

        by_id = {e["engine_id"]: e for e in telemetry["engines"]}
        self.assertEqual(
            set(by_id.keys()),
            {
                "northstar-grid",
                "northstar-cae",
                "northstar-mat",
                "northstar-kernel",
                "northstar-verify",
                "northstar-quantum",
            },
        )

        # Every loaded engine must exit 0 with valid SHA-256 of its .so
        for eng in telemetry["engines"]:
            if eng["loaded"]:
                self.assertEqual(eng["exit_code"], 0, f"{eng['engine_id']} exit_code != 0")
                self.assertEqual(eng["status"], "PASS", f"{eng['engine_id']} status != PASS")
                self.assertRegex(eng["library_sha256"], r"^[0-9a-f]{64}$")

        # 1. Grid assertions
        grid = by_id["northstar-grid"]
        self.assertTrue(grid["loaded"])
        pf = grid["checks"]["ieee30_ac_power_flow"]
        self.assertEqual(pf["rc"], 0)
        self.assertTrue(pf["converged"])
        self.assertTrue(pf["oracle_ok"])
        self.assertLess(pf["max_mismatch_pu"], 1e-11)

        cpf = grid["checks"]["ieee30_cpf_pv_margin"]
        self.assertEqual(cpf["rc"], 0)
        self.assertTrue(cpf["oracle_ok"])
        self.assertTrue(cpf["beyond_collapse_ok"])
        self.assertGreater(cpf["margin_mw"], 0.0)
        self.assertLess(cpf["max_mismatch_pu"], 1e-11)

        wls = grid["checks"]["ieee30_wls_cyber_25sigma"]
        self.assertEqual(wls["rc"], 0)
        self.assertTrue(wls["oracle_ok"])
        self.assertTrue(wls["attack_detected"])
        self.assertTrue(wls["exact_localized"])
        self.assertEqual(wls["cyber_misses"], 0)

        # 2. CAE assertions
        cae = by_id["northstar-cae"]
        self.assertTrue(cae["loaded"])
        th = cae["checks"]["gpu_coldplate_thermal_mg_2d"]
        self.assertEqual(th["rc"], 0)
        self.assertTrue(th["oracle_pass"])
        self.assertLess(th["residual_inf"], 1e-11)
        self.assertGreater(th["T_max_C"], 25.0)

        fsi = cae["checks"]["microchannel_fsi"]
        self.assertEqual(fsi["rc"], 0)
        self.assertTrue(fsi["oracle_pass"])
        self.assertLess(fsi["residual_inf"], 1e-11)
        self.assertGreater(fsi["max_deflection_um"], 0.0)

        # 3. Mat assertions (auto-detected)
        mat = by_id["northstar-mat"]
        mat_so = BASE_DIR / "northstar-mat" / "lib" / "libnorthstar_mat.so"
        if mat_so.is_file():
            self.assertTrue(mat["loaded"])
            self.assertEqual(mat["exit_code"], 0)
            self.assertEqual(mat["status"], "PASS")
            for k in ("nacl_ewald_madelung", "li_cineb_barrier", "cahn_hilliard_step"):
                self.assertIn(k, mat["checks"])
                self.assertTrue(mat["checks"][k]["passed"], f"Mat check {k} failed")
            self.assertLess(mat["checks"]["nacl_ewald_madelung"]["abs_err"], 1e-8)
            self.assertGreater(mat["checks"]["li_cineb_barrier"]["barrier_eV"], 0.0)
            self.assertLess(mat["checks"]["cahn_hilliard_step"]["mass_drift"], 1e-10)
        else:
            self.assertFalse(mat["loaded"])
            self.assertEqual(mat["status"], "pending")

        # 4. Kernel assertions
        kern = by_id["northstar-kernel"]
        self.assertTrue(kern["loaded"])
        self.assertTrue(kern["checks"]["fp16_matmul"]["passed"])
        self.assertLess(kern["checks"]["fp16_matmul"]["max_abs_err_vs_fp64"], 1e-5)
        self.assertTrue(kern["checks"]["awq_int4_g128_matmul"]["passed"])
        self.assertLess(kern["checks"]["awq_int4_g128_matmul"]["max_abs_err_vs_fp64"], 1e-4)
        self.assertTrue(kern["checks"]["streaming_sink_attn_step"]["passed"])
        self.assertTrue(kern["checks"]["streaming_sink_attn_step"]["sinks_preserved"])
        self.assertLess(kern["checks"]["streaming_sink_attn_step"]["max_abs_err_vs_fp64"], 1e-5)

        # 5. Verify assertions
        ver = by_id["northstar-verify"]
        self.assertTrue(ver["loaded"])
        self.assertEqual(ver["certification_rate_pct"], 100.0)
        lyap = ver["checks"]["nra_lyapunov_stability"]
        self.assertEqual(lyap["rc"], 0)
        self.assertTrue(lyap["certified"])
        self.assertLess(lyap["max_sup_vdot"], 0.0)
        self.assertGreater(lyap["leaf_count"], 0)

        kind = ver["checks"]["railway_kinduction_infinite_horizon"]
        self.assertEqual(kind["rc"], 0)
        self.assertTrue(kind["certified"])
        self.assertGreater(kind["base_drat_steps"], 0)
        self.assertGreater(kind["step_drat_steps"], 0)

        # 6. Quantum assertions (auto-detected)
        quantum = by_id["northstar-quantum"]
        quantum_so = BASE_DIR / "northstar-quantum" / "lib" / "libnorthstar_quantum.so"
        if quantum_so.is_file():
            self.assertTrue(quantum["loaded"])
            self.assertEqual(quantum["exit_code"], 0)
            self.assertEqual(quantum["status"], "PASS")
            for k in ("ghz_statevec", "stabilizer_1024", "vqe_h2", "surface_code_qec"):
                self.assertIn(k, quantum["checks"])
                self.assertTrue(quantum["checks"][k]["passed"], f"Quantum check {k} failed")
        else:
            self.assertFalse(quantum["loaded"])
            self.assertEqual(quantum["status"], "pending")


if __name__ == "__main__":
    unittest.main()
