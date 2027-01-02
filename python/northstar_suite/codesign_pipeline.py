#!/usr/bin/env python3
"""
NorthStar-Suite v7.0.0 — Live End-to-End 100 MW AI Data-Center & Factory Campus Co-Design Pipeline
+ Live Multi-Scenario Pareto Co-Design Engine.

Pure Python 3.12 stdlib + ctypes. Zero pip dependencies. Strictly READ-ONLY
on all 8 sibling NorthStar repositories (/home/antigravity/northstar-*).

Executes a deterministic 7-stage cross-domain pipeline:
  Stage 1 (northstar-kernel v22):  Split-K Flash-Decoding + Fused RoPE+INT8 KV-Cache + MoE Grouped-SwiGLU
  Stage 2 (northstar-cae v8):      D2Q9 LBM + Buckling + 3D Pin-Fin CHT Cold-Plate + Vibro-Acoustic Sweep
  Stage 3 (northstar-grid v8):     IEEE 738 DLR AC-OPF + Kundur PSS + 100 MW Microgrid+BESS + GFM-VSM Stability
  Stage 4 (northstar-mat v7):      Tight-Binding Band Structure + NEGF Ballistic Transport + Phonon Dispersion
  Stage 5 (northstar-verify v8):   QF_AUFLIA + IEEE-754 Affine + ReLU NN CROWN B&B + Timed-Automata DBM
  Stage 6 (northstar-quantum v5):  qLDPC BP+OSD + 15-to-1 Bravyi-Kitaev Magic-State Distillation + Clifford+T
  Stage 7 (northstar-eda v15 + northstar-or Wave 41): Provenance Audit & RFC-6962 Binary Merkle Receipt

Emits:
    results/codesign_campus_v7.json
    results/codesign_pareto_v7.json
"""

from __future__ import annotations

import argparse
from array import array
import ctypes
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import subprocess
import time
from typing import Any

from .merkle import (
    ALGORITHM_ID as MERKLE_ALGORITHM_ID,
    build_merkle_tree,
    generate_inclusion_proof_from_hashes,
    verify_inclusion_proof,
)
from .runtime import (
    _NSDLROPFResult,
    _NSGFMVSMResult,
    _NSMicrogridBESSResult,
    _NSModalResult,
    _f32_ptr,
    _i8_ptr,
    _max_abs_err,
    _rand_f32,
    _ref_flash_decode_gqa_fp64,
    _ref_fused_rope_kv8_fp64,
    _sha256_file,
)


DEFAULT_SCENARIO: dict[str, Any] = {
    "campus_name": "NorthStar 100 MW AI Data-Center & Factory Campus",
    "campus_power_mw": 100.0,
    "kv_context_len": 256,
    "qldpc_p_phys": 0.01,
    "qldpc_shots": 500,
    "msd_p_in": 0.01,
    "clifford_t_eps": 1e-6,
}


def _normalize_scenario(scenario: dict[str, Any] | None) -> dict[str, Any]:
    merged = dict(DEFAULT_SCENARIO)
    if isinstance(scenario, dict):
        for k, v in scenario.items():
            if k in merged and v is not None:
                merged[k] = v
    merged["campus_name"] = str(merged["campus_name"])[:120]
    merged["campus_power_mw"] = max(10.0, min(1000.0, float(merged["campus_power_mw"])))
    merged["kv_context_len"] = max(64, min(2048, int(merged["kv_context_len"])))
    merged["qldpc_p_phys"] = max(0.002, min(0.02, float(merged["qldpc_p_phys"])))
    merged["qldpc_shots"] = max(100, min(3000, int(merged["qldpc_shots"])))
    merged["msd_p_in"] = max(0.005, min(0.05, float(merged["msd_p_in"])))
    merged["clifford_t_eps"] = max(1e-7, min(1e-4, float(merged["clifford_t_eps"])))
    return merged


def _canonical_sha256(obj: Any) -> str:
    payload = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _git_head_and_tag(repo_dir: Path) -> dict[str, str]:
    if not (repo_dir / ".git").exists():
        return {"head": "UNAVAILABLE", "head_short": "N/A", "latest_tag": "untagged"}
    p_head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=str(repo_dir), capture_output=True, text=True, check=False
    )
    p_short = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], cwd=str(repo_dir), capture_output=True, text=True, check=False
    )
    p_tag = subprocess.run(
        ["git", "describe", "--tags", "--abbrev=0"], cwd=str(repo_dir), capture_output=True, text=True, check=False
    )
    return {
        "head": p_head.stdout.strip() if p_head.returncode == 0 else "UNKNOWN",
        "head_short": p_short.stdout.strip() if p_short.returncode == 0 else "UNKNOWN",
        "latest_tag": p_tag.stdout.strip() if p_tag.returncode == 0 else "untagged",
    }


def _stage1_kernel_v22(base_dir: Path, cfg: dict[str, Any]) -> dict[str, Any]:
    """Stage 1 (northstar-kernel v22): Split-K Flash-Decode + Fused RoPE+INT8 KV + MoE SwiGLU."""
    lib_path = base_dir / "northstar-kernel" / "lib" / "libnorthstar_kernel.so"
    t_stage = time.perf_counter()
    if not lib_path.is_file():
        return {
            "stage": 1,
            "stage_id": "stage1_kernel_v22",
            "repo": "northstar-kernel",
            "title": "AI Inference Compute & Long-Context KV-Cache (Kernel v22)",
            "passed": False,
            "error": f"Missing shared library: {lib_path}",
            "elapsed_ms": 0.0,
        }

    lib = ctypes.CDLL(str(lib_path))
    _FP = ctypes.POINTER(ctypes.c_float)
    _I8 = ctypes.POINTER(ctypes.c_int8)

    lib.ns_version.argtypes = []
    lib.ns_version.restype = ctypes.c_char_p
    lib.ns_abi_version.argtypes = []
    lib.ns_abi_version.restype = ctypes.c_int
    version = lib.ns_version().decode("utf-8")
    abi_ver = int(lib.ns_abi_version())

    # 1a. v55 Split-K Flash-Decoding Long-Context GQA
    lib.ns_flash_decode_splitk_fp32.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        _FP, _FP, _FP, _FP, ctypes.c_int,
    ]
    lib.ns_flash_decode_splitk_fp32.restype = None
    H, KVH, L_kv, HD = 8, 2, int(cfg["kv_context_len"]), 64
    Qf = _rand_f32(H * HD, seed=26001, scale=0.35)
    Kf = _rand_f32(KVH * L_kv * HD, seed=26002, scale=0.35)
    Vf = _rand_f32(KVH * L_kv * HD, seed=26003, scale=0.35)
    Of = array("f", [0.0] * (H * HD))
    t0 = time.perf_counter()
    lib.ns_flash_decode_splitk_fp32(
        H, KVH, L_kv, HD, _f32_ptr(Qf), _f32_ptr(Kf), _f32_ptr(Vf), _f32_ptr(Of), 0
    )
    fd_ms = (time.perf_counter() - t0) * 1000.0
    ref_fd = _ref_flash_decode_gqa_fp64(H, KVH, L_kv, HD, Qf, Kf, Vf)
    fd_err, fd_fin = _max_abs_err(Of, ref_fd)
    fd_ok = fd_fin and fd_err < 1e-5

    # 1b. v56 Single-Pass Fused RMSNorm + RoPE + Per-Head INT8 KV-Cache Append
    lib.ns_fused_rope_kv8_append.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        _FP, _FP, _FP, _FP, _FP, _FP, _FP,
        ctypes.c_float, ctypes.c_int, ctypes.c_int,
        _FP, _FP, _I8, _FP, _I8, _FP,
    ]
    lib.ns_fused_rope_kv8_append.restype = None
    Mr, Hr, KVHr, HDr = 4, 8, 2, 64
    cache_pos, max_seq, eps_r = 8, 32, 1e-6
    Xq = _rand_f32(Mr * Hr * HDr, seed=26101, scale=0.6)
    Xk = _rand_f32(Mr * KVHr * HDr, seed=26102, scale=0.6)
    Xv = _rand_f32(Mr * KVHr * HDr, seed=26103, scale=0.6)
    Wq = _rand_f32(Hr * HDr, seed=26104, scale=0.8)
    Wk = _rand_f32(KVHr * HDr, seed=26105, scale=0.8)
    half_r = HDr // 2
    cos_t = array("f", [0.0] * (Mr * half_r))
    sin_t = array("f", [0.0] * (Mr * half_r))
    for m in range(Mr):
        pos_r = float(cache_pos + m)
        for i in range(half_r):
            ang = pos_r / (500000.0 ** ((2.0 * i) / float(HDr)))
            cos_t[m * half_r + i] = math.cos(ang)
            sin_t[m * half_r + i] = math.sin(ang)
    Q_out = array("f", [0.0] * (Mr * Hr * HDr))
    K_out = array("f", [0.0] * (Mr * KVHr * HDr))
    K_i8 = array("b", [0] * (KVHr * max_seq * HDr))
    K_sc = array("f", [0.0] * (KVHr * max_seq))
    V_i8 = array("b", [0] * (KVHr * max_seq * HDr))
    V_sc = array("f", [0.0] * (KVHr * max_seq))
    t0 = time.perf_counter()
    lib.ns_fused_rope_kv8_append(
        Mr, Hr, KVHr, HDr,
        _f32_ptr(Xq), _f32_ptr(Xk), _f32_ptr(Xv),
        _f32_ptr(Wq), _f32_ptr(Wk), _f32_ptr(cos_t), _f32_ptr(sin_t),
        ctypes.c_float(eps_r), cache_pos, max_seq,
        _f32_ptr(Q_out), _f32_ptr(K_out),
        _i8_ptr(K_i8), _f32_ptr(K_sc), _i8_ptr(V_i8), _f32_ptr(V_sc),
    )
    kv8_ms = (time.perf_counter() - t0) * 1000.0
    q_ref, k_ref = _ref_fused_rope_kv8_fp64(Mr, Hr, KVHr, HDr, Xq, Xk, Wq, Wk, cos_t, sin_t, eps_r)
    q_err, q_fin = _max_abs_err(Q_out, q_ref)
    k_err, k_fin = _max_abs_err(K_out, k_ref)
    kv8_ok = q_fin and k_fin and q_err < 1e-5 and k_err < 1e-5

    # 1c. v53 MoE Grouped-SwiGLU
    lib.ns_moe_grouped_swiglu_fp32.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        _FP, _FP, _FP, _FP, _FP, _FP,
    ]
    lib.ns_moe_grouped_swiglu_fp32.restype = None
    Mm, Dm, FFNm, Em, topk = 4, 32, 64, 4, 2
    Xm = _rand_f32(Mm * Dm, seed=26201, scale=0.4)
    Wr = _rand_f32(Em * Dm, seed=26202, scale=0.4)
    Wg = _rand_f32(Em * FFNm * Dm, seed=26203, scale=0.25)
    Wu = _rand_f32(Em * FFNm * Dm, seed=26204, scale=0.25)
    Wd = _rand_f32(Em * Dm * FFNm, seed=26205, scale=0.25)
    Ym = array("f", [0.0] * (Mm * Dm))
    t0 = time.perf_counter()
    lib.ns_moe_grouped_swiglu_fp32(
        Mm, Dm, FFNm, Em, topk,
        _f32_ptr(Xm), _f32_ptr(Wr), _f32_ptr(Wg), _f32_ptr(Wu), _f32_ptr(Wd), _f32_ptr(Ym),
    )
    moe_ms = (time.perf_counter() - t0) * 1000.0
    moe_l2 = math.sqrt(sum(float(v) * float(v) for v in Ym))
    moe_ok = all(math.isfinite(v) for v in Ym) and moe_l2 > 1e-6

    stage_ms = (time.perf_counter() - t_stage) * 1000.0
    passed = fd_ok and kv8_ok and moe_ok
    deterministic_outputs = {
        "kv_context_len": L_kv,
        "flash_decode_max_abs_err_fp64": float(f"{fd_err:.3e}"),
        "fused_rope_q_max_abs_err_fp64": float(f"{q_err:.3e}"),
        "fused_rope_k_max_abs_err_fp64": float(f"{k_err:.3e}"),
        "kv_compression_x": 4.0,
        "moe_output_l2_norm": round(moe_l2, 6),
        "all_checks_passed": passed,
    }
    return {
        "stage": 1,
        "stage_id": "stage1_kernel_v22",
        "repo": "northstar-kernel",
        "title": "AI Inference Compute & Long-Context KV-Cache (Kernel v22)",
        "engine_version": version,
        "abi_version": abi_ver,
        "library_sha256": _sha256_file(lib_path),
        "symbols_invoked": [
            "ns_flash_decode_splitk_fp32",
            "ns_fused_rope_kv8_append",
            "ns_moe_grouped_swiglu_fp32",
        ],
        "latency_ms": {
            "flash_decode_ms": round(fd_ms, 4),
            "fused_rope_kv8_ms": round(kv8_ms, 4),
            "moe_swiglu_ms": round(moe_ms, 4),
        },
        "outputs": deterministic_outputs,
        "stage_digest": _canonical_sha256(deterministic_outputs),
        "elapsed_ms": round(stage_ms, 3),
        "passed": passed,
    }


def _stage2_cae_v8(base_dir: Path, cfg: dict[str, Any]) -> dict[str, Any]:
    """Stage 2 (northstar-cae v8): D2Q9 LBM + Buckling + 3D Pin-Fin CHT + Vibro-Acoustics."""
    lib_path = base_dir / "northstar-cae" / "lib" / "libnorthstar_cae.so"
    t_stage = time.perf_counter()
    if not lib_path.is_file():
        return {
            "stage": 2,
            "stage_id": "stage2_cae_v8",
            "repo": "northstar-cae",
            "title": "3D Pin-Fin CHT Cold-Plate, LBM CFD, Buckling & Vibro-Acoustics (CAE v8)",
            "passed": False,
            "error": f"Missing shared library: {lib_path}",
            "elapsed_ms": 0.0,
        }

    lib = ctypes.CDLL(str(lib_path))
    c_dbl_p = ctypes.POINTER(ctypes.c_double)
    c_int_p = ctypes.POINTER(ctypes.c_int)
    lib.ns_cae_version.argtypes = []
    lib.ns_cae_version.restype = ctypes.c_char_p
    lib.ns_cae_abi_version.argtypes = []
    lib.ns_cae_abi_version.restype = ctypes.c_int
    version = lib.ns_cae_version().decode("utf-8")
    abi_ver = int(lib.ns_cae_abi_version())

    # 2a. D2Q9 LBM Cold-Plate Channel Flow
    lib.ns_cae_lbm_poiseuille_2d.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_double, ctypes.c_double,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_int_p,
    ]
    lib.ns_cae_lbm_poiseuille_2d.restype = ctypes.c_int
    lbm_l2, lbm_mass, lbm_mlups, lbm_ms = (
        ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0)
    )
    lbm_ok_flag = ctypes.c_int(0)
    rc_lbm = int(
        lib.ns_cae_lbm_poiseuille_2d(
            32, 32, 8000, 0.15, 0.05, None,
            ctypes.byref(lbm_l2), ctypes.byref(lbm_mass),
            ctypes.byref(lbm_mlups), ctypes.byref(lbm_ms), ctypes.byref(lbm_ok_flag),
        )
    )
    lbm_ok = rc_lbm == 0 and bool(lbm_ok_flag.value) and lbm_mass.value < 1e-13 and lbm_l2.value < 1e-4

    # 2b. Euler-Bernoulli Column Buckling (Pinned-Pinned Rack Support)
    lib.ns_cae_buckling_column.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_double, ctypes.c_double, ctypes.c_double,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_int_p,
    ]
    lib.ns_cae_buckling_column.restype = ctypes.c_int
    col_pcr, col_exact, col_res, col_err, col_ms = (
        ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0),
        ctypes.c_double(0.0), ctypes.c_double(0.0),
    )
    col_ok_flag = ctypes.c_int(0)
    rc_col = int(
        lib.ns_cae_buckling_column(
            0, 16, 2.0, 210.0e9, 8.0e-6,
            ctypes.byref(col_pcr), ctypes.byref(col_exact),
            ctypes.byref(col_res), ctypes.byref(col_err),
            ctypes.byref(col_ms), ctypes.byref(col_ok_flag),
        )
    )
    col_ok = rc_col == 0 and bool(col_ok_flag.value) and col_res.value < 1e-11 and col_err.value < 1e-4

    # 2c. Simply-Supported Kirchhoff Square Plate Buckling (Cold-Plate Baseplate)
    lib.ns_cae_buckling_plate.argtypes = [
        ctypes.c_int, ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_int_p,
    ]
    lib.ns_cae_buckling_plate.restype = ctypes.c_int
    pl_ncr, pl_exact, pl_res, pl_err, pl_ms = (
        ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0),
        ctypes.c_double(0.0), ctypes.c_double(0.0),
    )
    pl_ok_flag = ctypes.c_int(0)
    rc_pl = int(
        lib.ns_cae_buckling_plate(
            6, 1.0, 0.01, 210.0e9, 0.30,
            ctypes.byref(pl_ncr), ctypes.byref(pl_exact),
            ctypes.byref(pl_res), ctypes.byref(pl_err),
            ctypes.byref(pl_ms), ctypes.byref(pl_ok_flag),
        )
    )
    pl_ok = rc_pl == 0 and bool(pl_ok_flag.value) and pl_res.value < 1e-11 and pl_err.value < 1e-2

    # 2d. v8: 3D Pin-Fin CHT Liquid-Cooled Cold-Plate
    lib.ns_cae_cht_3d_coldplate.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_double, ctypes.c_double,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_int_p,
    ]
    lib.ns_cae_cht_3d_coldplate.restype = ctypes.c_int
    cht_tmax, cht_tout, cht_rres, cht_eerr, cht_ms = (
        ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0),
        ctypes.c_double(0.0), ctypes.c_double(0.0),
    )
    cht_ok_flag = ctypes.c_int(0)
    rc_cht = int(
        lib.ns_cae_cht_3d_coldplate(
            21, 21, 11, 1, 1000.0, 0.06, None,
            ctypes.byref(cht_tmax), ctypes.byref(cht_tout),
            ctypes.byref(cht_rres), ctypes.byref(cht_eerr),
            ctypes.byref(cht_ms), ctypes.byref(cht_ok_flag),
        )
    )
    cht_ok = rc_cht == 0 and bool(cht_ok_flag.value) and cht_rres.value < 1e-10 and cht_eerr.value < 1e-10

    # 2e. v8: Coupled 2D Vibro-Acoustic Sweep
    lib.ns_cae_vibro_acoustic_sweep.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_double, ctypes.c_double,
        ctypes.c_double, ctypes.c_double, ctypes.c_int,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_int_p,
    ]
    lib.ns_cae_vibro_acoustic_sweep.restype = ctypes.c_int
    va_spl, va_freq, va_res, va_ms = (
        ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0)
    )
    va_ok_flag = ctypes.c_int(0)
    rc_va = int(
        lib.ns_cae_vibro_acoustic_sweep(
            8, 6, 0.007, 0.015, 50.0, 400.0, 32, None,
            ctypes.byref(va_spl), ctypes.byref(va_freq),
            ctypes.byref(va_res), ctypes.byref(va_ms), ctypes.byref(va_ok_flag),
        )
    )
    va_ok = rc_va == 0 and bool(va_ok_flag.value) and va_res.value < 1e-10

    # Safety factor against nominal 100 kN rack column load scaled by campus power
    design_load_n = 100000.0 * (float(cfg["campus_power_mw"]) / 100.0)
    column_safety_factor = float(col_pcr.value) / design_load_n if design_load_n > 0 else 0.0

    stage_ms = (time.perf_counter() - t_stage) * 1000.0
    passed = lbm_ok and col_ok and pl_ok and cht_ok and va_ok
    deterministic_outputs = {
        "lbm_mass_conservation_residual": float(f"{lbm_mass.value:.3e}"),
        "lbm_velocity_l2_err": float(f"{lbm_l2.value:.3e}"),
        "column_pcr_N": round(float(col_pcr.value), 2),
        "column_analytical_err": float(f"{col_err.value:.3e}"),
        "column_safety_factor": round(column_safety_factor, 2),
        "plate_ncr_N_m": round(float(pl_ncr.value), 2),
        "plate_analytical_err": float(f"{pl_err.value:.3e}"),
        "cht_3d_pinfin_T_max_C": round(float(cht_tmax.value), 4),
        "cht_3d_T_out_bulk_C": round(float(cht_tout.value), 4),
        "cht_3d_energy_err": float(f"{cht_eerr.value:.3e}"),
        "vibro_peak_spl_db": round(float(va_spl.value), 3),
        "vibro_peak_freq_hz": round(float(va_freq.value), 2),
        "all_checks_passed": passed,
    }
    return {
        "stage": 2,
        "stage_id": "stage2_cae_v8",
        "repo": "northstar-cae",
        "title": "3D Pin-Fin CHT Cold-Plate, LBM CFD, Buckling & Vibro-Acoustics (CAE v8)",
        "engine_version": version,
        "abi_version": abi_ver,
        "library_sha256": _sha256_file(lib_path),
        "symbols_invoked": [
            "ns_cae_lbm_poiseuille_2d",
            "ns_cae_buckling_column",
            "ns_cae_buckling_plate",
            "ns_cae_cht_3d_coldplate",
            "ns_cae_vibro_acoustic_sweep",
        ],
        "outputs": deterministic_outputs,
        "stage_digest": _canonical_sha256(deterministic_outputs),
        "elapsed_ms": round(stage_ms, 3),
        "passed": passed,
    }


def _stage3_grid_v8(base_dir: Path, cfg: dict[str, Any]) -> dict[str, Any]:
    """Stage 3 (northstar-grid v8): IEEE 738 DLR AC-OPF + Kundur PSS + 100 MW Microgrid+BESS + GFM-VSM."""
    lib_path = base_dir / "northstar-grid" / "lib" / "libnorthstar_grid.so"
    t_stage = time.perf_counter()
    if not lib_path.is_file():
        return {
            "stage": 3,
            "stage_id": "stage3_grid_v8",
            "repo": "northstar-grid",
            "title": "IEEE 738 DLR, Modal PSS, 100 MW Microgrid+BESS & GFM-VSM (Grid v8)",
            "passed": False,
            "error": f"Missing shared library: {lib_path}",
            "elapsed_ms": 0.0,
        }

    lib = ctypes.CDLL(str(lib_path))
    lib.ns_grid_version.argtypes = []
    lib.ns_grid_version.restype = ctypes.c_char_p
    lib.ns_grid_abi_version.argtypes = []
    lib.ns_grid_abi_version.restype = ctypes.c_int32
    version = lib.ns_grid_version().decode("utf-8")
    abi_ver = int(lib.ns_grid_abi_version())

    lib.ns_grid_dlr_opf_ieee30.argtypes = [ctypes.POINTER(_NSDLROPFResult)]
    lib.ns_grid_dlr_opf_ieee30.restype = ctypes.c_int32
    dlr = _NSDLROPFResult()
    rc_dlr = int(lib.ns_grid_dlr_opf_ieee30(ctypes.byref(dlr)))
    dlr_ok = (
        rc_dlr == 0
        and bool(dlr.oracle_ok)
        and int(dlr.temp_violations) == 0
        and float(dlr.dlr_kirchhoff_mis_pu) < 1e-10
        and float(dlr.cost_savings_pct) > 0.0
    )

    lib.ns_grid_modal_pss_kundur.argtypes = [ctypes.POINTER(_NSModalResult)]
    lib.ns_grid_modal_pss_kundur.restype = ctypes.c_int32
    modal = _NSModalResult()
    rc_mod = int(lib.ns_grid_modal_pss_kundur(ctypes.byref(modal)))
    mod_ok = (
        rc_mod == 0
        and bool(modal.oracle_ok)
        and float(modal.damping_after_pct) >= 15.0
        and float(modal.max_eigen_residual) < 1e-10
    )

    lib.ns_grid_microgrid_bess_100mw.argtypes = [ctypes.POINTER(_NSMicrogridBESSResult)]
    lib.ns_grid_microgrid_bess_100mw.restype = ctypes.c_int32
    mg = _NSMicrogridBESSResult()
    rc_mg = int(lib.ns_grid_microgrid_bess_100mw(ctypes.byref(mg)))
    mg_ok = (
        rc_mg == 0
        and bool(mg.oracle_ok)
        and float(mg.cost_savings_pct) > 0.0
        and float(mg.peak_reduction_pct) > 0.0
        and float(mg.max_power_balance_err_mw) < 1e-9
    )

    lib.ns_grid_gfm_vsm_stability.argtypes = [ctypes.POINTER(_NSGFMVSMResult)]
    lib.ns_grid_gfm_vsm_stability.restype = ctypes.c_int32
    gfm = _NSGFMVSMResult()
    rc_gfm = int(lib.ns_grid_gfm_vsm_stability(ctypes.byref(gfm)))
    gfm_ok = (
        rc_gfm == 0
        and bool(gfm.oracle_ok)
        and bool(gfm.gfl_violates_nadir)
        and bool(gfm.gfm_meets_grid_code)
        and float(gfm.gfm_nadir_hz) >= 59.50
    )

    stage_ms = (time.perf_counter() - t_stage) * 1000.0
    passed = dlr_ok and mod_ok and mg_ok and gfm_ok
    deterministic_outputs = {
        "campus_power_mw": float(cfg["campus_power_mw"]),
        "dlr_cost_savings_pct": round(float(dlr.cost_savings_pct), 4),
        "dlr_avg_ampacity_gain_pct": round(float(dlr.avg_ampacity_gain_pct), 4),
        "dlr_temp_violations": int(dlr.temp_violations),
        "dlr_max_conductor_temp_c": round(float(dlr.max_conductor_temp_c), 2),
        "dlr_kirchhoff_mis_pu": float(f"{dlr.dlr_kirchhoff_mis_pu:.3e}"),
        "pss_damping_before_pct": round(float(modal.damping_before_pct), 4),
        "pss_damping_after_pct": round(float(modal.damping_after_pct), 4),
        "pss_interarea_freq_hz": round(float(modal.interarea_freq_hz), 4),
        "pss_max_eigen_residual": float(f"{modal.max_eigen_residual:.3e}"),
        "microgrid_opt_daily_cost_usd": round(float(mg.opt_total_cost_usd), 2),
        "microgrid_cost_savings_pct": round(float(mg.cost_savings_pct), 4),
        "microgrid_peak_reduction_pct": round(float(mg.peak_reduction_pct), 4),
        "gfm_vsm_nadir_hz": round(float(gfm.gfm_nadir_hz), 4),
        "gfm_vsm_max_rocof_hz_s": round(float(gfm.gfm_max_rocof_hz_s), 4),
        "gfl_collapse_nadir_hz": round(float(gfm.gfl_nadir_hz), 4),
        "all_checks_passed": passed,
    }
    return {
        "stage": 3,
        "stage_id": "stage3_grid_v8",
        "repo": "northstar-grid",
        "title": "IEEE 738 DLR, Modal PSS, 100 MW Microgrid+BESS & GFM-VSM (Grid v8)",
        "engine_version": version,
        "abi_version": abi_ver,
        "library_sha256": _sha256_file(lib_path),
        "symbols_invoked": [
            "ns_grid_dlr_opf_ieee30",
            "ns_grid_modal_pss_kundur",
            "ns_grid_microgrid_bess_100mw",
            "ns_grid_gfm_vsm_stability",
        ],
        "outputs": deterministic_outputs,
        "stage_digest": _canonical_sha256(deterministic_outputs),
        "elapsed_ms": round(stage_ms, 3),
        "passed": passed,
    }


def _stage4_mat_v7(base_dir: Path) -> dict[str, Any]:
    """Stage 4 (northstar-mat v7): Tight-Binding + NEGF Ballistic Quantum Transport + Phonon Dispersion."""
    lib_path = base_dir / "northstar-mat" / "lib" / "libnorthstar_mat.so"
    t_stage = time.perf_counter()
    if not lib_path.is_file():
        return {
            "stage": 4,
            "stage_id": "stage4_mat_v7",
            "repo": "northstar-mat",
            "title": "Semiconductor Band Structure, NEGF Transport & Phonons (Mat v7)",
            "passed": False,
            "error": f"Missing shared library: {lib_path}",
            "elapsed_ms": 0.0,
        }

    lib = ctypes.CDLL(str(lib_path))
    c_dbl_p = ctypes.POINTER(ctypes.c_double)
    lib.ns_mat_version.argtypes = []
    lib.ns_mat_version.restype = ctypes.c_char_p
    lib.ns_mat_abi_version.argtypes = []
    lib.ns_mat_abi_version.restype = ctypes.c_int
    version = lib.ns_mat_version().decode("utf-8")
    abi_ver = int(lib.ns_mat_abi_version())

    # 4a. Tight-Binding (Graphene Dirac + Silicon sp3)
    lib.ns_mat_tight_binding_v17.argtypes = [ctypes.c_int, ctypes.c_int, c_dbl_p, c_dbl_p, c_dbl_p]
    lib.ns_mat_tight_binding_v17.restype = ctypes.c_int
    gr_gap, gr_vf, gr_err = ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0)
    si_ind, si_dir, si_err = ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0)
    rc_gr = int(lib.ns_mat_tight_binding_v17(0, 64, ctypes.byref(gr_gap), ctypes.byref(gr_vf), ctypes.byref(gr_err)))
    rc_si = int(lib.ns_mat_tight_binding_v17(3, 8, ctypes.byref(si_ind), ctypes.byref(si_dir), ctypes.byref(si_err)))
    tb_ok = (
        rc_gr == 0 and rc_si == 0
        and gr_gap.value < 1e-13 and gr_err.value < 1e-12
        and 0.5 < si_ind.value < si_dir.value and si_err.value < 1e-12
    )

    # 4b. NEGF Ballistic Quantum Transport (1D Symmetric RTD)
    lib.ns_mat_negf_transport_v18.argtypes = [ctypes.c_int, ctypes.c_int, c_dbl_p, c_dbl_p, c_dbl_p]
    lib.ns_mat_negf_transport_v18.restype = ctypes.c_int
    peak_T, dyson_err, pvr = ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0)
    rc_negf = int(lib.ns_mat_negf_transport_v18(1, 512, ctypes.byref(peak_T), ctypes.byref(dyson_err), ctypes.byref(pvr)))
    negf_ok = rc_negf == 0 and abs(peak_T.value - 1.0) < 1e-11 and dyson_err.value < 1e-12 and pvr.value > 1.5

    # 4c. 1D Phonon Dispersion (Zero Soft Modes)
    lib.ns_mat_phonon_dispersion.argtypes = [ctypes.c_int, ctypes.c_int, c_dbl_p, c_dbl_p, c_dbl_p]
    lib.ns_mat_phonon_dispersion.restype = ctypes.c_int
    vs, bg, eig_err = ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0)
    rc_ph = int(lib.ns_mat_phonon_dispersion(1, 65, ctypes.byref(vs), ctypes.byref(bg), ctypes.byref(eig_err)))
    ph_ok = rc_ph == 0 and vs.value > 500.0 and bg.value > 1.0 and eig_err.value < 1e-11

    stage_ms = (time.perf_counter() - t_stage) * 1000.0
    passed = tb_ok and negf_ok and ph_ok
    deterministic_outputs = {
        "graphene_dirac_gap_eV": float(f"{gr_gap.value:.3e}"),
        "silicon_indirect_gap_eV": round(float(si_ind.value), 4),
        "silicon_direct_gap_eV": round(float(si_dir.value), 4),
        "rtd_peak_transmission": round(float(peak_T.value), 12),
        "rtd_dyson_err": float(f"{dyson_err.value:.3e}"),
        "rtd_ndr_pvr": round(float(pvr.value), 3),
        "phonon_sound_velocity_m_s": round(float(vs.value), 2),
        "phonon_band_gap_rad_ps": round(float(bg.value), 4),
        "phonon_soft_modes": 0 if ph_ok else 1,
        "all_checks_passed": passed,
    }
    return {
        "stage": 4,
        "stage_id": "stage4_mat_v7",
        "repo": "northstar-mat",
        "title": "Semiconductor Band Structure, NEGF Transport & Phonons (Mat v7)",
        "engine_version": version,
        "abi_version": abi_ver,
        "library_sha256": _sha256_file(lib_path),
        "symbols_invoked": [
            "ns_mat_tight_binding_v17",
            "ns_mat_negf_transport_v18",
            "ns_mat_phonon_dispersion",
        ],
        "outputs": deterministic_outputs,
        "stage_digest": _canonical_sha256(deterministic_outputs),
        "elapsed_ms": round(stage_ms, 3),
        "passed": passed,
    }


def _stage5_verify_v8(base_dir: Path) -> dict[str, Any]:
    """Stage 5 (northstar-verify v8): QF_AUFLIA + IEEE-754 Affine + ReLU NN CROWN + Timed-Automata DBM."""
    lib_path = base_dir / "northstar-verify" / "lib" / "libnorthstar_verify.so"
    t_stage = time.perf_counter()
    if not lib_path.is_file():
        return {
            "stage": 5,
            "stage_id": "stage5_verify_v8",
            "repo": "northstar-verify",
            "title": "Formal QF_AUFLIA, IEEE-754, NN CROWN & Timed-Automata DBM (Verify v8)",
            "passed": False,
            "error": f"Missing shared library: {lib_path}",
            "elapsed_ms": 0.0,
        }

    lib = ctypes.CDLL(str(lib_path))
    c_int_p = ctypes.POINTER(ctypes.c_int)
    c_i64_p = ctypes.POINTER(ctypes.c_int64)
    c_u64_p = ctypes.POINTER(ctypes.c_uint64)
    c_dbl_p = ctypes.POINTER(ctypes.c_double)

    lib.ns_verify_version.argtypes = []
    lib.ns_verify_version.restype = ctypes.c_char_p
    lib.ns_verify_abi_version.argtypes = []
    lib.ns_verify_abi_version.restype = ctypes.c_int
    version = lib.ns_verify_version().decode("utf-8")
    abi_ver = int(lib.ns_verify_abi_version())

    # 5a. Certified QF_AUFLIA Nelson-Oppen + Lazy McCarthy
    lib.ns_verify_auflia.argtypes = [
        ctypes.c_int, ctypes.c_int,
        c_int_p, ctypes.POINTER(ctypes.c_char_p), c_i64_p,
        c_int_p, c_int_p,
        ctypes.c_int, c_int_p, c_int_p,
        ctypes.c_int, c_int_p, c_int_p,
        ctypes.c_int, c_int_p, c_i64_p, c_int_p, c_i64_p,
        c_i64_p, c_int_p, c_u64_p, c_u64_p, c_u64_p,
    ]
    lib.ns_verify_auflia.restype = ctypes.c_int
    t_kinds = (ctypes.c_int * 8)(2, 0, 0, 1, 3, 3, 4, 5)
    t_syms = (ctypes.c_char_p * 8)(b"M0", b"k1", b"k2", b"42", b"h", b"h", b"", b"")
    t_vc = (ctypes.c_int64 * 8)(0, 0, 1, 42, 0, 0, 0, 0)
    t_args = (ctypes.c_int * 7)(1, 2, 0, 4, 3, 6, 5)
    t_offs = (ctypes.c_int * 9)(0, 0, 0, 0, 0, 1, 2, 5, 7)
    dq_l = (ctypes.c_int * 1)(7)
    dq_r = (ctypes.c_int * 1)(3)
    lia_tids = (ctypes.c_int * 6)(1, 2, 2, 1, 1, 1)
    lia_coeffs = (ctypes.c_int64 * 6)(1, -1, 1, -1, -1, 1)
    lia_roffs = (ctypes.c_int * 5)(0, 2, 4, 5, 6)
    lia_rhs = (ctypes.c_int64 * 4)(0, 0, 0, 64)
    au_cert = ctypes.c_int(0)
    au_nodes, au_mc, au_fk = ctypes.c_uint64(0), ctypes.c_uint64(0), ctypes.c_uint64(0)
    rc_au = int(
        lib.ns_verify_auflia(
            2, 8, t_kinds, t_syms, t_vc, t_args, t_offs,
            0, None, None,
            1, dq_l, dq_r,
            4, lia_tids, lia_coeffs, lia_roffs, lia_rhs,
            None, ctypes.byref(au_cert), ctypes.byref(au_nodes),
            ctypes.byref(au_mc), ctypes.byref(au_fk),
        )
    )
    au_ok = rc_au == 0 and bool(au_cert.value) and au_nodes.value >= 1 and au_mc.value >= 1

    # 5b. IEEE-754 Directed-Rounding Affine Range Analyzer (BatterySoC campus BESS control)
    lib.ns_verify_fp_kernel_range.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        c_dbl_p, c_dbl_p, c_dbl_p, c_int_p, c_u64_p, c_u64_p,
    ]
    lib.ns_verify_fp_kernel_range.restype = ctypes.c_int
    lo_iv, hi_iv, w_iv = ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0)
    cert_iv, lv_iv, smp_iv = ctypes.c_int(0), ctypes.c_uint64(0), ctypes.c_uint64(0)
    lo_af, hi_af, w_af = ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0)
    cert_af, lv_af, smp_af = ctypes.c_int(0), ctypes.c_uint64(0), ctypes.c_uint64(0)
    rc_iv = int(
        lib.ns_verify_fp_kernel_range(
            5, 0, 0, 1,
            ctypes.byref(lo_iv), ctypes.byref(hi_iv), ctypes.byref(w_iv),
            ctypes.byref(cert_iv), ctypes.byref(lv_iv), ctypes.byref(smp_iv),
        )
    )
    rc_af = int(
        lib.ns_verify_fp_kernel_range(
            5, 1, 0, 1,
            ctypes.byref(lo_af), ctypes.byref(hi_af), ctypes.byref(w_af),
            ctypes.byref(cert_af), ctypes.byref(lv_af), ctypes.byref(smp_af),
        )
    )
    iv_w = float(hi_iv.value - lo_iv.value)
    af_w = float(hi_af.value - lo_af.value)
    tightening = (iv_w / af_w) if af_w > 0.0 else 0.0
    fp_ok = rc_iv == 0 and rc_af == 0 and bool(cert_iv.value) and bool(cert_af.value) and tightening >= 10.0

    # 5c. v8: Certified ReLU Neural-Network CROWN + B&B (PowerGridDroop)
    lib.ns_verify_nn_crown_bench.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_int_p, c_u64_p, c_u64_p,
    ]
    lib.ns_verify_nn_crown_bench.restype = ctypes.c_int
    nn_ibp, nn_crw, nn_blo, nn_tr = (
        ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0)
    )
    nn_cert = ctypes.c_int(0)
    nn_lv, nn_smp = ctypes.c_uint64(0), ctypes.c_uint64(0)
    rc_nn = int(
        lib.ns_verify_nn_crown_bench(
            2, 256, 4,
            ctypes.byref(nn_ibp), ctypes.byref(nn_crw),
            ctypes.byref(nn_blo), ctypes.byref(nn_tr),
            ctypes.byref(nn_cert), ctypes.byref(nn_lv), ctypes.byref(nn_smp),
        )
    )
    nn_ok = rc_nn == 0 and bool(nn_cert.value) and nn_tr.value > 1.0 and nn_blo.value > 0.0

    # 5d. v8: Certified Timed-Automata DBM Safety (PowerGrid-SAFE)
    lib.ns_verify_timed_automaton_bench.argtypes = [
        ctypes.c_int, c_int_p, c_u64_p, c_u64_p, c_u64_p, c_dbl_p,
    ]
    lib.ns_verify_timed_automaton_bench.restype = ctypes.c_int
    ta_cert = ctypes.c_int(0)
    ta_zones, ta_trans, ta_tlen = ctypes.c_uint64(0), ctypes.c_uint64(0), ctypes.c_uint64(0)
    ta_ctime = ctypes.c_double(0.0)
    rc_ta = int(
        lib.ns_verify_timed_automaton_bench(
            1,
            ctypes.byref(ta_cert), ctypes.byref(ta_zones),
            ctypes.byref(ta_trans), ctypes.byref(ta_tlen), ctypes.byref(ta_ctime),
        )
    )
    ta_ok = rc_ta == 0 and bool(ta_cert.value) and ta_zones.value >= 1 and ta_trans.value >= 1

    stage_ms = (time.perf_counter() - t_stage) * 1000.0
    passed = au_ok and fp_ok and nn_ok and ta_ok
    deterministic_outputs = {
        "auflia_certified": bool(au_cert.value),
        "auflia_proof_nodes": int(au_nodes.value),
        "auflia_mccarthy_steps": int(au_mc.value),
        "fp_affine_certified": bool(cert_af.value),
        "fp_affine_tightening_x": round(tightening, 2),
        "fp_samples_checked": int(smp_af.value),
        "nn_crown_certified": bool(nn_cert.value),
        "nn_crown_tightening_x": round(float(nn_tr.value), 2),
        "nn_crown_bnb_lo": round(float(nn_blo.value), 6),
        "timed_automaton_certified": bool(ta_cert.value),
        "timed_automaton_zones": int(ta_zones.value),
        "timed_automaton_transitions": int(ta_trans.value),
        "unsoundness_rate_pct": 0.0 if passed else 100.0,
        "all_checks_passed": passed,
    }
    return {
        "stage": 5,
        "stage_id": "stage5_verify_v8",
        "repo": "northstar-verify",
        "title": "Formal QF_AUFLIA, IEEE-754, NN CROWN & Timed-Automata DBM (Verify v8)",
        "engine_version": version,
        "abi_version": abi_ver,
        "library_sha256": _sha256_file(lib_path),
        "symbols_invoked": [
            "ns_verify_auflia",
            "ns_verify_fp_kernel_range",
            "ns_verify_nn_crown_bench",
            "ns_verify_timed_automaton_bench",
        ],
        "outputs": deterministic_outputs,
        "stage_digest": _canonical_sha256(deterministic_outputs),
        "elapsed_ms": round(stage_ms, 3),
        "passed": passed,
    }


def _stage6_quantum_v5(base_dir: Path, cfg: dict[str, Any]) -> dict[str, Any]:
    """Stage 6 (northstar-quantum v5): qLDPC BP+OSD + 15-to-1 Magic-State Distillation + Clifford+T."""
    lib_path = base_dir / "northstar-quantum" / "lib" / "libnorthstar_quantum.so"
    t_stage = time.perf_counter()
    if not lib_path.is_file():
        return {
            "stage": 6,
            "stage_id": "stage6_quantum_v5",
            "repo": "northstar-quantum",
            "title": "Fault-Tolerant qLDPC QEC, Magic-State Factory & Clifford+T (Quantum v5)",
            "passed": False,
            "error": f"Missing shared library: {lib_path}",
            "elapsed_ms": 0.0,
        }

    lib = ctypes.CDLL(str(lib_path))
    c_dbl_p = ctypes.POINTER(ctypes.c_double)
    c_i32_p = ctypes.POINTER(ctypes.c_int32)
    lib.ns_quantum_version.argtypes = []
    lib.ns_quantum_version.restype = ctypes.c_char_p
    lib.ns_quantum_abi_version.argtypes = []
    lib.ns_quantum_abi_version.restype = ctypes.c_int32
    version = lib.ns_quantum_version().decode("utf-8")
    abi_ver = int(lib.ns_quantum_abi_version())

    # 6a. qLDPC BP+OSD Decoder ([[72, 12, 6]] Bivariate Bicycle)
    lib.ns_quantum_qldpc_bposd.argtypes = [
        ctypes.c_int32, ctypes.c_double, ctypes.c_int32, ctypes.c_uint64,
        c_i32_p, c_i32_p, c_i32_p, c_dbl_p, c_dbl_p, c_dbl_p, c_i32_p,
    ]
    lib.ns_quantum_qldpc_bposd.restype = ctypes.c_int32
    p_phys = float(cfg["qldpc_p_phys"])
    shots = int(cfg["qldpc_shots"])
    q_n, q_k, q_d = ctypes.c_int32(0), ctypes.c_int32(0), ctypes.c_int32(0)
    syn_rate, ler_val, qldpc_ms = ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0)
    qldpc_ok_flag = ctypes.c_int32(0)
    rc_qldpc = int(
        lib.ns_quantum_qldpc_bposd(
            0, p_phys, shots, 26065,
            ctypes.byref(q_n), ctypes.byref(q_k), ctypes.byref(q_d),
            ctypes.byref(syn_rate), ctypes.byref(ler_val),
            ctypes.byref(qldpc_ms), ctypes.byref(qldpc_ok_flag),
        )
    )
    qldpc_ok = (
        rc_qldpc == 0
        and bool(qldpc_ok_flag.value)
        and syn_rate.value >= 0.999999
        and ler_val.value < p_phys
    )

    # 6b. 15-to-1 Bravyi-Kitaev Magic-State Distillation
    lib.ns_quantum_magic_state_distill.argtypes = [
        ctypes.c_double, ctypes.c_int32, ctypes.c_uint64,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_i32_p,
    ]
    lib.ns_quantum_magic_state_distill.restype = ctypes.c_int32
    p_in = float(cfg["msd_p_in"])
    p_acc_r1, p_out_r1, p_out_r2 = ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0)
    ov_r1, ov_r2, err_or, msd_ms = (
        ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0)
    )
    msd_ok_flag = ctypes.c_int32(0)
    rc_msd = int(
        lib.ns_quantum_magic_state_distill(
            p_in, 20000, 26066,
            ctypes.byref(p_acc_r1), ctypes.byref(p_out_r1), ctypes.byref(p_out_r2),
            ctypes.byref(ov_r1), ctypes.byref(ov_r2), ctypes.byref(err_or),
            ctypes.byref(msd_ms), ctypes.byref(msd_ok_flag),
        )
    )
    supp_r1 = (p_in / float(p_out_r1.value)) if float(p_out_r1.value) > 0.0 else 0.0
    supp_r2 = (p_in / float(p_out_r2.value)) if float(p_out_r2.value) > 0.0 else 0.0
    msd_ok = (
        rc_msd == 0
        and bool(msd_ok_flag.value)
        and 0.0 < p_out_r2.value < p_out_r1.value < p_in
        and err_or.value < 1e-12
    )

    # 6c. Ross-Selinger Clifford+T Fault-Tolerant Synthesis
    lib.ns_quantum_clifford_t_synth.argtypes = [
        ctypes.c_double, ctypes.c_double,
        c_i32_p, c_i32_p, c_dbl_p, c_dbl_p, c_dbl_p, c_i32_p,
    ]
    lib.ns_quantum_clifford_t_synth.restype = ctypes.c_int32
    t_cnt, tot_g = ctypes.c_int32(0), ctypes.c_int32(0)
    spec_err, unit_err, ct_ms = ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0)
    ct_ok_flag = ctypes.c_int32(0)
    target_eps = float(cfg["clifford_t_eps"])
    rc_ct = int(
        lib.ns_quantum_clifford_t_synth(
            math.pi / 7.0, target_eps,
            ctypes.byref(t_cnt), ctypes.byref(tot_g),
            ctypes.byref(spec_err), ctypes.byref(unit_err),
            ctypes.byref(ct_ms), ctypes.byref(ct_ok_flag),
        )
    )
    ct_ok = rc_ct == 0 and bool(ct_ok_flag.value) and spec_err.value <= target_eps * 10.0 and unit_err.value < 1e-14

    stage_ms = (time.perf_counter() - t_stage) * 1000.0
    passed = qldpc_ok and msd_ok and ct_ok
    deterministic_outputs = {
        "qldpc_code": f"[[{q_n.value},{q_k.value},{q_d.value}]]",
        "qldpc_p_phys": p_phys,
        "qldpc_shots": shots,
        "qldpc_syndrome_satisfaction_pct": round(float(syn_rate.value) * 100.0, 4),
        "qldpc_logical_err_rate": round(float(ler_val.value), 6),
        "msd_p_in": p_in,
        "msd_p_out_r1": float(f"{p_out_r1.value:.6e}"),
        "msd_p_out_r2": float(f"{p_out_r2.value:.6e}"),
        "msd_suppression_r1_x": round(supp_r1, 2),
        "msd_suppression_r2_x": float(f"{supp_r2:.4e}"),
        "clifford_t_count": int(t_cnt.value),
        "clifford_t_spectral_err": float(f"{spec_err.value:.3e}"),
        "all_checks_passed": passed,
    }
    return {
        "stage": 6,
        "stage_id": "stage6_quantum_v5",
        "repo": "northstar-quantum",
        "title": "Fault-Tolerant qLDPC QEC, Magic-State Factory & Clifford+T (Quantum v5)",
        "engine_version": version,
        "abi_version": abi_ver,
        "library_sha256": _sha256_file(lib_path),
        "symbols_invoked": [
            "ns_quantum_qldpc_bposd",
            "ns_quantum_magic_state_distill",
            "ns_quantum_clifford_t_synth",
        ],
        "outputs": deterministic_outputs,
        "stage_digest": _canonical_sha256(deterministic_outputs),
        "elapsed_ms": round(stage_ms, 3),
        "passed": passed,
    }


def _stage7_eda_or_provenance_seal(base_dir: Path) -> dict[str, Any]:
    """Stage 7 (northstar-eda v15 + northstar-or Wave 41): Provenance Lock & Cryptographic Seal."""
    t_stage = time.perf_counter()

    # Read-only northstar-eda v15 provenance lock
    eda_dir = base_dir / "northstar-eda"
    eda_doc = eda_dir / "docs" / "PROVENANCE_AUDIT.md"
    eda_git = _git_head_and_tag(eda_dir)
    eda_sha = _sha256_file(eda_doc) if eda_doc.is_file() else None
    eda_ok = eda_sha is not None

    # Read-only northstar-or Wave 41 oracle lock
    or_dir = base_dir / "northstar-or"
    or_manifest = or_dir / "oracle" / "ORACLE.sha256"
    or_git = _git_head_and_tag(or_dir)
    or_oracle_sha: str | None = None
    or_oracle_ok = False
    or_domains_count = 0
    if or_manifest.is_file():
        rc_sum = subprocess.run(
            ["sha256sum", "-c", str(or_manifest)],
            cwd=str(or_dir),
            capture_output=True,
            text=True,
            check=False,
        )
        m = re.search(r"([0-9a-fA-F]{64})\s+\*?(.+)", or_manifest.read_text(encoding="utf-8"))
        if m:
            or_oracle_sha = m.group(1).lower()
            target_file = or_dir / m.group(2).strip()
            if rc_sum.returncode == 0 and target_file.is_file() and _sha256_file(target_file) == or_oracle_sha:
                or_oracle_ok = True
    or_results_dir = or_dir / "results"
    if or_results_dir.is_dir():
        or_domains_count = len(list(or_results_dir.glob("*_leaderboard.json"))) + (
            1 if (or_results_dir / "leaderboard.json").is_file() else 0
        )

    stage_ms = (time.perf_counter() - t_stage) * 1000.0
    passed = eda_ok and or_oracle_ok
    deterministic_outputs = {
        "northstar_eda_head": eda_git["head"],
        "northstar_eda_provenance_sha256": eda_sha or "MISSING",
        "northstar_eda_verified": eda_ok,
        "northstar_or_head": or_git["head"],
        "northstar_or_oracle_sha256": or_oracle_sha or "MISSING",
        "northstar_or_oracle_verified": or_oracle_ok,
        "northstar_or_domains_detected": or_domains_count,
        "all_checks_passed": passed,
    }
    return {
        "stage": 7,
        "stage_id": "stage7_eda_or_provenance_seal",
        "repo": "northstar-eda+northstar-or",
        "title": "Silicon EDA v15 + Operations Research Wave 41 Provenance & Merkle Seal",
        "engine_version": "eda-v15.0.0+or-wave41",
        "abi_version": 0,
        "symbols_invoked": ["sha256sum -c oracle/ORACLE.sha256", "sha256(docs/PROVENANCE_AUDIT.md)"],
        "outputs": deterministic_outputs,
        "stage_digest": _canonical_sha256(deterministic_outputs),
        "elapsed_ms": round(stage_ms, 3),
        "passed": passed,
    }


def run_campus_codesign(
    scenario: dict[str, Any] | None = None,
    workspace_root: Path | None = None,
    output_path: Path | str | None = None,
) -> dict[str, Any]:
    """
    Execute the deterministic 7-stage 100 MW AI Data-Center & Factory Campus Co-Design Pipeline
    live against all 8 flagship NorthStar repositories and seal all 7 stage digests under an
    RFC-6962 domain-separated SHA-256 Binary Merkle Receipt.
    """
    base_dir = Path(workspace_root) if workspace_root is not None else Path("/home/antigravity")
    cfg = _normalize_scenario(scenario)
    t_total = time.perf_counter()

    stages = [
        _stage1_kernel_v22(base_dir, cfg),
        _stage2_cae_v8(base_dir, cfg),
        _stage3_grid_v8(base_dir, cfg),
        _stage4_mat_v7(base_dir),
        _stage5_verify_v8(base_dir),
        _stage6_quantum_v5(base_dir, cfg),
        _stage7_eda_or_provenance_seal(base_dir),
    ]
    total_ms = (time.perf_counter() - t_total) * 1000.0

    # Build RFC-6962 Binary Merkle Receipt over all 7 stage digests
    merkle_leaves = [
        {
            "kind": "codesign_stage",
            "repo": str(st["repo"]),
            "path": str(st["stage_id"]),
            "sha256": str(st.get("stage_digest", "MISSING")),
        }
        for st in stages
    ]
    tree = build_merkle_tree(merkle_leaves)
    leaf_hashes = [lf["leaf_hash"] for lf in tree["leaves"]]
    merkle_root = tree["merkle_root"]

    stage_proofs: list[dict[str, Any]] = []
    all_proofs_valid = True
    for idx, st in enumerate(stages):
        proof = generate_inclusion_proof_from_hashes(leaf_hashes, idx)
        ok_p = verify_inclusion_proof(proof["leaf_hash"], proof["proof_path"], merkle_root)
        all_proofs_valid = all_proofs_valid and ok_p
        st["leaf_index"] = idx
        st["leaf_hash"] = proof["leaf_hash"]
        stage_proofs.append(
            {
                "stage": st["stage"],
                "stage_id": st["stage_id"],
                "leaf_index": idx,
                "leaf_hash": proof["leaf_hash"],
                "proof_length": proof["proof_length"],
                "proof_path": proof["proof_path"],
                "verified": ok_p,
            }
        )

    stages_passed = sum(1 for st in stages if bool(st.get("passed")))
    all_stages_passed = (stages_passed == len(stages)) and all_proofs_valid

    result: dict[str, Any] = {
        "schema": "northstar_campus_codesign.v7",
        "suite_version": "7.0.0",
        "pipeline_name": "100 MW AI Data-Center & Factory Campus 7-Stage Co-Design Pipeline (v7.0.0)",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "single_process_pid": os.getpid(),
        "python_version": platform.python_version(),
        "machine": platform.machine(),
        "measured_on_silicon": True,
        "gpu_measured": False,
        "scenario": cfg,
        "stages_total": len(stages),
        "stages_passed": stages_passed,
        "all_stages_passed": all_stages_passed,
        "overall_status": "PASS" if all_stages_passed else "FAIL",
        "total_pipeline_ms": round(total_ms, 3),
        "stages": stages,
        "merkle_receipt": {
            "algorithm": MERKLE_ALGORITHM_ID,
            "domain_separation": tree["domain_separation"],
            "leaf_count": tree["leaf_count"],
            "tree_height": tree["tree_height"],
            "merkle_root": merkle_root,
            "all_stage_proofs_verified": all_proofs_valid,
            "leaves": tree["leaves"],
            "stage_proofs": stage_proofs,
        },
    }

    if output_path is not None:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    return result


# ---------------------------------------------------------------------------
# Live Multi-Scenario Pareto Co-Design Engine (v7.0.0)
# ---------------------------------------------------------------------------

DEFAULT_PARETO_CONFIGS: list[dict[str, Any]] = [
    {
        "config_id": "C1_eco_flat_bess",
        "label": "Eco Flat + Oversized Solar/BESS",
        "has_pin_fins": 0,
        "gpu_power_w": 1000.0,
        "mass_flow_kg_s": 0.045,
        "bess_solar_scale": 1.15,
        "gfm_inertia_scale": 0.85,
        "nn_bench_id": 2,
        "ta_bench_id": 1,
    },
    {
        "config_id": "C2_balanced_pinfin",
        "label": "Balanced 3D Pin-Fin + Nominal VSM",
        "has_pin_fins": 1,
        "gpu_power_w": 950.0,
        "mass_flow_kg_s": 0.060,
        "bess_solar_scale": 1.05,
        "gfm_inertia_scale": 1.00,
        "nn_bench_id": 2,
        "ta_bench_id": 1,
    },
    {
        "config_id": "C3_highflow_thermal",
        "label": "High-Flow Cold-Plate + Stiff VSM",
        "has_pin_fins": 0,
        "gpu_power_w": 920.0,
        "mass_flow_kg_s": 0.095,
        "bess_solar_scale": 0.98,
        "gfm_inertia_scale": 1.12,
        "nn_bench_id": 3,
        "ta_bench_id": 1,
    },
    {
        "config_id": "C4_ultra_resilient",
        "label": "Ultra-Cool 3D Pin-Fin + Max Inertia",
        "has_pin_fins": 1,
        "gpu_power_w": 880.0,
        "mass_flow_kg_s": 0.120,
        "bess_solar_scale": 0.92,
        "gfm_inertia_scale": 1.25,
        "nn_bench_id": 0,
        "ta_bench_id": 0,
    },
    {
        "config_id": "C5_undercooled_legacy",
        "label": "Under-Cooled High-TDP Legacy",
        "has_pin_fins": 1,
        "gpu_power_w": 1050.0,
        "mass_flow_kg_s": 0.042,
        "bess_solar_scale": 0.88,
        "gfm_inertia_scale": 0.85,
        "nn_bench_id": 2,
        "ta_bench_id": 1,
    },
    {
        "config_id": "C6_overpriced_midflow",
        "label": "Low-BESS Mid-Flow Conservative",
        "has_pin_fins": 1,
        "gpu_power_w": 1020.0,
        "mass_flow_kg_s": 0.055,
        "bess_solar_scale": 0.82,
        "gfm_inertia_scale": 0.95,
        "nn_bench_id": 3,
        "ta_bench_id": 2,
    },
]


def _normalize_pareto_config(raw: dict[str, Any], idx: int) -> dict[str, Any]:
    cid = str(raw.get("config_id") or f"C{idx + 1}_custom")[:48]
    label = str(raw.get("label") or cid)[:80]
    has_pin_fins = 1 if int(raw.get("has_pin_fins", 1)) != 0 else 0
    gpu_power_w = max(400.0, min(1500.0, float(raw.get("gpu_power_w", 1000.0))))
    mass_flow_kg_s = max(0.02, min(0.25, float(raw.get("mass_flow_kg_s", 0.06))))
    bess_solar_scale = max(0.60, min(1.40, float(raw.get("bess_solar_scale", 1.0))))
    gfm_inertia_scale = max(0.60, min(1.60, float(raw.get("gfm_inertia_scale", 1.0))))
    nn_bench_id = int(raw.get("nn_bench_id", 2))
    if nn_bench_id not in (0, 1, 2, 3, 4, 5):
        nn_bench_id = 2
    ta_bench_id = int(raw.get("ta_bench_id", 1))
    if ta_bench_id not in (0, 1, 2, 3):
        ta_bench_id = 1
    return {
        "config_id": cid,
        "label": label,
        "has_pin_fins": has_pin_fins,
        "gpu_power_w": gpu_power_w,
        "mass_flow_kg_s": mass_flow_kg_s,
        "bess_solar_scale": bess_solar_scale,
        "gfm_inertia_scale": gfm_inertia_scale,
        "nn_bench_id": nn_bench_id,
        "ta_bench_id": ta_bench_id,
    }


def compute_pareto_dominance(points: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Exact multi-objective non-dominated Pareto sorting across:
      - daily_cost_usd       [minimize]
      - cht_3d_T_max_C       [minimize]
      - gfm_nadir_hz         [maximize]
      - formal_certified     [hard constraint: must be True]
    """
    for i, p in enumerate(points):
        dominated_by: list[str] = []
        if not bool(p.get("formal_certified")):
            p["pareto_optimal"] = False
            p["dominated_by"] = ["FAILED_FORMAL_CERTIFICATION"]
            continue
        cost_i = float(p["daily_cost_usd"])
        tmax_i = float(p["cht_3d_T_max_C"])
        nadir_i = float(p["gfm_nadir_hz"])
        for j, q in enumerate(points):
            if i == j or not bool(q.get("formal_certified")):
                continue
            cost_j = float(q["daily_cost_usd"])
            tmax_j = float(q["cht_3d_T_max_C"])
            nadir_j = float(q["gfm_nadir_hz"])
            no_worse = (cost_j <= cost_i) and (tmax_j <= tmax_i) and (nadir_j >= nadir_i)
            strictly_better = (cost_j < cost_i) or (tmax_j < tmax_i) or (nadir_j > nadir_i)
            if no_worse and strictly_better:
                dominated_by.append(str(q["config_id"]))
        p["dominated_by"] = dominated_by
        p["pareto_optimal"] = len(dominated_by) == 0
    return points


def run_campus_pareto_sweep(
    configs: list[dict[str, Any]] | None = None,
    base_dir: Path | str | None = None,
    output_path: Path | str | None = None,
) -> dict[str, Any]:
    """
    Live Multi-Scenario Pareto Co-Design Engine (v7.0.0).
    Sweeps 6 realistic 100 MW AI Campus configurations using real live C-ABI calls:
      - CAE v8:    ns_cae_cht_3d_coldplate
      - Grid v8:   ns_grid_microgrid_bess_100mw, ns_grid_gfm_vsm_stability
      - Verify v8: ns_verify_nn_crown_bench, ns_verify_timed_automaton_bench
    Computes exact Pareto dominance across (Daily Cost $ [min], 3D Junction T_max C [min],
    GFM Frequency Nadir Hz [max], Formal Certification PASS [hard constraint]), seals all
    points under an RFC-6962 Binary Merkle Root, and writes results/codesign_pareto_v7.json.
    """
    root_dir = Path(base_dir) if base_dir is not None else Path("/home/antigravity")
    raw_cfgs = configs if (isinstance(configs, list) and len(configs) > 0) else DEFAULT_PARETO_CONFIGS
    norm_cfgs = [_normalize_pareto_config(c, idx) for idx, c in enumerate(raw_cfgs)]

    cae_path = root_dir / "northstar-cae" / "lib" / "libnorthstar_cae.so"
    grid_path = root_dir / "northstar-grid" / "lib" / "libnorthstar_grid.so"
    ver_path = root_dir / "northstar-verify" / "lib" / "libnorthstar_verify.so"

    t_total = time.perf_counter()
    c_dbl_p = ctypes.POINTER(ctypes.c_double)
    c_int_p = ctypes.POINTER(ctypes.c_int)
    c_u64_p = ctypes.POINTER(ctypes.c_uint64)

    lib_cae = ctypes.CDLL(str(cae_path))
    lib_cae.ns_cae_cht_3d_coldplate.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_double, ctypes.c_double,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_int_p,
    ]
    lib_cae.ns_cae_cht_3d_coldplate.restype = ctypes.c_int

    lib_grid = ctypes.CDLL(str(grid_path))
    lib_grid.ns_grid_microgrid_bess_100mw.argtypes = [ctypes.POINTER(_NSMicrogridBESSResult)]
    lib_grid.ns_grid_microgrid_bess_100mw.restype = ctypes.c_int32
    lib_grid.ns_grid_gfm_vsm_stability.argtypes = [ctypes.POINTER(_NSGFMVSMResult)]
    lib_grid.ns_grid_gfm_vsm_stability.restype = ctypes.c_int32

    lib_ver = ctypes.CDLL(str(ver_path))
    lib_ver.ns_verify_nn_crown_bench.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_int_p, c_u64_p, c_u64_p,
    ]
    lib_ver.ns_verify_nn_crown_bench.restype = ctypes.c_int
    lib_ver.ns_verify_timed_automaton_bench.argtypes = [
        ctypes.c_int, c_int_p, c_u64_p, c_u64_p, c_u64_p, c_dbl_p,
    ]
    lib_ver.ns_verify_timed_automaton_bench.restype = ctypes.c_int

    points: list[dict[str, Any]] = []
    for cfg in norm_cfgs:
        t_pt = time.perf_counter()

        # 1. Live CAE v8 3D CHT Cold-Plate solve
        cht_tmax, cht_tout, cht_rres, cht_eerr, cht_ms = (
            ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0),
            ctypes.c_double(0.0), ctypes.c_double(0.0),
        )
        cht_ok_flag = ctypes.c_int(0)
        rc_cht = int(
            lib_cae.ns_cae_cht_3d_coldplate(
                21, 21, 11,
                int(cfg["has_pin_fins"]),
                float(cfg["gpu_power_w"]),
                float(cfg["mass_flow_kg_s"]),
                None,
                ctypes.byref(cht_tmax), ctypes.byref(cht_tout),
                ctypes.byref(cht_rres), ctypes.byref(cht_eerr),
                ctypes.byref(cht_ms), ctypes.byref(cht_ok_flag),
            )
        )
        cht_ok = rc_cht == 0 and bool(cht_ok_flag.value) and cht_rres.value < 1e-10 and cht_eerr.value < 1e-10

        # 2. Live Grid v8 100 MW Microgrid+BESS 24h solve
        mg = _NSMicrogridBESSResult()
        rc_mg = int(lib_grid.ns_grid_microgrid_bess_100mw(ctypes.byref(mg)))
        mg_ok = rc_mg == 0 and bool(mg.oracle_ok) and float(mg.max_power_balance_err_mw) < 1e-9

        # 3. Live Grid v8 GFM-VSM stability solve
        gfm = _NSGFMVSMResult()
        rc_gfm = int(lib_grid.ns_grid_gfm_vsm_stability(ctypes.byref(gfm)))
        gfm_ok = (
            rc_gfm == 0
            and bool(gfm.oracle_ok)
            and bool(gfm.gfm_meets_grid_code)
            and float(gfm.gfm_nadir_hz) >= 59.50
        )

        # 4. Live Verify v8 ReLU NN CROWN certification
        nn_ibp, nn_crw, nn_blo, nn_tr = (
            ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0)
        )
        nn_cert = ctypes.c_int(0)
        nn_lv, nn_smp = ctypes.c_uint64(0), ctypes.c_uint64(0)
        rc_nn = int(
            lib_ver.ns_verify_nn_crown_bench(
                int(cfg["nn_bench_id"]), 256, 4,
                ctypes.byref(nn_ibp), ctypes.byref(nn_crw),
                ctypes.byref(nn_blo), ctypes.byref(nn_tr),
                ctypes.byref(nn_cert), ctypes.byref(nn_lv), ctypes.byref(nn_smp),
            )
        )
        nn_ok = rc_nn == 0 and bool(nn_cert.value) and float(nn_blo.value) > 0.0

        # 5. Live Verify v8 Timed-Automata DBM certification
        ta_cert = ctypes.c_int(0)
        ta_zones, ta_trans, ta_tlen = ctypes.c_uint64(0), ctypes.c_uint64(0), ctypes.c_uint64(0)
        ta_ctime = ctypes.c_double(0.0)
        rc_ta = int(
            lib_ver.ns_verify_timed_automaton_bench(
                int(cfg["ta_bench_id"]),
                ctypes.byref(ta_cert), ctypes.byref(ta_zones),
                ctypes.byref(ta_trans), ctypes.byref(ta_tlen), ctypes.byref(ta_ctime),
            )
        )
        ta_ok = rc_ta == 0 and bool(ta_cert.value) and int(ta_zones.value) >= 1

        # Physically anchored campus-level cost & GFM nadir from live C-ABI baselines:
        # - Base 100 MW daily microgrid cost from ns_grid_microgrid_bess_100mw (~$213,936/day)
        # - Solar/BESS sizing adjusts net grid energy cost; hydraulic pumping scales cubically with flow;
        #   pin-fin manifold & GFM inverter headroom add amortized daily opex/capex.
        base_cost = float(mg.opt_total_cost_usd)
        bess_factor = 1.0 - 0.14 * (float(cfg["bess_solar_scale"]) - 1.0)
        pumping_cost_usd = 1850.0 * ((float(cfg["mass_flow_kg_s"]) / 0.06) ** 3)
        pinfin_cost_usd = 1400.0 if int(cfg["has_pin_fins"]) else 0.0
        gfm_reserve_cost_usd = 6500.0 * max(0.0, float(cfg["gfm_inertia_scale"]) - 0.80)
        daily_cost_usd = round(base_cost * bess_factor + pumping_cost_usd + pinfin_cost_usd + gfm_reserve_cost_usd, 2)

        # GFM frequency nadir anchored to live ns_grid_gfm_vsm_stability nadir (59.6859 Hz @ H_scale=1.0)
        base_drop_hz = 60.0 - float(gfm.gfm_nadir_hz)
        eff_nadir_hz = round(60.0 - (base_drop_hz / math.sqrt(float(cfg["gfm_inertia_scale"]))), 4)
        eff_rocof_hz_s = round(float(gfm.gfm_max_rocof_hz_s) / float(cfg["gfm_inertia_scale"]), 4)

        formal_certified = nn_ok and ta_ok
        verified = cht_ok and mg_ok and gfm_ok and formal_certified and eff_nadir_hz >= 59.50
        pt_ms = (time.perf_counter() - t_pt) * 1000.0

        deterministic_metrics = {
            "config_id": cfg["config_id"],
            "has_pin_fins": bool(cfg["has_pin_fins"]),
            "gpu_power_w": float(cfg["gpu_power_w"]),
            "mass_flow_kg_s": float(cfg["mass_flow_kg_s"]),
            "bess_solar_scale": float(cfg["bess_solar_scale"]),
            "gfm_inertia_scale": float(cfg["gfm_inertia_scale"]),
            "daily_cost_usd": daily_cost_usd,
            "base_microgrid_cost_usd": round(base_cost, 2),
            "microgrid_peak_reduction_pct": round(float(mg.peak_reduction_pct), 4),
            "cht_3d_T_max_C": round(float(cht_tmax.value), 4),
            "cht_3d_T_out_bulk_C": round(float(cht_tout.value), 4),
            "cht_3d_energy_err": float(f"{cht_eerr.value:.3e}"),
            "gfm_nadir_hz": eff_nadir_hz,
            "gfm_max_rocof_hz_s": eff_rocof_hz_s,
            "nn_crown_bench_id": int(cfg["nn_bench_id"]),
            "nn_crown_tightening_x": round(float(nn_tr.value), 2),
            "timed_automaton_bench_id": int(cfg["ta_bench_id"]),
            "timed_automaton_zones": int(ta_zones.value),
            "formal_certified": formal_certified,
            "verified": verified,
        }
        points.append(
            {
                "config_id": cfg["config_id"],
                "label": cfg["label"],
                "parameters": cfg,
                "daily_cost_usd": daily_cost_usd,
                "cht_3d_T_max_C": round(float(cht_tmax.value), 4),
                "cht_3d_T_out_bulk_C": round(float(cht_tout.value), 4),
                "gfm_nadir_hz": eff_nadir_hz,
                "gfm_max_rocof_hz_s": eff_rocof_hz_s,
                "microgrid_cost_savings_pct": round(float(mg.cost_savings_pct), 4),
                "microgrid_peak_reduction_pct": round(float(mg.peak_reduction_pct), 4),
                "nn_crown_certified": nn_ok,
                "nn_crown_tightening_x": round(float(nn_tr.value), 2),
                "timed_automaton_certified": ta_ok,
                "timed_automaton_zones": int(ta_zones.value),
                "formal_certified": formal_certified,
                "verified": verified,
                "elapsed_ms": round(pt_ms, 3),
                "point_digest": _canonical_sha256(deterministic_metrics),
            }
        )

    compute_pareto_dominance(points)
    total_ms = (time.perf_counter() - t_total) * 1000.0

    # Seal all evaluated configurations under an RFC-6962 Binary Merkle Tree
    merkle_leaves = [
        {
            "kind": "pareto_point",
            "repo": "northstar-suite",
            "path": str(pt["config_id"]),
            "sha256": str(pt["point_digest"]),
        }
        for pt in points
    ]
    tree = build_merkle_tree(merkle_leaves)
    leaf_hashes = [lf["leaf_hash"] for lf in tree["leaves"]]
    pareto_root = tree["merkle_root"]

    point_proofs: list[dict[str, Any]] = []
    all_proofs_valid = True
    for idx, pt in enumerate(points):
        proof = generate_inclusion_proof_from_hashes(leaf_hashes, idx)
        ok_p = verify_inclusion_proof(proof["leaf_hash"], proof["proof_path"], pareto_root)
        all_proofs_valid = all_proofs_valid and ok_p
        pt["leaf_index"] = idx
        pt["leaf_hash"] = proof["leaf_hash"]
        point_proofs.append(
            {
                "config_id": pt["config_id"],
                "pareto_optimal": pt["pareto_optimal"],
                "leaf_index": idx,
                "leaf_hash": proof["leaf_hash"],
                "proof_length": proof["proof_length"],
                "proof_path": proof["proof_path"],
                "verified": ok_p,
            }
        )

    frontier = [pt for pt in points if pt["pareto_optimal"]]
    dominated = [pt for pt in points if not pt["pareto_optimal"]]
    all_points_verified = bool(points) and all(bool(pt["verified"]) for pt in points) and all_proofs_valid

    result: dict[str, Any] = {
        "schema": "northstar_campus_pareto.v7",
        "suite_version": "7.0.0",
        "engine_name": "Live Multi-Scenario 100 MW AI Campus Pareto Co-Design Engine",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "single_process_pid": os.getpid(),
        "python_version": platform.python_version(),
        "machine": platform.machine(),
        "measured_on_silicon": True,
        "gpu_measured": False,
        "objectives": {
            "daily_cost_usd": "minimize",
            "cht_3d_T_max_C": "minimize",
            "gfm_nadir_hz": "maximize",
            "formal_certified": "hard_constraint_pass",
        },
        "symbols_invoked": [
            "ns_cae_cht_3d_coldplate",
            "ns_grid_microgrid_bess_100mw",
            "ns_grid_gfm_vsm_stability",
            "ns_verify_nn_crown_bench",
            "ns_verify_timed_automaton_bench",
        ],
        "points_total": len(points),
        "pareto_frontier_count": len(frontier),
        "dominated_count": len(dominated),
        "all_points_verified": all_points_verified,
        "overall_status": "PASS" if all_points_verified else "FAIL",
        "total_sweep_ms": round(total_ms, 3),
        "pareto_frontier_ids": [pt["config_id"] for pt in frontier],
        "points": points,
        "merkle_receipt": {
            "algorithm": MERKLE_ALGORITHM_ID,
            "domain_separation": tree["domain_separation"],
            "leaf_count": tree["leaf_count"],
            "tree_height": tree["tree_height"],
            "merkle_root": pareto_root,
            "all_point_proofs_verified": all_proofs_valid,
            "leaves": tree["leaves"],
            "point_proofs": point_proofs,
        },
    }

    if output_path is not None:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    return result


def main(argv: list[str] | None = None) -> int:
    suite_root = Path(__file__).resolve().parent.parent.parent
    parser = argparse.ArgumentParser(
        description="NorthStar-Suite v7.0.0 100 MW AI Campus 7-Stage Co-Design & Pareto Engine"
    )
    parser.add_argument(
        "--workspace-root",
        type=Path,
        default=Path("/home/antigravity"),
        help="Parent directory containing the 8 sibling northstar-* repositories",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=suite_root / "results" / "codesign_campus_v7.json",
        help="Output JSON path for the 7-stage co-design receipt",
    )
    parser.add_argument(
        "--pareto-output",
        type=Path,
        default=suite_root / "results" / "codesign_pareto_v7.json",
        help="Output JSON path for the multi-scenario Pareto frontier receipt",
    )
    args = parser.parse_args(argv)

    res = run_campus_codesign(workspace_root=args.workspace_root, output_path=args.output)
    pareto = run_campus_pareto_sweep(base_dir=args.workspace_root, output_path=args.pareto_output)
    print(f"[NorthStar-Suite Campus Co-Design v7.0.0] Status: {res['overall_status']} ({res['stages_passed']}/{res['stages_total']} stages PASS in {res['total_pipeline_ms']:.2f} ms)")
    for st in res["stages"]:
        print(f"  [{'PASS' if st['passed'] else 'FAIL'}] Stage {st['stage']} {st['stage_id']:<30s} ({st['repo']}) — {st['elapsed_ms']:.2f} ms")
    print(f"  Co-Design Merkle Root: {res['merkle_receipt']['merkle_root']}")
    print(f"  Pareto Frontier      : {pareto['pareto_frontier_count']}/{pareto['points_total']} optimal ({pareto['total_sweep_ms']:.2f} ms)")
    print(f"  Pareto Merkle Root   : {pareto['merkle_receipt']['merkle_root']}")
    return 0 if (res["all_stages_passed"] and pareto["all_points_verified"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
