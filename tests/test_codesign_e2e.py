#!/usr/bin/env python3
"""
NorthStar-Suite v11.0.0 — 100 MW AI Campus 7-Stage Co-Design, Pareto, SLA Auto-Tuner, 6-Shock Resilience, 24-Hour Digital-Twin & Compliance Certificate E2E Test.

Verifies:
1. All 7 cross-domain stages execute live on silicon against the 8 flagship NorthStar repos.
2. Live Multi-Scenario Pareto Sweep v11 (incorporating live Mat v9 DFN battery energy).
3. Live Closed-Loop Multi-Domain SLA Auto-Tuner (both feasible default SLA and infeasible
   SLA handling), exact SLA margins, 0 formal violations, RFC-6962 Merkle proofs & tamper detection.
4. Live 6-Shock Campus Resilience & Failure-Mode Stress-Test Suite (Grid, CAE, Verify)
   with 5th RFC-6962 Resilience Merkle Root & tamper detection.
5. Live 24-Hour Digital-Twin Telemetry & Drift-Monitor Engine (all 6 C-ABI engines, live Mat v9 ZT)
   with 6th RFC-6962 Digital-Twin Merkle Root (24 leaves, height 5) & tamper detection.
6. Live Auditable AI-Campus Engineering Compliance Certificate (Grid v10, CAE v10, Verify v10)
   with 7th RFC-6962 Compliance Certificate Merkle Root & tamper detection.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest

SUITE_ROOT = Path(__file__).resolve().parent.parent
BASE_DIR = Path("/home/antigravity")
sys.path.insert(0, str(SUITE_ROOT / "python"))

from northstar_suite.codesign_pipeline import (  # noqa: E402
    compute_pareto_dominance,
    run_campus_autotuner,
    run_campus_codesign,
    run_campus_compliance_certificate,
    run_campus_digital_twin,
    run_campus_pareto_sweep,
    run_campus_resilience_suite,
    run_campus_stress_envelope,
    run_frontier_hardware_roadmap,
)
from northstar_suite.merkle import verify_inclusion_proof  # noqa: E402


class TestCampusCodesignE2E(unittest.TestCase):
    def test_seven_stage_pipeline_and_merkle_tamper_detection(self) -> None:
        out_path = SUITE_ROOT / "results" / "codesign_campus_v13.json"
        res = run_campus_codesign(workspace_root=BASE_DIR, output_path=out_path)

        self.assertTrue(out_path.is_file())
        persisted = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertEqual(persisted["schema"], "northstar_campus_codesign.v13")
        self.assertEqual(persisted["suite_version"], "13.0.0")
        self.assertTrue(persisted["measured_on_silicon"])
        self.assertFalse(persisted["gpu_measured"])
        self.assertTrue(persisted["all_stages_passed"])
        self.assertEqual(persisted["overall_status"], "PASS")
        self.assertEqual(persisted["stages_total"], 7)
        self.assertEqual(persisted["stages_passed"], 7)
        self.assertEqual(len(persisted["stages"]), 7)

        by_stage = {st["stage"]: st for st in persisted["stages"]}
        for idx in range(1, 8):
            self.assertTrue(by_stage[idx]["passed"], f"Stage {idx} failed")
            self.assertRegex(by_stage[idx]["stage_digest"], r"^[0-9a-f]{64}$")

        # Stage 1: Kernel v23
        s1 = by_stage[1]["outputs"]
        self.assertEqual(s1["kv_compression_x"], 4.0)
        self.assertLess(s1["flash_decode_max_abs_err_fp64"], 1e-5)
        self.assertLess(s1["mamba2_ssd_max_abs_err_fp64"], 1e-5)
        self.assertLess(s1["sparse24_int8_max_abs_err_fp64"], 1e-5)
        self.assertEqual(s1["sparse24_compression_vs_fp32_x"], 6.4)

        # Stage 2: CAE v8
        s2 = by_stage[2]["outputs"]
        self.assertLess(s2["lbm_mass_conservation_residual"], 1e-13)
        self.assertGreater(s2["column_safety_factor"], 1.0)
        self.assertGreater(s2["cht_3d_pinfin_T_max_C"], 25.0)
        self.assertLess(s2["cht_3d_energy_err"], 1e-10)
        self.assertGreater(s2["vibro_peak_spl_db"], 0.0)

        # Stage 3: Grid v8
        s3 = by_stage[3]["outputs"]
        self.assertEqual(s3["dlr_temp_violations"], 0)
        self.assertGreater(s3["dlr_cost_savings_pct"], 0.0)
        self.assertGreaterEqual(s3["pss_damping_after_pct"], 15.0)
        self.assertGreater(s3["microgrid_cost_savings_pct"], 0.0)
        self.assertGreater(s3["microgrid_peak_reduction_pct"], 0.0)
        self.assertGreaterEqual(s3["gfm_vsm_nadir_hz"], 59.50)

        # Stage 4: Mat v8
        s4 = by_stage[4]["outputs"]
        self.assertAlmostEqual(s4["rtd_peak_transmission"], 1.0, places=10)
        self.assertEqual(s4["phonon_soft_modes"], 0)
        self.assertGreater(s4["dfn_battery_spec_energy_Wh_kg"], 150.0)
        self.assertLess(s4["dfn_battery_mass_rel_err"], 1e-10)
        self.assertLess(abs(s4["kubo_plateau_sigma_over_sigma0"] - 1.0), 0.05)
        self.assertLess(s4["kubo_kk_err"], 1e-4)

        # Stage 5: Verify v8
        s5 = by_stage[5]["outputs"]
        self.assertEqual(s5["unsoundness_rate_pct"], 0.0)
        self.assertTrue(s5["auflia_certified"])
        self.assertTrue(s5["fp_affine_certified"])
        self.assertTrue(s5["nn_crown_certified"])
        self.assertGreater(s5["nn_crown_tightening_x"], 1.0)
        self.assertTrue(s5["timed_automaton_certified"])
        self.assertGreaterEqual(s5["timed_automaton_zones"], 1)

        # Stage 6: Quantum v6
        s6 = by_stage[6]["outputs"]
        self.assertAlmostEqual(s6["qldpc_syndrome_satisfaction_pct"], 100.0, places=3)
        self.assertLess(s6["msd_p_out_r2"], s6["msd_p_out_r1"])
        self.assertLess(s6["msd_p_out_r1"], s6["msd_p_in"])
        self.assertLess(s6["qite_energy_err"], 1e-9)
        self.assertEqual(s6["lattice_surgery_basis_passed"], 4)
        self.assertAlmostEqual(s6["lattice_surgery_stab_invariance_pct"], 100.0, places=3)

        # Stage 7: EDA v15 + OR Wave 41
        s7 = by_stage[7]["outputs"]
        self.assertTrue(s7["northstar_eda_verified"])
        self.assertTrue(s7["northstar_or_oracle_verified"])
        self.assertGreaterEqual(s7["northstar_or_domains_detected"], 38)

        # RFC-6962 Binary Merkle Receipt verification & tamper detection
        receipt = persisted["merkle_receipt"]
        mroot = receipt["merkle_root"]
        self.assertRegex(mroot, r"^[0-9a-f]{64}$")
        self.assertEqual(receipt["leaf_count"], 7)
        self.assertTrue(receipt["all_stage_proofs_verified"])
        self.assertEqual(len(receipt["stage_proofs"]), 7)

        for sp in receipt["stage_proofs"]:
            self.assertTrue(verify_inclusion_proof(sp["leaf_hash"], sp["proof_path"], mroot))
            bad_leaf = ("0" if sp["leaf_hash"][0] != "0" else "1") + sp["leaf_hash"][1:]
            self.assertFalse(verify_inclusion_proof(bad_leaf, sp["proof_path"], mroot))
            bad_path = [dict(step) for step in sp["proof_path"]]
            h0 = bad_path[0]["hash"]
            bad_path[0]["hash"] = ("0" if h0[0] != "0" else "1") + h0[1:]
            self.assertFalse(verify_inclusion_proof(sp["leaf_hash"], bad_path, mroot))

        # Determinism check: identical scenario produces identical Merkle Root
        res2 = run_campus_codesign(workspace_root=BASE_DIR)
        self.assertEqual(res["merkle_receipt"]["merkle_root"], res2["merkle_receipt"]["merkle_root"])

    def test_multi_scenario_pareto_sweep_and_merkle_tamper_detection(self) -> None:
        out_path = SUITE_ROOT / "results" / "codesign_pareto_v13.json"
        pareto = run_campus_pareto_sweep(base_dir=BASE_DIR, output_path=out_path)

        self.assertTrue(out_path.is_file())
        persisted = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertEqual(persisted["schema"], "northstar_campus_pareto.v13")
        self.assertEqual(persisted["suite_version"], "13.0.0")
        self.assertTrue(persisted["measured_on_silicon"])
        self.assertFalse(persisted["gpu_measured"])
        self.assertTrue(persisted["all_points_verified"])
        self.assertEqual(persisted["overall_status"], "PASS")
        self.assertEqual(persisted["points_total"], 6)
        self.assertGreaterEqual(persisted["pareto_frontier_count"], 2)
        self.assertGreaterEqual(persisted["dominated_count"], 1)
        self.assertEqual(
            persisted["pareto_frontier_count"] + persisted["dominated_count"],
            persisted["points_total"],
        )

        # Verify Pareto dominance mathematical invariant on every point
        pts = persisted["points"]
        for p in pts:
            self.assertTrue(p["verified"])
            self.assertTrue(p["formal_certified"])
            self.assertGreaterEqual(p["gfm_nadir_hz"], 59.50)
            self.assertGreater(p["battery_spec_energy_Wh_kg"], 150.0)
            self.assertLess(p["battery_mass_rel_err"], 1e-10)
            if p["pareto_optimal"]:
                self.assertEqual(p["dominated_by"], [])
                for q in pts:
                    if q["config_id"] == p["config_id"]:
                        continue
                    dominates = (
                        q["daily_cost_usd"] <= p["daily_cost_usd"]
                        and q["cht_3d_T_max_C"] <= p["cht_3d_T_max_C"]
                        and q["gfm_nadir_hz"] >= p["gfm_nadir_hz"]
                        and (
                            q["daily_cost_usd"] < p["daily_cost_usd"]
                            or q["cht_3d_T_max_C"] < p["cht_3d_T_max_C"]
                            or q["gfm_nadir_hz"] > p["gfm_nadir_hz"]
                        )
                    )
                    self.assertFalse(dominates, f"{q['config_id']} unexpectedly dominates {p['config_id']}")
            else:
                self.assertGreaterEqual(len(p["dominated_by"]), 1)

        # Verify RFC-6962 Pareto Merkle Receipt & tamper detection
        receipt = persisted["merkle_receipt"]
        proot = receipt["merkle_root"]
        self.assertRegex(proot, r"^[0-9a-f]{64}$")
        self.assertEqual(receipt["leaf_count"], 6)
        self.assertTrue(receipt["all_point_proofs_verified"])
        for pp in receipt["point_proofs"]:
            self.assertTrue(verify_inclusion_proof(pp["leaf_hash"], pp["proof_path"], proot))
            bad_leaf = ("0" if pp["leaf_hash"][0] != "0" else "1") + pp["leaf_hash"][1:]
            self.assertFalse(verify_inclusion_proof(bad_leaf, pp["proof_path"], proot))

        # Synthetic hard-constraint test: uncertified point can never be Pareto-optimal
        synth = [
            {"config_id": "A", "daily_cost_usd": 100.0, "cht_3d_T_max_C": 50.0, "gfm_nadir_hz": 59.9, "formal_certified": False},
            {"config_id": "B", "daily_cost_usd": 200.0, "cht_3d_T_max_C": 80.0, "gfm_nadir_hz": 59.6, "formal_certified": True},
        ]
        compute_pareto_dominance(synth)
        self.assertFalse(synth[0]["pareto_optimal"])
        self.assertTrue(synth[1]["pareto_optimal"])

    def test_closed_loop_sla_autotuner_feasible_infeasible_and_merkle_tamper(self) -> None:
        out_path = SUITE_ROOT / "results" / "codesign_autotune_v13.json"
        at = run_campus_autotuner(base_dir=BASE_DIR, output_path=out_path)

        self.assertTrue(out_path.is_file())
        persisted = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertEqual(persisted["schema"], "northstar_campus_autotune.v13")
        self.assertEqual(persisted["suite_version"], "13.0.0")
        self.assertTrue(persisted["measured_on_silicon"])
        self.assertFalse(persisted["gpu_measured"])
        self.assertTrue(persisted["sla_satisfied"])
        self.assertEqual(persisted["overall_status"], "PASS")
        self.assertTrue(persisted["all_candidates_verified"])
        self.assertGreaterEqual(persisted["candidates_evaluated"], 8)
        self.assertGreaterEqual(persisted["feasible_candidates_count"], 1)
        self.assertTrue(persisted["coprocessor_gate"]["all_passed"])

        win = persisted["winning_config"]
        self.assertIsNotNone(win)
        sla = persisted["sla_targets"]
        self.assertLessEqual(win["daily_cost_usd"], sla["max_cost_usd"])
        self.assertLessEqual(win["cht_3d_T_max_C"], sla["max_temp_c"])
        self.assertGreaterEqual(win["gfm_nadir_hz"], sla["min_nadir_hz"])
        self.assertGreaterEqual(win["battery_spec_energy_Wh_kg"], sla["min_battery_wh_kg"])
        self.assertTrue(win["formal_certified"])

        margins = persisted["sla_margins"]
        self.assertGreaterEqual(margins["cost_margin_usd"], 0.0)
        self.assertGreaterEqual(margins["temp_margin_c"], 0.0)
        self.assertGreaterEqual(margins["nadir_margin_hz"], 0.0)
        self.assertGreaterEqual(margins["battery_margin_wh_kg"], 0.0)
        self.assertEqual(margins["formal_violations"], 0)
        self.assertEqual(persisted["sla_violations"], [])

        # Verify winning config is strictly the lowest-cost feasible candidate in trace
        feasible_costs = [r["daily_cost_usd"] for r in persisted["search_trace"] if r["sla_feasible"]]
        self.assertEqual(win["daily_cost_usd"], min(feasible_costs))

        # Verify RFC-6962 Auto-Tuner Merkle Receipt & tamper detection
        receipt = persisted["merkle_receipt"]
        aroot = receipt["merkle_root"]
        self.assertRegex(aroot, r"^[0-9a-f]{64}$")
        self.assertTrue(receipt["all_candidate_proofs_verified"])
        self.assertEqual(receipt["leaf_count"], persisted["candidates_evaluated"] + 1)
        for cp in receipt["candidate_proofs"]:
            self.assertTrue(verify_inclusion_proof(cp["leaf_hash"], cp["proof_path"], aroot))
            bad_leaf = ("0" if cp["leaf_hash"][0] != "0" else "1") + cp["leaf_hash"][1:]
            self.assertFalse(verify_inclusion_proof(bad_leaf, cp["proof_path"], aroot))
        dp = receipt["decision_proof"]
        self.assertTrue(verify_inclusion_proof(dp["leaf_hash"], dp["proof_path"], aroot))

        # Infeasible SLA test: must return cleanly without crashing
        infeasible = run_campus_autotuner(
            sla_targets={
                "max_cost_usd": 50000.0,
                "max_temp_c": 40.0,
                "min_nadir_hz": 59.999,
                "min_battery_wh_kg": 400.0,
                "require_formal_safe": True,
            },
            base_dir=BASE_DIR,
        )
        self.assertFalse(infeasible["sla_satisfied"])
        self.assertEqual(infeasible["overall_status"], "INFEASIBLE")
        self.assertIsNone(infeasible["winning_config"])
        self.assertIsNotNone(infeasible["nearest_feasible"])
        self.assertGreaterEqual(len(infeasible["sla_violations"]), 1)
        self.assertTrue(infeasible["all_candidates_verified"])
        self.assertTrue(infeasible["merkle_receipt"]["all_candidate_proofs_verified"])

    def test_resilience_six_shocks_and_merkle_tamper_detection(self) -> None:
        out_path = SUITE_ROOT / "results" / "codesign_resilience_v13.json"
        res = run_campus_resilience_suite(base_dir=BASE_DIR, output_path=out_path)

        self.assertTrue(out_path.is_file())
        persisted = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertEqual(persisted["schema"], "northstar_campus_resilience.v13")
        self.assertEqual(persisted["suite_version"], "13.0.0")
        self.assertTrue(persisted["measured_on_silicon"])
        self.assertFalse(persisted["gpu_measured"])
        self.assertTrue(persisted["all_shocks_passed"])
        self.assertEqual(persisted["overall_status"], "PASS")
        self.assertEqual(persisted["shocks_total"], 6)
        self.assertEqual(persisted["shocks_passed"], 6)
        self.assertEqual(len(persisted["shocks"]), 6)

        by_id = {sh["shock_id"]: sh for sh in persisted["shocks"]}
        for sid in (
            "S1_harmonic_psu_shock",
            "S2_blackout_coldload_restore",
            "S3_busbar_1000a_magnetostatics",
            "S4_coldplate_fracture_fatigue",
            "S5_nonlinear_sos_stability",
            "S6_five_nines_dtmc_pctl",
        ):
            self.assertIn(sid, by_id)
            self.assertTrue(by_id[sid]["passed"], f"Shock {sid} failed")
            self.assertTrue(by_id[sid]["oracle_ok"], f"Shock {sid} oracle not ok")
            self.assertRegex(by_id[sid]["shock_digest"], r"^[0-9a-f]{64}$")

        # Verify physical & formal invariants per shock
        self.assertGreater(by_id["S1_harmonic_psu_shock"]["metrics"]["max_thd_before_pct"], 5.0)
        self.assertLess(by_id["S1_harmonic_psu_shock"]["metrics"]["max_thd_after_pct"], 5.0)
        self.assertEqual(by_id["S2_blackout_coldload_restore"]["metrics"]["total_trips"], 0)
        self.assertLess(by_id["S2_blackout_coldload_restore"]["metrics"]["worst_mismatch_pu"], 1e-11)
        self.assertLess(by_id["S3_busbar_1000a_magnetostatics"]["metrics"]["div_B_err"], 1e-12)
        self.assertGreater(by_id["S4_coldplate_fracture_fatigue"]["metrics"]["safety_factor"], 1.0)
        self.assertGreater(by_id["S5_nonlinear_sos_stability"]["metrics"]["min_cholesky_pivot"], 0.0)
        self.assertLess(by_id["S5_nonlinear_sos_stability"]["metrics"]["max_identity_err"], 1e-11)
        self.assertGreaterEqual(by_id["S6_five_nines_dtmc_pctl"]["metrics"]["n11_availability_pct"], 99.999)
        self.assertEqual(by_id["S6_five_nines_dtmc_pctl"]["metrics"]["spof_status"], "VIOLATED")

        # Verify 5th RFC-6962 Resilience Merkle Receipt & tamper detection
        receipt = persisted["merkle_receipt"]
        rroot = receipt["merkle_root"]
        self.assertRegex(rroot, r"^[0-9a-f]{64}$")
        self.assertTrue(receipt["all_shock_proofs_verified"])
        self.assertEqual(receipt["leaf_count"], 6)
        for sp in receipt["shock_proofs"]:
            self.assertTrue(verify_inclusion_proof(sp["leaf_hash"], sp["proof_path"], rroot))
            bad_leaf = ("0" if sp["leaf_hash"][0] != "0" else "1") + sp["leaf_hash"][1:]
            self.assertFalse(verify_inclusion_proof(bad_leaf, sp["proof_path"], rroot))

    def test_digital_twin_24h_and_merkle_tamper_detection(self) -> None:
        out_path = SUITE_ROOT / "results" / "codesign_twin_v13.json"
        tw = run_campus_digital_twin(base_dir=BASE_DIR, output_path=out_path)

        self.assertTrue(out_path.is_file())
        persisted = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertEqual(persisted["schema"], "northstar_campus_twin.v13")
        self.assertEqual(persisted["suite_version"], "13.0.0")
        self.assertTrue(persisted["measured_on_silicon"])
        self.assertFalse(persisted["gpu_measured"])
        self.assertTrue(persisted["all_hours_within_sla"])
        self.assertEqual(persisted["overall_status"], "PASS")
        self.assertEqual(persisted["hours_total"], 24)
        self.assertEqual(len(persisted["hourly_telemetry"]), 24)

        tsum = persisted["summary"]
        self.assertEqual(tsum["drift_hours"], 0)
        self.assertTrue(tsum["all_hours_within_sla"])
        self.assertLessEqual(tsum["peak_t_junction_c"], 185.0)
        self.assertGreater(tsum["total_te_recovered_kwh"], 1000.0)
        self.assertGreaterEqual(tsum["min_soc_mwh"], 40.0)
        self.assertLess(tsum["max_thd_pct"], 5.0)

        for eng_k, eng_v in persisted["engine_grounding"].items():
            self.assertTrue(eng_v["passed"], f"Digital-Twin engine grounding {eng_k} failed")

        for hr in persisted["hourly_telemetry"]:
            self.assertTrue(hr["formal_safe"])
            self.assertFalse(hr["sla_drift"])
            self.assertGreater(hr["te_zt"], 0.5)
            self.assertGreater(hr["te_waste_heat_recovery_kw"], 0.0)
            self.assertRegex(hr["hour_digest"], r"^[0-9a-f]{64}$")

        # Verify 6th RFC-6962 Digital-Twin Merkle Receipt (24 leaves, height 5) & tamper detection
        receipt = persisted["merkle_receipt"]
        troot = receipt["merkle_root"]
        self.assertRegex(troot, r"^[0-9a-f]{64}$")
        self.assertEqual(receipt["leaf_count"], 24)
        self.assertEqual(receipt["tree_height"], 5)
        self.assertTrue(receipt["all_hour_proofs_verified"])
        for hp in receipt["hour_proofs"]:
            self.assertTrue(verify_inclusion_proof(hp["leaf_hash"], hp["proof_path"], troot))
            bad_leaf = ("0" if hp["leaf_hash"][0] != "0" else "1") + hp["leaf_hash"][1:]
            self.assertFalse(verify_inclusion_proof(bad_leaf, hp["proof_path"], troot))

        # Stressed SLA profile MUST detect drift honestly while still sealing a valid Merkle tree
        stressed = run_campus_digital_twin(profile={"max_t_junction_c": 120.0}, base_dir=BASE_DIR)
        self.assertFalse(stressed["all_hours_within_sla"])
        self.assertGreater(stressed["summary"]["drift_hours"], 0)
        self.assertTrue(stressed["merkle_receipt"]["all_hour_proofs_verified"])

    def test_compliance_certificate_and_merkle_tamper_detection(self) -> None:
        out_path = SUITE_ROOT / "results" / "codesign_certificate_v13.json"
        cert = run_campus_compliance_certificate(base_dir=BASE_DIR, output_path=out_path)

        self.assertTrue(out_path.is_file())
        persisted = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertEqual(persisted["schema"], "northstar_campus_certificate.v13")
        self.assertEqual(persisted["suite_version"], "13.0.0")
        self.assertTrue(persisted["measured_on_silicon"])
        self.assertFalse(persisted["gpu_measured"])
        self.assertTrue(persisted["certificate_passed"])
        self.assertEqual(persisted["overall_status"], "PASS")
        self.assertEqual(persisted["checks_total"], 6)
        self.assertEqual(persisted["checks_passed"], 6)
        self.assertEqual(len(persisted["checks"]), 6)
        self.assertEqual(len(persisted["oracle_digests"]), 3)

        by_id = {c["check_id"]: c for c in persisted["checks"]}
        self.assertGreaterEqual(by_id["C1_grid_lmp_market_adequacy"]["metrics"]["merchandising_surplus_hr"], 0.0)
        self.assertLess(by_id["C1_grid_lmp_market_adequacy"]["metrics"]["max_kkt_err"], 1e-6)
        self.assertLess(by_id["C2_grid_short_circuit_duty"]["metrics"]["max_breaker_duty_pct"], 100.0)
        self.assertLess(by_id["C2_grid_short_circuit_duty"]["metrics"]["max_zbus_inv_err"], 1e-12)
        self.assertLessEqual(by_id["C3_cae_thermal_buoyancy"]["metrics"]["nu_rel_err_pct"], 3.0)
        self.assertLess(by_id["C4_cae_seismic_elastodynamics"]["metrics"]["energy_drift"], 1e-10)
        self.assertEqual(by_id["C5_verify_ltl_control_liveness"]["metrics"]["safe_status"], "SATISFIED")
        self.assertEqual(by_id["C5_verify_ltl_control_liveness"]["metrics"]["bug_status"], "VIOLATED")
        self.assertEqual(by_id["C6_verify_hybrid_safety_envelope"]["metrics"]["safe_status"], "SAFE")
        self.assertEqual(by_id["C6_verify_hybrid_safety_envelope"]["metrics"]["rk4_unsound"], 0)
        self.assertEqual(by_id["C6_verify_hybrid_safety_envelope"]["metrics"]["bug_status"], "UNSAFE")

        # Verify 7th RFC-6962 Compliance Certificate Merkle Receipt (9 leaves: 6 checks + 3 oracles)
        receipt = persisted["merkle_receipt"]
        croot = persisted["certificate_merkle_root_sha256"]
        self.assertEqual(croot, receipt["merkle_root"])
        self.assertRegex(croot, r"^[0-9a-f]{64}$")
        self.assertEqual(receipt["leaf_count"], 9)
        self.assertTrue(receipt["all_check_proofs_verified"])
        for cp in receipt["check_proofs"] + receipt["oracle_proofs"]:
            self.assertTrue(verify_inclusion_proof(cp["leaf_hash"], cp["proof_path"], croot))
            bad_leaf = ("0" if cp["leaf_hash"][0] != "0" else "1") + cp["leaf_hash"][1:]
            self.assertFalse(verify_inclusion_proof(bad_leaf, cp["proof_path"], croot))

    def test_frontier_hardware_roadmap_and_merkle_tamper_detection(self) -> None:
        out_path = SUITE_ROOT / "results" / "codesign_roadmap_v13.json"
        road = run_frontier_hardware_roadmap(base_dir=BASE_DIR, output_path=out_path)

        self.assertTrue(out_path.is_file())
        persisted = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertEqual(persisted["schema"], "northstar_frontier_roadmap.v13")
        self.assertEqual(persisted["suite_version"], "13.0.0")
        self.assertTrue(persisted["measured_on_silicon"])
        self.assertFalse(persisted["gpu_measured"])
        self.assertTrue(persisted["roadmap_passed"])
        self.assertEqual(persisted["overall_status"], "PASS")
        self.assertEqual(persisted["checks_total"], 6)
        self.assertEqual(persisted["checks_passed"], 6)
        self.assertEqual(len(persisted["checks"]), 6)
        self.assertEqual(len(persisted["oracle_digests"]), 3)

        by_id = {c["check_id"]: c for c in persisted["checks"]}
        self.assertGreaterEqual(by_id["R1_kernel_mla_memory_wall"]["metrics"]["kv_compression_x"], 4.0)
        self.assertLess(by_id["R1_kernel_mla_memory_wall"]["metrics"]["max_abs_err_vs_fp64"], 1e-4)
        self.assertEqual(by_id["R2_kernel_fp8_compute_wall"]["metrics"]["weight_compression_vs_fp16_x"], 2.0)
        self.assertLess(by_id["R2_kernel_fp8_compute_wall"]["metrics"]["rel_l2_vs_fp64"], 2e-2)
        self.assertGreater(by_id["R3_mat_ferroelectric_memory"]["metrics"]["Pr_C_m2"], 0.1)
        self.assertLess(by_id["R3_mat_ferroelectric_memory"]["metrics"]["Ec_rel_err_pct"], 1.0)
        self.assertLess(abs(by_id["R3_mat_ferroelectric_memory"]["metrics"]["max_residual"]), 1e-11)
        self.assertGreater(by_id["R4_mat_solid_state_battery_scl"]["metrics"]["lambda_D_nm"], 0.1)
        self.assertLess(abs(by_id["R4_mat_solid_state_battery_scl"]["metrics"]["poisson_res"]), 1e-11)
        self.assertLess(abs(by_id["R4_mat_solid_state_battery_scl"]["metrics"]["charge_bal_err"]), 1e-11)
        self.assertGreater(by_id["R5_quantum_hhl_coprocessor"]["metrics"]["fidelity"], 0.999)
        self.assertLess(by_id["R5_quantum_hhl_coprocessor"]["metrics"]["residual"], 1e-2)
        self.assertLess(by_id["R5_quantum_hhl_coprocessor"]["metrics"]["unitarity_err"], 1e-12)
        r6m = by_id["R6_quantum_color_code_qec"]["metrics"]
        self.assertTrue(r6m["strict_suppression"])
        self.assertLess(r6m["p_logical_d5"], r6m["p_logical_d3"])
        self.assertLess(r6m["p_logical_d3"], r6m["p_phys"])

        # Verify 8th RFC-6962 Frontier Roadmap Merkle Receipt (9 leaves: 6 checks + 3 oracles)
        receipt = persisted["merkle_receipt"]
        rroot = persisted["roadmap_merkle_root_sha256"]
        self.assertEqual(rroot, receipt["merkle_root"])
        self.assertRegex(rroot, r"^[0-9a-f]{64}$")
        self.assertEqual(receipt["leaf_count"], 9)
        self.assertTrue(receipt["all_check_proofs_verified"])
        for rp in receipt["check_proofs"] + receipt["oracle_proofs"]:
            self.assertTrue(verify_inclusion_proof(rp["leaf_hash"], rp["proof_path"], rroot))
            bad_leaf = ("0" if rp["leaf_hash"][0] != "0" else "1") + rp["leaf_hash"][1:]
            self.assertFalse(verify_inclusion_proof(bad_leaf, rp["proof_path"], rroot))

    def test_stress_envelope_and_merkle_tamper_detection(self) -> None:
        out_path = SUITE_ROOT / "results" / "codesign_envelope_v13.json"
        env = run_campus_stress_envelope(base_dir=BASE_DIR, output_path=out_path)

        self.assertTrue(out_path.is_file())
        persisted = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertEqual(persisted["schema"], "northstar_campus_envelope.v13")
        self.assertEqual(persisted["suite_version"], "13.0.0")
        self.assertTrue(persisted["measured_on_silicon"])
        self.assertFalse(persisted["gpu_measured"])
        self.assertTrue(persisted["envelope_passed"])
        self.assertEqual(persisted["overall_status"], "PASS")
        self.assertEqual(persisted["checks_total"], 6)
        self.assertEqual(persisted["checks_passed"], 6)
        self.assertEqual(len(persisted["checks"]), 6)
        self.assertEqual(len(persisted["oracle_digests"]), 3)

        by_id = {c["check_id"]: c for c in persisted["checks"]}
        e1m = by_id["E1_voltage_collapse_stability_margin"]["metrics"]
        self.assertGreaterEqual(e1m["margin_uplift_pct"], 15.0)
        self.assertLess(e1m["max_kirchhoff_mismatch_pu"], 1e-11)
        e2m = by_id["E2_multiarea_tie_line_agc"]["metrics"]
        self.assertTrue(e2m["nerc_bal001_ok"])
        self.assertGreater(e2m["agc_nadir_hz"], 59.5)
        self.assertLess(abs(e2m["agc_ss_freq_err_hz"]), 1e-3)
        self.assertLess(abs(e2m["agc_ss_ace_pu"]), 1e-3)
        self.assertLess(e2m["max_traj_err"], 1e-9)
        e3m = by_id["E3_structural_j2_plasticity_yield"]["metrics"]
        self.assertLess(e3m["plastic_radius_rel_err_pct"], 3.0)
        self.assertLessEqual(e3m["max_yield_violation"], 1e-11)
        self.assertLess(e3m["equilibrium_res"], 1e-10)
        e4m = by_id["E4_busbar_electrothermal_joule_limit"]["metrics"]
        self.assertLess(e4m["energy_err"], 1e-10)
        self.assertLess(e4m["current_res"], 1e-11)
        self.assertLess(e4m["heat_res"], 1e-11)
        e5m = by_id["E5_certified_milp_dispatch_optimality"]["metrics"]
        self.assertEqual(e5m["opt_status"], "OPTIMAL")
        self.assertEqual(e5m["inf_status"], "INFEASIBLE")
        self.assertGreater(e5m["opt_cg_cuts_verified"], 0)
        self.assertGreater(e5m["opt_dual_bound_leaves"], 0)
        self.assertGreater(e5m["inf_farkas_leaves"], 0)
        e6m = by_id["E6_certified_ctmc_mission_reliability"]["metrics"]
        self.assertEqual(e6m["safe_status"], "SATISFIED")
        self.assertEqual(e6m["spof_status"], "VIOLATED")
        self.assertLess(e6m["safe_fg_tail_bound"], 1e-12)
        self.assertLess(e6m["safe_steady_residual"], 1e-13)

        # Verify 9th RFC-6962 Stress Envelope Merkle Receipt (9 leaves: 6 checks + 3 oracles)
        receipt = persisted["merkle_receipt"]
        eroot = persisted["envelope_merkle_root_sha256"]
        self.assertEqual(eroot, receipt["merkle_root"])
        self.assertRegex(eroot, r"^[0-9a-f]{64}$")
        self.assertEqual(receipt["leaf_count"], 9)
        self.assertTrue(receipt["all_check_proofs_verified"])
        for ep in receipt["check_proofs"] + receipt["oracle_proofs"]:
            self.assertTrue(verify_inclusion_proof(ep["leaf_hash"], ep["proof_path"], eroot))
            bad_leaf = ("0" if ep["leaf_hash"][0] != "0" else "1") + ep["leaf_hash"][1:]
            self.assertFalse(verify_inclusion_proof(bad_leaf, ep["proof_path"], eroot))


if __name__ == "__main__":
    unittest.main()
