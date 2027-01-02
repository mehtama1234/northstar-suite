#!/usr/bin/env python3
"""
NorthStar-Suite v4.0.0 — Live 6-Engine Cross-Domain C ABI Integration Test.

Runs the unified End-to-End AI Data-Center & Quantum Co-Design Pipeline in a
single Python process against the compiled sibling .so libraries and asserts
that every loaded engine returns exit 0 and satisfies exact mathematical,
physics, quantum, and formal verification bounds:
  - Grid v6:    PF/CPF ||r|| < 1e-11, +25σ WLS 0 misses, VSC-HVDC hybrid AC/DC, 3-Phase IEEE-123 VUF <= 2%
  - CAE v6:     2D Thermal MG & Micro-Channel FSI ||r|| < 1e-11, NACA 0012/2412 Airfoil CL, 2D Acoustic Wave
  - Mat:        NaCl Ewald, Li+ CI-NEB, Cahn-Hilliard (+ auto-detected v6 LBM & Phonon when ABI >= 6)
  - Kernel:     FP16 < 1e-5, AWQ INT4 g128 < 1e-4, StreamingLLM < 1e-5 & sinks intact
  - Verify:     100.0% formal certification (Lyapunov UNSAT & k-Induction DRAT + auto-detected v6 EUF & LIA B&B)
  - Quantum v3: GHZ, 1024q Stabilizer, VQE H2, Surface-Code QEC, 50q MPS, QAOA Max-Cut, Shor N=15,21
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
        if not (BASE_DIR / "northstar-grid" / "lib" / "libnorthstar_grid.so").is_file():
            self.skipTest("Sibling native C++ .so repositories not checked out on isolated CI runner.")
        out_path = SUITE_ROOT / "results" / "cross_domain_runtime_v13.json"
        telemetry = run_co_design_pipeline(base_dir=BASE_DIR, output_path=out_path)

        # Output artifact written & valid JSON
        self.assertTrue(out_path.is_file())
        persisted = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertEqual(persisted["schema"], "northstar_cross_domain_runtime.v13")
        self.assertEqual(persisted["suite_version"], "13.0.0")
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

        # 1. Grid v8 assertions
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

        if grid["abi_version"] >= 6:
            hvdc = grid["checks"]["ieee30_hvdc_hybrid"]
            self.assertEqual(hvdc["rc"], 0)
            self.assertTrue(hvdc["converged"])
            self.assertTrue(hvdc["oracle_ok"])
            self.assertLess(hvdc["max_ac_mismatch_pu"], 1e-11)
            self.assertLess(hvdc["max_dc_mismatch_pu"], 1e-11)
            self.assertGreater(hvdc["ai_dc_delivered_mw"], 0.0)

            tp = grid["checks"]["ieee123_3phase_rebalance"]
            self.assertEqual(tp["rc"], 0)
            self.assertTrue(tp["oracle_ok"])
            self.assertLessEqual(tp["vuf_after_pct"], 2.0)
            self.assertLess(tp["vuf_after_pct"], tp["vuf_before_pct"])
            self.assertLess(tp["max_mismatch_pu"], 1e-10)

        if grid["abi_version"] >= 7:
            mod = grid["checks"]["kundur_modal_pss"]
            self.assertTrue(mod["passed"])
            self.assertGreater(mod["damping_after_pct"], mod["damping_before_pct"])
            self.assertLess(mod["max_eigen_residual"], 1e-10)

            dlr = grid["checks"]["ieee30_dlr_opf"]
            self.assertTrue(dlr["passed"])
            self.assertEqual(dlr["temp_violations"], 0)
            self.assertGreater(dlr["cost_savings_pct"], 0.0)

        if grid["abi_version"] >= 8:
            mg = grid["checks"]["microgrid_bess_100mw"]
            self.assertTrue(mg["passed"])
            self.assertGreater(mg["cost_savings_pct"], 0.0)
            self.assertGreater(mg["peak_reduction_pct"], 0.0)
            self.assertLess(mg["max_power_balance_err_mw"], 1e-9)

            gfm = grid["checks"]["gfm_vsm_stability"]
            self.assertTrue(gfm["passed"])
            self.assertTrue(gfm["gfl_violates_nadir"])
            self.assertTrue(gfm["gfm_meets_grid_code"])
            self.assertGreaterEqual(gfm["gfm_nadir_hz"], 59.50)

        if grid["abi_version"] >= 9:
            hthd = grid["checks"]["harmonic_thd_ieee30"]
            self.assertTrue(hthd["passed"])
            self.assertGreater(hthd["max_thd_before_pct"], 5.0)
            self.assertLess(hthd["max_thd_after_pct"], 5.0)
            self.assertEqual(hthd["buses_violating_after"], 0)
            bs = grid["checks"]["blackstart_restore_ieee30"]
            self.assertTrue(bs["passed"])
            self.assertEqual(bs["total_trips"], 0)
            self.assertGreaterEqual(bs["final_critical_pct"], 100.0 - 1e-6)
            self.assertLess(bs["worst_mismatch_pu"], 1e-11)

        if grid["abi_version"] >= 10:
            lmp = grid["checks"]["lmp_opf_ieee30"]
            self.assertTrue(lmp["passed"])
            self.assertTrue(lmp["oracle_ok"])
            self.assertGreaterEqual(lmp["merchandising_surplus_hr"], 0.0)
            self.assertLess(lmp["max_kkt_err"], 1e-6)
            self.assertLess(lmp["ac_max_mismatch_pu"], 1e-11)
            sc = grid["checks"]["short_circuit_ieee30"]
            self.assertTrue(sc["passed"])
            self.assertTrue(sc["oracle_ok"])
            self.assertEqual(sc["breaker_violations"], 0)
            self.assertLess(sc["max_breaker_duty_pct"], 100.0)
            self.assertLess(sc["max_zbus_inv_err"], 1e-12)
        if grid["abi_version"] >= 11:
            vc = grid["checks"]["voltage_collapse_cpf_ieee30"]
            self.assertTrue(vc["passed"])
            self.assertTrue(vc["oracle_ok"])
            self.assertGreaterEqual(vc["margin_uplift_pct"], 15.0)
            self.assertLess(vc["max_kirchhoff_mismatch_pu"], 1e-11)
            agc = grid["checks"]["multiarea_agc_bench"]
            self.assertTrue(agc["passed"])
            self.assertTrue(agc["oracle_ok"])
            self.assertTrue(agc["nerc_bal001_ok"])
            self.assertGreater(agc["agc_nadir_hz"], 59.5)
            self.assertLess(abs(agc["agc_ss_freq_err_hz"]), 1e-3)
            self.assertLess(abs(agc["agc_ss_ace_pu"]), 1e-3)
            self.assertLess(agc["max_traj_err"], 1e-9)

        # 2. CAE v11 assertions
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

        if cae["abi_version"] >= 6:
            af = cae["checks"]["airfoil_vortex_panel"]
            self.assertEqual(af["rc"], 0)
            self.assertTrue(af["oracle_pass"])
            self.assertLess(af["vn_res"], 1e-11)
            self.assertGreater(af["naca2412_cl"], af["naca0012_cl"])

            ac = cae["checks"]["acoustic_wave_2d"]
            self.assertEqual(ac["rc"], 0)
            self.assertTrue(ac["oracle_pass"])
            self.assertLess(ac["energy_err"], 1e-11)
            self.assertLess(ac["bc_err"], 1e-11)

        if cae["abi_version"] >= 7:
            self.assertTrue(cae["checks"]["lbm_poiseuille_2d"]["passed"])
            self.assertTrue(cae["checks"]["buckling_column"]["passed"])
            self.assertTrue(cae["checks"]["buckling_plate"]["passed"])

        if cae["abi_version"] >= 8:
            cht = cae["checks"]["cht_3d_coldplate"]
            self.assertTrue(cht["passed"])
            self.assertLess(cht["rel_res"], 1e-10)
            self.assertLess(cht["energy_err"], 1e-10)
            va = cae["checks"]["vibro_acoustic_sweep"]
            self.assertTrue(va["passed"])
            self.assertLess(va["max_rel_res"], 1e-10)

        if cae["abi_version"] >= 9:
            mag = cae["checks"]["magnetostatics_3d"]
            self.assertTrue(mag["passed"])
            self.assertLess(mag["div_B_err"], 1e-12)
            self.assertLess(mag["energy_err"], 1e-10)
            fr = cae["checks"]["fracture_j_integral"]
            self.assertTrue(fr["passed"])
            self.assertGreater(fr["safety_factor"], 1.0)
            self.assertLess(fr["J_path_spread"], 0.01)
            self.assertGreater(fr["paris_cycles"], 0.0)

        if cae["abi_version"] >= 10:
            nc = cae["checks"]["natural_convection_2d"]
            self.assertTrue(nc["passed"])
            self.assertTrue(nc["oracle_pass"])
            self.assertLessEqual(nc["nu_rel_err_pct"], 3.0)
            self.assertLess(nc["energy_res"], 1e-9)
            el = cae["checks"]["elastodynamics_3d"]
            self.assertTrue(el["passed"])
            self.assertTrue(el["oracle_pass"])
            self.assertLess(el["energy_drift"], 1e-10)
            self.assertLess(el["c_P_rel_err_pct"], 3.0)
            self.assertLess(el["c_S_rel_err_pct"], 3.0)
        if cae["abi_version"] >= 11:
            j2 = cae["checks"]["j2_plasticity_2d"]
            self.assertTrue(j2["passed"])
            self.assertTrue(j2["oracle_pass"])
            self.assertLess(j2["plastic_radius_rel_err_pct"], 3.0)
            self.assertLessEqual(j2["max_yield_violation"], 1e-11)
            self.assertLess(j2["equilibrium_res"], 1e-10)
            jt = cae["checks"]["joule_electrothermal_2d"]
            self.assertTrue(jt["passed"])
            self.assertTrue(jt["oracle_pass"])
            self.assertLess(jt["energy_err"], 1e-10)
            self.assertLess(jt["current_res"], 1e-11)
            self.assertLess(jt["heat_res"], 1e-11)

        # 3. Mat v10 assertions
        mat = by_id["northstar-mat"]
        mat_so = BASE_DIR / "northstar-mat" / "lib" / "libnorthstar_mat.so"
        if mat_so.is_file():
            self.assertTrue(mat["loaded"])
            self.assertEqual(mat["exit_code"], 0)
            self.assertEqual(mat["status"], "PASS")
            for k in ("nacl_ewald_madelung", "li_cineb_barrier", "cahn_hilliard_step"):
                self.assertIn(k, mat["checks"])
                self.assertTrue(mat["checks"][k]["passed"], f"Mat check {k} failed")
            if mat["abi_version"] >= 7:
                self.assertTrue(mat["checks"]["tight_binding_v17"]["passed"])
                self.assertTrue(mat["checks"]["negf_transport_v18"]["passed"])
            if mat["abi_version"] >= 8:
                dfn = mat["checks"]["dfn_battery_v19"]
                self.assertTrue(dfn["passed"])
                self.assertGreater(dfn["specific_energy_Wh_kg"], 150.0)
                self.assertLess(dfn["mass_rel_err"], 1e-10)
                kubo = mat["checks"]["kubo_optical_v20"]
                self.assertTrue(kubo["passed"])
                self.assertLess(abs(kubo["plateau_sigma_over_sigma0"] - 1.0), 0.05)
                self.assertLess(kubo["kk_err"], 1e-4)
            if mat["abi_version"] >= 9:
                te = mat["checks"]["thermoelectric_bte_v21"]
                self.assertTrue(te["passed"])
                self.assertGreater(te["ZT"], 0.5)
                rrn = mat["checks"]["percolation_rrn_v22"]
                self.assertTrue(rrn["passed"])
                self.assertGreater(rrn["sigma_eff_mS_cm"], 0.0)
                self.assertLess(rrn["kirchhoff_err"], 1e-10)
            if mat["abi_version"] >= 10:
                lgd = mat["checks"]["lgd_ferroelectric_v23"]
                self.assertTrue(lgd["passed"])
                self.assertGreater(lgd["Pr_C_m2"], 0.1)
                self.assertGreater(lgd["Ec_MV_m"], 1.0)
                self.assertLess(abs(lgd["max_residual"]), 1e-11)
                scl = mat["checks"]["nernst_planck_scl_v24"]
                self.assertTrue(scl["passed"])
                self.assertGreater(scl["lambda_D_nm"], 0.1)
                self.assertLess(abs(scl["poisson_res"]), 1e-11)
                self.assertLess(abs(scl["charge_bal_err"]), 1e-11)
        else:
            self.assertFalse(mat["loaded"])
            self.assertEqual(mat["status"], "pending")

        # 4. Kernel v25 assertions
        kern = by_id["northstar-kernel"]
        self.assertTrue(kern["loaded"])
        self.assertTrue(kern["checks"]["fp16_matmul"]["passed"])
        self.assertLess(kern["checks"]["fp16_matmul"]["max_abs_err_vs_fp64"], 1e-5)
        self.assertTrue(kern["checks"]["awq_int4_g128_matmul"]["passed"])
        self.assertLess(kern["checks"]["awq_int4_g128_matmul"]["max_abs_err_vs_fp64"], 1e-4)
        self.assertTrue(kern["checks"]["streaming_sink_attn_step"]["passed"])
        self.assertTrue(kern["checks"]["streaming_sink_attn_step"]["sinks_preserved"])
        self.assertLess(kern["checks"]["streaming_sink_attn_step"]["max_abs_err_vs_fp64"], 1e-5)
        if "moe_grouped_swiglu_fp32" in kern["checks"]:
            self.assertTrue(kern["checks"]["moe_grouped_swiglu_fp32"]["passed"])
        if "spec_tree_attn_and_verify" in kern["checks"]:
            self.assertTrue(kern["checks"]["spec_tree_attn_and_verify"]["passed"])
        self.assertIn("flash_decode_splitk_fp32", kern["checks"])
        self.assertTrue(kern["checks"]["flash_decode_splitk_fp32"]["passed"])
        self.assertLess(kern["checks"]["flash_decode_splitk_fp32"]["max_abs_err_vs_fp64"], 1e-5)
        self.assertIn("fused_rope_kv8_append", kern["checks"])
        self.assertTrue(kern["checks"]["fused_rope_kv8_append"]["passed"])
        self.assertEqual(kern["checks"]["fused_rope_kv8_append"]["kv_compression_x"], 4.0)
        self.assertIn("mamba2_ssd_chunk_fp32", kern["checks"])
        self.assertTrue(kern["checks"]["mamba2_ssd_chunk_fp32"]["passed"])
        self.assertLess(kern["checks"]["mamba2_ssd_chunk_fp32"]["max_abs_err_vs_fp64"], 1e-5)
        self.assertIn("sparse24_int8_gemm", kern["checks"])
        self.assertTrue(kern["checks"]["sparse24_int8_gemm"]["passed"])
        self.assertLess(kern["checks"]["sparse24_int8_gemm"]["max_abs_err_vs_fp64"], 1e-5)
        self.assertEqual(kern["checks"]["sparse24_int8_gemm"]["compression_vs_fp32_x"], 6.4)
        self.assertIn("gla_chunk_attn_fp32", kern["checks"])
        self.assertTrue(kern["checks"]["gla_chunk_attn_fp32"]["passed"])
        self.assertLess(kern["checks"]["gla_chunk_attn_fp32"]["max_abs_err_vs_fp64"], 1e-4)
        self.assertIn("paged_kv4_decode_gqa", kern["checks"])
        self.assertTrue(kern["checks"]["paged_kv4_decode_gqa"]["passed"])
        self.assertLess(kern["checks"]["paged_kv4_decode_gqa"]["max_abs_err_vs_fp64"], 1e-5)
        self.assertEqual(kern["checks"]["paged_kv4_decode_gqa"]["kv_compression_vs_fp32_x"], 6.4)
        self.assertIn("mla_compressed_kv", kern["checks"])
        self.assertTrue(kern["checks"]["mla_compressed_kv"]["passed"])
        self.assertGreaterEqual(kern["checks"]["mla_compressed_kv"]["kv_compression_x"], 4.0)
        self.assertLess(kern["checks"]["mla_compressed_kv"]["max_abs_err_vs_fp64"], 1e-4)
        self.assertIn("fp8_e4m3_gemm_swiglu", kern["checks"])
        self.assertTrue(kern["checks"]["fp8_e4m3_gemm_swiglu"]["passed"])
        self.assertEqual(kern["checks"]["fp8_e4m3_gemm_swiglu"]["weight_compression_vs_fp16_x"], 2.0)
        self.assertLess(kern["checks"]["fp8_e4m3_gemm_swiglu"]["rel_l2_vs_fp64"], 2e-2)

        # 5. Verify v8 assertions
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

        if ver["abi_version"] >= 7:
            self.assertTrue(ver["checks"]["auflia_nelson_oppen"]["passed"])
            self.assertTrue(ver["checks"]["fp_kernel_affine_range"]["passed"])

        if ver["abi_version"] >= 8:
            nn = ver["checks"]["nn_crown_relu"]
            self.assertTrue(nn["passed"])
            self.assertTrue(nn["certified"])
            self.assertGreater(nn["tightening_ratio_x"], 1.0)
            ta = ver["checks"]["timed_automaton_dbm"]
            self.assertTrue(ta["passed"])
            self.assertTrue(ta["certified"])
            self.assertGreaterEqual(ta["invariant_zones"], 1)

        if ver["abi_version"] >= 9:
            sos = ver["checks"]["sos_lyapunov_microgrid"]
            self.assertTrue(sos["passed"])
            self.assertTrue(sos["certified"])
            self.assertGreater(sos["min_cholesky_pivot"], 0.0)
            self.assertLess(sos["max_identity_err"], 1e-11)
            dtmc = ver["checks"]["dtmc_pctl_five_nines"]
            self.assertTrue(dtmc["passed"])
            self.assertTrue(dtmc["certified"])
            self.assertGreaterEqual(dtmc["availability_pct"], 99.999)
            self.assertLess(dtmc["max_linear_residual"], 1e-11)

        if ver["abi_version"] >= 10:
            ltl = ver["checks"]["ltl_buchi_power_failover"]
            self.assertTrue(ltl["passed"])
            self.assertEqual(ltl["safe_status"], "SATISFIED")
            self.assertEqual(ltl["bug_status"], "VIOLATED")
            self.assertTrue(ltl["safe_certified"])
            self.assertTrue(ltl["bug_certified"])
            self.assertGreater(ltl["bug_lasso_cycle_len"], 0)
            hy = ver["checks"]["hybrid_flowpipe_thermostat"]
            self.assertTrue(hy["passed"])
            self.assertEqual(hy["safe_status"], "SAFE")
            self.assertEqual(hy["bug_status"], "UNSAFE")
            self.assertTrue(hy["safe_certified"])
            self.assertTrue(hy["bug_certified"])
            self.assertEqual(hy["rk4_unsound"], 0)
        if ver["abi_version"] >= 11:
            milp = ver["checks"]["milp_cert_bench"]
            self.assertTrue(milp["passed"])
            self.assertEqual(milp["opt_status"], "OPTIMAL")
            self.assertEqual(milp["inf_status"], "INFEASIBLE")
            self.assertTrue(milp["opt_certified"])
            self.assertTrue(milp["inf_certified"])
            self.assertGreater(milp["opt_cg_cuts_verified"], 0)
            self.assertGreater(milp["opt_dual_bound_leaves"], 0)
            self.assertGreater(milp["inf_farkas_leaves"], 0)
            ctmc = ver["checks"]["ctmc_csl_bench"]
            self.assertTrue(ctmc["passed"])
            self.assertEqual(ctmc["safe_status"], "SATISFIED")
            self.assertEqual(ctmc["spof_status"], "VIOLATED")
            self.assertTrue(ctmc["safe_certified"])
            self.assertTrue(ctmc["spof_certified"])
            self.assertLess(ctmc["safe_fg_tail_bound"], 1e-12)
            self.assertLess(ctmc["safe_steady_residual"], 1e-13)

        # 6. Quantum v8 assertions
        quantum = by_id["northstar-quantum"]
        quantum_so = BASE_DIR / "northstar-quantum" / "lib" / "libnorthstar_quantum.so"
        if quantum_so.is_file():
            self.assertTrue(quantum["loaded"])
            self.assertEqual(quantum["exit_code"], 0)
            self.assertEqual(quantum["status"], "PASS")
            for k in ("ghz_statevec", "stabilizer_1024", "vqe_h2", "surface_code_qec"):
                self.assertIn(k, quantum["checks"])
                self.assertTrue(quantum["checks"][k]["passed"], f"Quantum check {k} failed")
            if quantum["abi_version"] >= 2:
                self.assertTrue(quantum["checks"]["mps_ghz_50q"]["passed"])
                self.assertAlmostEqual(quantum["checks"]["mps_ghz_50q"]["zz_0_last"], 1.0, places=10)
                self.assertTrue(quantum["checks"]["qaoa_maxcut"]["passed"])
                self.assertGreaterEqual(quantum["checks"]["qaoa_maxcut"]["approx_ratio"], 0.85)
            if quantum["abi_version"] >= 3:
                shor = quantum["checks"]["shor_factor"]
                self.assertTrue(shor["passed"])
                self.assertEqual(len(shor["cases"]), 2)
                for case in shor["cases"]:
                    self.assertTrue(case["passed"])
                    self.assertEqual(case["factor_p"] * case["factor_q"], case["N"])
            if quantum["abi_version"] >= 4:
                self.assertTrue(quantum["checks"]["qml_param_shift"]["passed"])
                self.assertTrue(quantum["checks"]["clifford_t_synth"]["passed"])
                self.assertTrue(quantum["checks"]["lindblad_rk4"]["passed"])
            if quantum["abi_version"] >= 5:
                qldpc = quantum["checks"]["qldpc_bposd"]
                self.assertTrue(qldpc["passed"])
                self.assertGreaterEqual(qldpc["syndrome_satisfaction_rate"], 0.999999)
                self.assertLess(qldpc["logical_err_rate"], qldpc["p_phys"])
                msd = quantum["checks"]["magic_state_distill"]
                self.assertTrue(msd["passed"])
                self.assertLess(msd["p_out_r2"], msd["p_out_r1"])
                self.assertLess(msd["p_out_r1"], msd["p_in"])
            if quantum["abi_version"] >= 6:
                qite = quantum["checks"]["qite_lanczos"]
                self.assertTrue(qite["passed"])
                self.assertLess(qite["energy_err"], 1e-9)
                self.assertLess(qite["residual"], 1e-5)
                ls = quantum["checks"]["lattice_surgery_cnot"]
                self.assertTrue(ls["passed"])
                self.assertEqual(ls["n_qubits"], 21)
                self.assertEqual(ls["basis_passed"], 4)
                self.assertEqual(ls["bell_z1z2"], 1)
                self.assertEqual(ls["bell_x1x2"], 1)
                self.assertGreaterEqual(ls["stab_invariance_rate"], 0.999999)
            if quantum["abi_version"] >= 7:
                qsp = quantum["checks"]["qsp_qsvt"]
                self.assertTrue(qsp["passed"])
                self.assertLess(qsp["max_approx_err"], 1e-6)
                self.assertLess(qsp["max_unitarity_err"], 1e-12)
                gibbs = quantum["checks"]["gibbs_thermal"]
                self.assertTrue(gibbs["passed"])
                self.assertLess(gibbs["frobenius_err"], 1e-11)
                self.assertLess(gibbs["tfd_err"], 1e-11)
            if quantum["abi_version"] >= 8:
                hhl = quantum["checks"]["hhl_solve"]
                self.assertTrue(hhl["passed"])
                self.assertTrue(hhl["oracle_passed"])
                self.assertGreater(hhl["fidelity"], 0.999)
                self.assertLess(hhl["residual"], 1e-2)
                self.assertLess(hhl["unitarity_err"], 1e-12)
                cc = quantum["checks"]["color_code_bench"]
                self.assertTrue(cc["passed"])
                self.assertTrue(cc["oracle_passed"])
                self.assertTrue(cc["suppression_ok"])
                self.assertLess(cc["d5"]["logical_err_rate"], cc["d3"]["logical_err_rate"])
                self.assertLess(cc["d3"]["logical_err_rate"], cc["p_phys"])
        else:
            self.assertFalse(quantum["loaded"])
            self.assertEqual(quantum["status"], "pending")


if __name__ == "__main__":
    unittest.main()
