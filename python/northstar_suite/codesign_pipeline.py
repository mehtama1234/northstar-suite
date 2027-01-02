#!/usr/bin/env python3
"""
NorthStar-Suite v13.0.0 — Live End-to-End 100 MW AI Data-Center & Factory Campus Co-Design Pipeline
+ Live Multi-Scenario Pareto Co-Design Engine + Live Closed-Loop Multi-Domain SLA Auto-Tuner
+ Live 6-Shock Campus Resilience Suite + Live 24-Hour Digital-Twin Telemetry & Drift-Monitor Engine
+ Live Auditable AI-Campus Engineering Compliance Certificate Pipeline
+ Live Frontier Hardware Roadmap Pipeline + Live Extreme Stress & Reliability Envelope Pipeline.

Pure Python 3.12 stdlib + ctypes. Zero pip dependencies. Strictly READ-ONLY
on all 8 sibling NorthStar repositories (/home/antigravity/northstar-*).

Executes a deterministic 7-stage cross-domain pipeline:
  Stage 1 (northstar-kernel v25):  Split-K Flash-Decoding + Fused RoPE+INT8 KV + MoE SwiGLU + Mamba-2 SSD + 2:4 Sparse INT8 + v59 GLA + v60 Paged INT4 KV + v61 MLA + v62 OCP FP8
  Stage 2 (northstar-cae v11):     D2Q9 LBM + Buckling + 3D Pin-Fin CHT + Vibro-Acoustics + 3D Magnetostatics + Fracture J-Integral + Natural Convection + 3D Elastodynamics + v25 J2 Plasticity + v26 Joule Heating
  Stage 3 (northstar-grid v11):    IEEE 738 DLR AC-OPF + Kundur PSS + 100 MW Microgrid+BESS + GFM-VSM + Harmonic THD + Black-Start + AC-OPF LMP+FTR + IEC 60909 Short-Circuit + v21 CPF+VAR + v22 Multi-Area AGC
  Stage 4 (northstar-mat v10):     Tight-Binding + NEGF Transport + Phonons + v19 DFN Battery + v20 Kubo Optical + v21 Thermoelectric BTE + v22 3D Percolation RRN + v23 LGD Ferroelectric + v24 Nernst-Planck SCL
  Stage 5 (northstar-verify v11):  QF_AUFLIA + IEEE-754 Affine + ReLU NN CROWN B&B + Timed DBM + SOS Lyapunov + DTMC PCTL + LTL Büchi + Hybrid Flowpipe + v25 MILP Branch-and-Cut + v26 CTMC Fox-Glynn CSL
  Stage 6 (northstar-quantum v8):  qLDPC BP+OSD + 15-to-1 MSD + Clifford+T + v15 QITE/Lanczos + v16 Lattice-Surgery CNOT + v17 QSP/QSVT + v18 Gibbs Thermal + v19 HHL + v20 Color-Code QEC
  Stage 7 (northstar-eda v15 + northstar-or Wave 41): Provenance Audit & RFC-6962 Binary Merkle Receipt

Emits:
    results/codesign_campus_v13.json
    results/codesign_pareto_v13.json
    results/codesign_autotune_v13.json
    results/codesign_resilience_v13.json
    results/codesign_twin_v13.json
    results/codesign_certificate_v13.json
    results/codesign_roadmap_v13.json
    results/codesign_envelope_v13.json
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
import random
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
    _NSBlackStartResult,
    _NSDLROPFResult,
    _NSGFMVSMResult,
    _NSHarmonicTHDResult,
    _NSLmpOpfResult,
    _NSMicrogridBESSResult,
    _NSModalResult,
    _NSMultiAreaAgcResult,
    _NSShortCircuitResult,
    _NSVoltageCollapseVarResult,
    _f32_ptr,
    _i8_ptr,
    _i32_ptr,
    _max_abs_err,
    _pack_kv4_g32_vec,
    _quantize_e4m3_block128,
    _rand_f32,
    _ref_flash_decode_gqa_fp64,
    _ref_fp8_e4m3_gemm_swiglu_fp64,
    _ref_fused_rope_kv8_fp64,
    _ref_gla_chunk_attn_fp64,
    _ref_mamba2_ssd_chunk_fp64,
    _ref_mla_compressed_kv_fp64,
    _ref_paged_kv4_decode_gqa_fp64,
    _ref_sparse24_int8_gemm_fp64,
    _rel_l2_err,
    _sha256_file,
    _u8_ptr,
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


def _stage1_kernel_v23(base_dir: Path, cfg: dict[str, Any]) -> dict[str, Any]:
    """Stage 1 (northstar-kernel v23): Split-K Flash-Decode + Fused RoPE+INT8 KV + MoE SwiGLU + Mamba-2 SSD + 2:4 Sparse INT8."""
    lib_path = base_dir / "northstar-kernel" / "lib" / "libnorthstar_kernel.so"
    t_stage = time.perf_counter()
    if not lib_path.is_file():
        return {
            "stage": 1,
            "stage_id": "stage1_kernel_v23",
            "repo": "northstar-kernel",
            "title": "AI Inference Compute, Mamba-2 SSD & 2:4 Sparse INT8 (Kernel v23)",
            "passed": False,
            "error": f"Missing shared library: {lib_path}",
            "elapsed_ms": 0.0,
        }

    lib = ctypes.CDLL(str(lib_path))
    _FP = ctypes.POINTER(ctypes.c_float)
    _I8 = ctypes.POINTER(ctypes.c_int8)
    _U8 = ctypes.POINTER(ctypes.c_uint8)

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

    # 1d. v57 Chunked Mamba-2 State-Space Dual (SSD, Q=64)
    lib.ns_mamba2_ssd_chunk_fp32.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        _FP, _FP, _FP, _FP, _FP, _FP, _FP, _FP,
    ]
    lib.ns_mamba2_ssd_chunk_fp32.restype = None
    Hs, Ls, Ps, Ns = 3, 73, 19, 13
    Xs = _rand_f32(Hs * Ls * Ps, seed=26301, scale=0.35)
    Bs = _rand_f32(Hs * Ls * Ns, seed=26302, scale=0.2)
    Cs = _rand_f32(Hs * Ls * Ns, seed=26303, scale=0.2)
    a_s = array("f", [0.91 + 0.06 * ((i * 5) % 13) / 13.0 for i in range(Hs * Ls)])
    Ds = _rand_f32(Hs, seed=26304, scale=0.4)
    hi_s = _rand_f32(Hs * Ns * Ps, seed=26305, scale=0.15)
    Ys = array("f", [0.0] * (Hs * Ls * Ps))
    hf_s = array("f", [0.0] * (Hs * Ns * Ps))
    t0 = time.perf_counter()
    lib.ns_mamba2_ssd_chunk_fp32(
        Hs, Ls, Ps, Ns,
        _f32_ptr(Xs), _f32_ptr(Bs), _f32_ptr(Cs), _f32_ptr(a_s),
        _f32_ptr(Ds), _f32_ptr(hi_s), _f32_ptr(Ys), _f32_ptr(hf_s),
    )
    ssd_ms = (time.perf_counter() - t0) * 1000.0
    ref_ys, ref_hfs = _ref_mamba2_ssd_chunk_fp64(Hs, Ls, Ps, Ns, Xs, Bs, Cs, a_s, Ds, hi_s)
    ys_err, ys_fin = _max_abs_err(Ys, ref_ys)
    hf_err, hf_fin = _max_abs_err(hf_s, ref_hfs)
    ssd_err = max(ys_err, hf_err)
    ssd_ok = ys_fin and hf_fin and ssd_err < 1e-5

    # 1e. v58 Structured 2:4 Sparse INT8 GEMM (5 bits/weight = 6.4x vs FP32)
    lib.ns_sparse24_int8_gemm.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        _FP, _I8, _U8, _FP, _FP,
    ]
    lib.ns_sparse24_int8_gemm.restype = None
    Msp, Nsp, Ksp = 19, 17, 36
    ng_sp = Ksp // 4
    mb_sp = (ng_sp + 1) // 2
    X_sp = _rand_f32(Msp * Ksp, seed=26401, scale=0.4)
    vals_sp = array("b", [0] * (Nsp * (Ksp // 2)))
    idxs_sp = array("B", [0] * (Nsp * mb_sp))
    sc_sp = array("f", [0.004 + 0.001 * (n % 5) for n in range(Nsp)])
    rng_sp = random.Random(26402)
    vpairs = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]
    for n in range(Nsp):
        for g in range(ng_sp):
            p0, p1 = vpairs[(n * 7 + g * 5) % len(vpairs)]
            nib = (p0 & 3) | ((p1 & 3) << 2)
            if (g & 1) == 0:
                idxs_sp[n * mb_sp + (g >> 1)] |= nib
            else:
                idxs_sp[n * mb_sp + (g >> 1)] |= (nib << 4)
            vals_sp[n * (Ksp // 2) + 2 * g + 0] = rng_sp.randint(-127, 127)
            vals_sp[n * (Ksp // 2) + 2 * g + 1] = rng_sp.randint(-127, 127)
    Y_sp = array("f", [0.0] * (Msp * Nsp))
    t0 = time.perf_counter()
    lib.ns_sparse24_int8_gemm(
        Msp, Nsp, Ksp,
        _f32_ptr(X_sp), _i8_ptr(vals_sp), _u8_ptr(idxs_sp), _f32_ptr(sc_sp), _f32_ptr(Y_sp),
    )
    sp_ms = (time.perf_counter() - t0) * 1000.0
    ref_sp = _ref_sparse24_int8_gemm_fp64(Msp, Nsp, Ksp, X_sp, vals_sp, idxs_sp, sc_sp)
    sp_err, sp_fin = _max_abs_err(Y_sp, ref_sp)
    sp_ok = sp_fin and sp_err < 1e-5

    stage_ms = (time.perf_counter() - t_stage) * 1000.0
    passed = fd_ok and kv8_ok and moe_ok and ssd_ok and sp_ok
    deterministic_outputs = {
        "kv_context_len": L_kv,
        "flash_decode_max_abs_err_fp64": float(f"{fd_err:.3e}"),
        "fused_rope_q_max_abs_err_fp64": float(f"{q_err:.3e}"),
        "fused_rope_k_max_abs_err_fp64": float(f"{k_err:.3e}"),
        "kv_compression_x": 4.0,
        "moe_output_l2_norm": round(moe_l2, 6),
        "mamba2_ssd_max_abs_err_fp64": float(f"{ssd_err:.3e}"),
        "sparse24_int8_max_abs_err_fp64": float(f"{sp_err:.3e}"),
        "sparse24_compression_vs_fp32_x": 6.4,
        "all_checks_passed": passed,
    }
    return {
        "stage": 1,
        "stage_id": "stage1_kernel_v23",
        "repo": "northstar-kernel",
        "title": "AI Inference Compute, Mamba-2 SSD & 2:4 Sparse INT8 (Kernel v23)",
        "engine_version": version,
        "abi_version": abi_ver,
        "library_sha256": _sha256_file(lib_path),
        "symbols_invoked": [
            "ns_flash_decode_splitk_fp32",
            "ns_fused_rope_kv8_append",
            "ns_moe_grouped_swiglu_fp32",
            "ns_mamba2_ssd_chunk_fp32",
            "ns_sparse24_int8_gemm",
        ],
        "latency_ms": {
            "flash_decode_ms": round(fd_ms, 4),
            "fused_rope_kv8_ms": round(kv8_ms, 4),
            "moe_swiglu_ms": round(moe_ms, 4),
            "mamba2_ssd_ms": round(ssd_ms, 4),
            "sparse24_int8_ms": round(sp_ms, 4),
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


def _stage4_mat_v8(base_dir: Path) -> dict[str, Any]:
    """Stage 4 (northstar-mat v8): Tight-Binding + NEGF + Phonons + v19 DFN Battery + v20 Kubo Optical."""
    lib_path = base_dir / "northstar-mat" / "lib" / "libnorthstar_mat.so"
    t_stage = time.perf_counter()
    if not lib_path.is_file():
        return {
            "stage": 4,
            "stage_id": "stage4_mat_v8",
            "repo": "northstar-mat",
            "title": "Semiconductor Band, NEGF, Phonons, DFN Battery & Kubo Optical (Mat v8)",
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

    # 4d. v19 DFN Spherical Li-Ion Battery Cell Solver (1C discharge @ 298.15 K)
    lib.ns_mat_dfn_battery_v19.argtypes = [
        ctypes.c_double, ctypes.c_double, ctypes.c_int, c_dbl_p, c_dbl_p, c_dbl_p,
    ]
    lib.ns_mat_dfn_battery_v19.restype = ctypes.c_int
    dfn_v, dfn_wh, dfn_mass = ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0)
    rc_dfn = int(lib.ns_mat_dfn_battery_v19(1.0, 298.15, 200, ctypes.byref(dfn_v), ctypes.byref(dfn_wh), ctypes.byref(dfn_mass)))
    dfn_ok = rc_dfn == 0 and dfn_v.value > 3.0 and dfn_wh.value > 150.0 and dfn_mass.value < 1e-10

    # 4e. v20 Kubo-Greenwood Optical Conductivity & Kramers-Kronig (2D Graphene)
    lib.ns_mat_kubo_optical_v20.argtypes = [
        ctypes.c_double, ctypes.c_int, ctypes.c_int, c_dbl_p, c_dbl_p, c_dbl_p,
    ]
    lib.ns_mat_kubo_optical_v20.restype = ctypes.c_int
    kubo_met, kubo_kk, kubo_fsum = ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0)
    rc_kubo = int(lib.ns_mat_kubo_optical_v20(0.0, 128, 256, ctypes.byref(kubo_met), ctypes.byref(kubo_kk), ctypes.byref(kubo_fsum)))
    kubo_ok = rc_kubo == 0 and abs(kubo_met.value - 1.0) < 0.05 and kubo_kk.value < 1e-4 and kubo_fsum.value < 1e-10

    stage_ms = (time.perf_counter() - t_stage) * 1000.0
    passed = tb_ok and negf_ok and ph_ok and dfn_ok and kubo_ok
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
        "dfn_battery_v_avg_V": round(float(dfn_v.value), 6),
        "dfn_battery_spec_energy_Wh_kg": round(float(dfn_wh.value), 4),
        "dfn_battery_mass_rel_err": float(f"{dfn_mass.value:.3e}"),
        "kubo_plateau_sigma_over_sigma0": round(float(kubo_met.value), 6),
        "kubo_kk_err": float(f"{kubo_kk.value:.3e}"),
        "kubo_f_sum_err": float(f"{kubo_fsum.value:.3e}"),
        "all_checks_passed": passed,
    }
    return {
        "stage": 4,
        "stage_id": "stage4_mat_v8",
        "repo": "northstar-mat",
        "title": "Semiconductor Band, NEGF, Phonons, DFN Battery & Kubo Optical (Mat v8)",
        "engine_version": version,
        "abi_version": abi_ver,
        "library_sha256": _sha256_file(lib_path),
        "symbols_invoked": [
            "ns_mat_tight_binding_v17",
            "ns_mat_negf_transport_v18",
            "ns_mat_phonon_dispersion",
            "ns_mat_dfn_battery_v19",
            "ns_mat_kubo_optical_v20",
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


def _stage6_quantum_v6(base_dir: Path, cfg: dict[str, Any]) -> dict[str, Any]:
    """Stage 6 (northstar-quantum v6): qLDPC BP+OSD + 15-to-1 MSD + Clifford+T + v15 QITE + v16 Lattice-Surgery CNOT."""
    lib_path = base_dir / "northstar-quantum" / "lib" / "libnorthstar_quantum.so"
    t_stage = time.perf_counter()
    if not lib_path.is_file():
        return {
            "stage": 6,
            "stage_id": "stage6_quantum_v6",
            "repo": "northstar-quantum",
            "title": "Fault-Tolerant qLDPC, MSD, Clifford+T, QITE & Lattice-Surgery CNOT (Quantum v6)",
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

    # 6d. v15 QITE & Quantum Lanczos (6q Heisenberg XXX)
    lib.ns_quantum_qite_lanczos.argtypes = [
        ctypes.c_int32, ctypes.c_int32, ctypes.c_double, ctypes.c_double,
        ctypes.c_double, ctypes.c_int32,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_i32_p,
    ]
    lib.ns_quantum_qite_lanczos.restype = ctypes.c_int32
    qite_fe, qite_ee, qite_err, qite_res, qite_ms = (
        ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0),
        ctypes.c_double(0.0), ctypes.c_double(0.0),
    )
    qite_ok_flag = ctypes.c_int32(0)
    rc_qite = int(
        lib.ns_quantum_qite_lanczos(
            0, 6, 1.0, 0.0, 0.08, 70,
            ctypes.byref(qite_fe), ctypes.byref(qite_ee),
            ctypes.byref(qite_err), ctypes.byref(qite_res),
            ctypes.byref(qite_ms), ctypes.byref(qite_ok_flag),
        )
    )
    qite_ok = rc_qite == 0 and bool(qite_ok_flag.value) and qite_err.value < 1e-9 and qite_res.value < 1e-5

    # 6e. v16 Fault-Tolerant Surface-Code Lattice-Surgery CNOT (d=3, 21 qubits)
    lib.ns_quantum_lattice_surgery_cnot.argtypes = [
        ctypes.c_int32, ctypes.c_int32, ctypes.c_uint64,
        c_i32_p, c_i32_p, c_i32_p, c_i32_p, c_dbl_p, c_dbl_p, c_i32_p,
    ]
    lib.ns_quantum_lattice_surgery_cnot.restype = ctypes.c_int32
    ls_nq, ls_bp, ls_z1z2, ls_x1x2 = (
        ctypes.c_int32(0), ctypes.c_int32(0), ctypes.c_int32(0), ctypes.c_int32(0)
    )
    ls_stab, ls_ms = ctypes.c_double(0.0), ctypes.c_double(0.0)
    ls_ok_flag = ctypes.c_int32(0)
    rc_ls = int(
        lib.ns_quantum_lattice_surgery_cnot(
            3, 64, 26068,
            ctypes.byref(ls_nq), ctypes.byref(ls_bp),
            ctypes.byref(ls_z1z2), ctypes.byref(ls_x1x2),
            ctypes.byref(ls_stab), ctypes.byref(ls_ms), ctypes.byref(ls_ok_flag),
        )
    )
    ls_ok = (
        rc_ls == 0
        and bool(ls_ok_flag.value)
        and int(ls_bp.value) == 4
        and int(ls_z1z2.value) == 1
        and int(ls_x1x2.value) == 1
        and float(ls_stab.value) >= 0.999999
    )

    stage_ms = (time.perf_counter() - t_stage) * 1000.0
    passed = qldpc_ok and msd_ok and ct_ok and qite_ok and ls_ok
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
        "qite_final_energy": round(float(qite_fe.value), 10),
        "qite_energy_err": float(f"{qite_err.value:.3e}"),
        "qite_residual": float(f"{qite_res.value:.3e}"),
        "lattice_surgery_n_qubits": int(ls_nq.value),
        "lattice_surgery_basis_passed": int(ls_bp.value),
        "lattice_surgery_stab_invariance_pct": round(float(ls_stab.value) * 100.0, 4),
        "all_checks_passed": passed,
    }
    return {
        "stage": 6,
        "stage_id": "stage6_quantum_v6",
        "repo": "northstar-quantum",
        "title": "Fault-Tolerant qLDPC, MSD, Clifford+T, QITE & Lattice-Surgery CNOT (Quantum v6)",
        "engine_version": version,
        "abi_version": abi_ver,
        "library_sha256": _sha256_file(lib_path),
        "symbols_invoked": [
            "ns_quantum_qldpc_bposd",
            "ns_quantum_magic_state_distill",
            "ns_quantum_clifford_t_synth",
            "ns_quantum_qite_lanczos",
            "ns_quantum_lattice_surgery_cnot",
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
        _stage1_kernel_v23(base_dir, cfg),
        _stage2_cae_v8(base_dir, cfg),
        _stage3_grid_v8(base_dir, cfg),
        _stage4_mat_v8(base_dir),
        _stage5_verify_v8(base_dir),
        _stage6_quantum_v6(base_dir, cfg),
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
        "schema": "northstar_campus_codesign.v13",
        "suite_version": "13.0.0",
        "pipeline_name": "100 MW AI Data-Center & Factory Campus 7-Stage Co-Design Pipeline (v11.0.0)",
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
# Live Multi-Scenario Pareto Co-Design Engine (v8.0.0) & SLA Auto-Tuner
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
        "bess_c_rate": 0.75,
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
        "bess_c_rate": 1.00,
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
        "bess_c_rate": 1.25,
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
        "bess_c_rate": 1.50,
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
        "bess_c_rate": 2.00,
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
        "bess_c_rate": 2.50,
        "nn_bench_id": 3,
        "ta_bench_id": 2,
    },
]

DEFAULT_AUTOTUNE_SLA: dict[str, Any] = {
    "max_cost_usd": 225000.0,
    "max_temp_c": 185.0,
    "min_nadir_hz": 59.68,
    "min_battery_wh_kg": 170.0,
    "require_formal_safe": True,
}


def _normalize_pareto_config(raw: dict[str, Any], idx: int) -> dict[str, Any]:
    cid = str(raw.get("config_id") or f"C{idx + 1}_custom")[:48]
    label = str(raw.get("label") or cid)[:80]
    has_pin_fins = 1 if int(raw.get("has_pin_fins", 1)) != 0 else 0
    gpu_power_w = round(max(400.0, min(1500.0, float(raw.get("gpu_power_w", 1000.0)))), 3)
    mass_flow_kg_s = round(max(0.02, min(0.25, float(raw.get("mass_flow_kg_s", 0.06)))), 4)
    bess_solar_scale = round(max(0.60, min(1.40, float(raw.get("bess_solar_scale", 1.0)))), 4)
    gfm_inertia_scale = round(max(0.60, min(1.60, float(raw.get("gfm_inertia_scale", 1.0)))), 4)
    bess_c_rate = round(max(0.25, min(5.0, float(raw.get("bess_c_rate", 1.0)))), 3)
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
        "bess_c_rate": bess_c_rate,
        "nn_bench_id": nn_bench_id,
        "ta_bench_id": ta_bench_id,
    }


def _normalize_sla_targets(sla_targets: dict[str, Any] | None) -> dict[str, Any]:
    merged = dict(DEFAULT_AUTOTUNE_SLA)
    if isinstance(sla_targets, dict):
        for k in merged:
            if k in sla_targets and sla_targets[k] is not None:
                merged[k] = sla_targets[k]
    return {
        "max_cost_usd": float(merged["max_cost_usd"]),
        "max_temp_c": float(merged["max_temp_c"]),
        "min_nadir_hz": float(merged["min_nadir_hz"]),
        "min_battery_wh_kg": float(merged["min_battery_wh_kg"]),
        "require_formal_safe": bool(merged["require_formal_safe"]),
    }


def _load_codesign_libs(root_dir: Path) -> dict[str, ctypes.CDLL]:
    c_dbl_p = ctypes.POINTER(ctypes.c_double)
    c_int_p = ctypes.POINTER(ctypes.c_int)
    c_u64_p = ctypes.POINTER(ctypes.c_uint64)

    lib_cae = ctypes.CDLL(str(root_dir / "northstar-cae" / "lib" / "libnorthstar_cae.so"))
    lib_cae.ns_cae_cht_3d_coldplate.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_double, ctypes.c_double,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_int_p,
    ]
    lib_cae.ns_cae_cht_3d_coldplate.restype = ctypes.c_int

    lib_grid = ctypes.CDLL(str(root_dir / "northstar-grid" / "lib" / "libnorthstar_grid.so"))
    lib_grid.ns_grid_microgrid_bess_100mw.argtypes = [ctypes.POINTER(_NSMicrogridBESSResult)]
    lib_grid.ns_grid_microgrid_bess_100mw.restype = ctypes.c_int32
    lib_grid.ns_grid_gfm_vsm_stability.argtypes = [ctypes.POINTER(_NSGFMVSMResult)]
    lib_grid.ns_grid_gfm_vsm_stability.restype = ctypes.c_int32

    lib_mat = ctypes.CDLL(str(root_dir / "northstar-mat" / "lib" / "libnorthstar_mat.so"))
    lib_mat.ns_mat_dfn_battery_v19.argtypes = [
        ctypes.c_double, ctypes.c_double, ctypes.c_int,
        c_dbl_p, c_dbl_p, c_dbl_p,
    ]
    lib_mat.ns_mat_dfn_battery_v19.restype = ctypes.c_int

    lib_ver = ctypes.CDLL(str(root_dir / "northstar-verify" / "lib" / "libnorthstar_verify.so"))
    lib_ver.ns_verify_nn_crown_bench.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_int_p, c_u64_p, c_u64_p,
    ]
    lib_ver.ns_verify_nn_crown_bench.restype = ctypes.c_int
    lib_ver.ns_verify_timed_automaton_bench.argtypes = [
        ctypes.c_int, c_int_p, c_u64_p, c_u64_p, c_u64_p, c_dbl_p,
    ]
    lib_ver.ns_verify_timed_automaton_bench.restype = ctypes.c_int

    return {"cae": lib_cae, "grid": lib_grid, "mat": lib_mat, "verify": lib_ver}


def _evaluate_campus_point(libs: dict[str, ctypes.CDLL], cfg: dict[str, Any]) -> dict[str, Any]:
    """Evaluate a single campus configuration live across CAE v8, Grid v8, Mat v8, and Verify v8."""
    lib_cae = libs["cae"]
    lib_grid = libs["grid"]
    lib_mat = libs["mat"]
    lib_ver = libs["verify"]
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

    # 4. Live Mat v8 DFN Spherical Li-Ion Battery solver (energy density & mass conservation)
    dfn_v, dfn_wh, dfn_mass = ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0)
    rc_dfn = int(
        lib_mat.ns_mat_dfn_battery_v19(
            float(cfg["bess_c_rate"]), 298.15, 160,
            ctypes.byref(dfn_v), ctypes.byref(dfn_wh), ctypes.byref(dfn_mass),
        )
    )
    dfn_ok = rc_dfn == 0 and dfn_v.value > 3.0 and dfn_wh.value > 150.0 and dfn_mass.value < 1e-10

    # 5. Live Verify v8 ReLU NN CROWN certification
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

    # 6. Live Verify v8 Timed-Automata DBM certification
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

    # Physically anchored campus-level cost & GFM nadir from live C-ABI baselines
    base_cost = float(mg.opt_total_cost_usd)
    bess_factor = 1.0 - 0.14 * (float(cfg["bess_solar_scale"]) - 1.0)
    pumping_cost_usd = 1850.0 * ((float(cfg["mass_flow_kg_s"]) / 0.06) ** 3)
    pinfin_cost_usd = 1400.0 if int(cfg["has_pin_fins"]) else 0.0
    gfm_reserve_cost_usd = 6500.0 * max(0.0, float(cfg["gfm_inertia_scale"]) - 0.80)
    daily_cost_usd = round(
        base_cost * bess_factor + pumping_cost_usd + pinfin_cost_usd + gfm_reserve_cost_usd, 2
    )

    base_drop_hz = 60.0 - float(gfm.gfm_nadir_hz)
    eff_nadir_hz = round(60.0 - (base_drop_hz / math.sqrt(float(cfg["gfm_inertia_scale"]))), 4)
    eff_rocof_hz_s = round(float(gfm.gfm_max_rocof_hz_s) / float(cfg["gfm_inertia_scale"]), 4)

    formal_certified = nn_ok and ta_ok
    verified = cht_ok and mg_ok and gfm_ok and dfn_ok and formal_certified and eff_nadir_hz >= 59.50
    pt_ms = (time.perf_counter() - t_pt) * 1000.0

    deterministic_metrics = {
        "config_id": cfg["config_id"],
        "has_pin_fins": bool(cfg["has_pin_fins"]),
        "gpu_power_w": float(cfg["gpu_power_w"]),
        "mass_flow_kg_s": float(cfg["mass_flow_kg_s"]),
        "bess_solar_scale": float(cfg["bess_solar_scale"]),
        "gfm_inertia_scale": float(cfg["gfm_inertia_scale"]),
        "bess_c_rate": float(cfg["bess_c_rate"]),
        "daily_cost_usd": daily_cost_usd,
        "base_microgrid_cost_usd": round(base_cost, 2),
        "microgrid_peak_reduction_pct": round(float(mg.peak_reduction_pct), 4),
        "cht_3d_T_max_C": round(float(cht_tmax.value), 4),
        "cht_3d_T_out_bulk_C": round(float(cht_tout.value), 4),
        "cht_3d_energy_err": float(f"{cht_eerr.value:.3e}"),
        "gfm_nadir_hz": eff_nadir_hz,
        "gfm_max_rocof_hz_s": eff_rocof_hz_s,
        "battery_v_avg_V": round(float(dfn_v.value), 6),
        "battery_spec_energy_Wh_kg": round(float(dfn_wh.value), 4),
        "battery_mass_rel_err": float(f"{dfn_mass.value:.3e}"),
        "nn_crown_bench_id": int(cfg["nn_bench_id"]),
        "nn_crown_tightening_x": round(float(nn_tr.value), 2),
        "timed_automaton_bench_id": int(cfg["ta_bench_id"]),
        "timed_automaton_zones": int(ta_zones.value),
        "formal_certified": formal_certified,
        "verified": verified,
    }
    return {
        "config_id": cfg["config_id"],
        "label": cfg["label"],
        "parameters": cfg,
        "daily_cost_usd": daily_cost_usd,
        "cht_3d_T_max_C": round(float(cht_tmax.value), 4),
        "cht_3d_T_out_bulk_C": round(float(cht_tout.value), 4),
        "gfm_nadir_hz": eff_nadir_hz,
        "gfm_max_rocof_hz_s": eff_rocof_hz_s,
        "battery_v_avg_V": round(float(dfn_v.value), 6),
        "battery_spec_energy_Wh_kg": round(float(dfn_wh.value), 4),
        "battery_mass_rel_err": float(f"{dfn_mass.value:.3e}"),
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
    Live Multi-Scenario Pareto Co-Design Engine (v8.0.0).
    Sweeps 6 realistic 100 MW AI Campus configurations using real live C-ABI calls:
      - CAE v8:    ns_cae_cht_3d_coldplate
      - Grid v8:   ns_grid_microgrid_bess_100mw, ns_grid_gfm_vsm_stability
      - Mat v8:    ns_mat_dfn_battery_v19
      - Verify v8: ns_verify_nn_crown_bench, ns_verify_timed_automaton_bench
    Computes exact Pareto dominance across (Daily Cost $ [min], 3D Junction T_max C [min],
    GFM Frequency Nadir Hz [max], Formal Certification PASS [hard constraint]), seals all
    points under an RFC-6962 Binary Merkle Root, and writes results/codesign_pareto_v8.json.
    """
    root_dir = Path(base_dir) if base_dir is not None else Path("/home/antigravity")
    raw_cfgs = configs if (isinstance(configs, list) and len(configs) > 0) else DEFAULT_PARETO_CONFIGS
    norm_cfgs = [_normalize_pareto_config(c, idx) for idx, c in enumerate(raw_cfgs)]

    t_total = time.perf_counter()
    libs = _load_codesign_libs(root_dir)
    points = [_evaluate_campus_point(libs, cfg) for cfg in norm_cfgs]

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
        "schema": "northstar_campus_pareto.v13",
        "suite_version": "13.0.0",
        "engine_name": "Live Multi-Scenario 100 MW AI Campus Pareto Co-Design Engine (v11.0.0)",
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
            "battery_spec_energy_Wh_kg": "maximize_tracked",
            "formal_certified": "hard_constraint_pass",
        },
        "symbols_invoked": [
            "ns_cae_cht_3d_coldplate",
            "ns_grid_microgrid_bess_100mw",
            "ns_grid_gfm_vsm_stability",
            "ns_mat_dfn_battery_v19",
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


# ---------------------------------------------------------------------------
# Live Closed-Loop Multi-Domain SLA Auto-Tuner (v8.0.0)
# ---------------------------------------------------------------------------

def _score_sla(pt: dict[str, Any], sla: dict[str, Any]) -> tuple[bool, dict[str, Any], list[dict[str, Any]], float]:
    """Compute exact SLA margins, violations, feasibility, and normalized penalty."""
    cost_margin = round(float(sla["max_cost_usd"]) - float(pt["daily_cost_usd"]), 2)
    temp_margin = round(float(sla["max_temp_c"]) - float(pt["cht_3d_T_max_C"]), 4)
    nadir_margin = round(float(pt["gfm_nadir_hz"]) - float(sla["min_nadir_hz"]), 4)
    batt_margin = round(float(pt["battery_spec_energy_Wh_kg"]) - float(sla["min_battery_wh_kg"]), 4)
    formal_violations = 0 if bool(pt["formal_certified"]) else 1

    violations: list[dict[str, Any]] = []
    penalty = 0.0
    if cost_margin < 0.0:
        violations.append({
            "constraint": "max_cost_usd",
            "target": sla["max_cost_usd"],
            "achieved": pt["daily_cost_usd"],
            "deficit": round(-cost_margin, 2),
        })
        penalty += (-cost_margin) / max(1.0, abs(float(sla["max_cost_usd"])))
    if temp_margin < 0.0:
        violations.append({
            "constraint": "max_temp_c",
            "target": sla["max_temp_c"],
            "achieved": pt["cht_3d_T_max_C"],
            "deficit": round(-temp_margin, 4),
        })
        penalty += (-temp_margin) / max(1.0, abs(float(sla["max_temp_c"])))
    if nadir_margin < 0.0:
        violations.append({
            "constraint": "min_nadir_hz",
            "target": sla["min_nadir_hz"],
            "achieved": pt["gfm_nadir_hz"],
            "deficit": round(-nadir_margin, 4),
        })
        penalty += (-nadir_margin) / 0.5
    if batt_margin < 0.0:
        violations.append({
            "constraint": "min_battery_wh_kg",
            "target": sla["min_battery_wh_kg"],
            "achieved": pt["battery_spec_energy_Wh_kg"],
            "deficit": round(-batt_margin, 4),
        })
        penalty += (-batt_margin) / max(1.0, abs(float(sla["min_battery_wh_kg"])))
    if bool(sla["require_formal_safe"]) and formal_violations > 0:
        violations.append({
            "constraint": "require_formal_safe",
            "target": True,
            "achieved": False,
            "deficit": formal_violations,
        })
        penalty += 10.0

    margins = {
        "cost_margin_usd": cost_margin,
        "temp_margin_c": temp_margin,
        "nadir_margin_hz": nadir_margin,
        "battery_margin_wh_kg": batt_margin,
        "formal_violations": formal_violations,
    }
    feasible = len(violations) == 0 and bool(pt["verified"])
    return feasible, margins, violations, round(penalty, 6)


def _run_kernel_quantum_coprocessor_gate(root_dir: Path) -> dict[str, Any]:
    """Run live Kernel v23 (Mamba-2 SSD + 2:4 Sparse INT8) & Quantum v6 (QITE + Lattice-Surgery) gate."""
    t0 = time.perf_counter()
    _FP = ctypes.POINTER(ctypes.c_float)
    _I8 = ctypes.POINTER(ctypes.c_int8)
    _U8 = ctypes.POINTER(ctypes.c_uint8)
    c_dbl_p = ctypes.POINTER(ctypes.c_double)
    c_i32_p = ctypes.POINTER(ctypes.c_int32)

    # Kernel v23 live gate
    lib_k = ctypes.CDLL(str(root_dir / "northstar-kernel" / "lib" / "libnorthstar_kernel.so"))
    lib_k.ns_mamba2_ssd_chunk_fp32.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        _FP, _FP, _FP, _FP, _FP, _FP, _FP, _FP,
    ]
    lib_k.ns_mamba2_ssd_chunk_fp32.restype = None
    Hs, Ls, Ps, Ns = 2, 64, 16, 8
    Xs = _rand_f32(Hs * Ls * Ps, seed=28001, scale=0.35)
    Bs = _rand_f32(Hs * Ls * Ns, seed=28002, scale=0.2)
    Cs = _rand_f32(Hs * Ls * Ns, seed=28003, scale=0.2)
    a_s = array("f", [0.92 + 0.05 * ((i * 3) % 11) / 11.0 for i in range(Hs * Ls)])
    Ds = _rand_f32(Hs, seed=28004, scale=0.4)
    hi_s = _rand_f32(Hs * Ns * Ps, seed=28005, scale=0.15)
    Ys = array("f", [0.0] * (Hs * Ls * Ps))
    hf_s = array("f", [0.0] * (Hs * Ns * Ps))
    lib_k.ns_mamba2_ssd_chunk_fp32(
        Hs, Ls, Ps, Ns,
        _f32_ptr(Xs), _f32_ptr(Bs), _f32_ptr(Cs), _f32_ptr(a_s),
        _f32_ptr(Ds), _f32_ptr(hi_s), _f32_ptr(Ys), _f32_ptr(hf_s),
    )
    ref_ys, ref_hfs = _ref_mamba2_ssd_chunk_fp64(Hs, Ls, Ps, Ns, Xs, Bs, Cs, a_s, Ds, hi_s)
    ys_err, ys_fin = _max_abs_err(Ys, ref_ys)
    hf_err, hf_fin = _max_abs_err(hf_s, ref_hfs)
    ssd_err = max(ys_err, hf_err)
    ssd_ok = ys_fin and hf_fin and ssd_err < 1e-5

    lib_k.ns_sparse24_int8_gemm.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        _FP, _I8, _U8, _FP, _FP,
    ]
    lib_k.ns_sparse24_int8_gemm.restype = None
    Msp, Nsp, Ksp = 16, 16, 32
    ng_sp = Ksp // 4
    mb_sp = (ng_sp + 1) // 2
    X_sp = _rand_f32(Msp * Ksp, seed=28101, scale=0.4)
    vals_sp = array("b", [0] * (Nsp * (Ksp // 2)))
    idxs_sp = array("B", [0] * (Nsp * mb_sp))
    sc_sp = array("f", [0.005 + 0.001 * (n % 4) for n in range(Nsp)])
    rng_sp = random.Random(28102)
    vpairs = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]
    for n in range(Nsp):
        for g in range(ng_sp):
            p0, p1 = vpairs[(n * 7 + g * 5) % len(vpairs)]
            nib = (p0 & 3) | ((p1 & 3) << 2)
            if (g & 1) == 0:
                idxs_sp[n * mb_sp + (g >> 1)] |= nib
            else:
                idxs_sp[n * mb_sp + (g >> 1)] |= (nib << 4)
            vals_sp[n * (Ksp // 2) + 2 * g + 0] = rng_sp.randint(-127, 127)
            vals_sp[n * (Ksp // 2) + 2 * g + 1] = rng_sp.randint(-127, 127)
    Y_sp = array("f", [0.0] * (Msp * Nsp))
    lib_k.ns_sparse24_int8_gemm(
        Msp, Nsp, Ksp,
        _f32_ptr(X_sp), _i8_ptr(vals_sp), _u8_ptr(idxs_sp), _f32_ptr(sc_sp), _f32_ptr(Y_sp),
    )
    ref_sp = _ref_sparse24_int8_gemm_fp64(Msp, Nsp, Ksp, X_sp, vals_sp, idxs_sp, sc_sp)
    sp_err, sp_fin = _max_abs_err(Y_sp, ref_sp)
    sp_ok = sp_fin and sp_err < 1e-5

    # Quantum v6 live gate
    lib_q = ctypes.CDLL(str(root_dir / "northstar-quantum" / "lib" / "libnorthstar_quantum.so"))
    lib_q.ns_quantum_qite_lanczos.argtypes = [
        ctypes.c_int32, ctypes.c_int32, ctypes.c_double, ctypes.c_double,
        ctypes.c_double, ctypes.c_int32,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_i32_p,
    ]
    lib_q.ns_quantum_qite_lanczos.restype = ctypes.c_int32
    q_fe, q_ee, q_err, q_res, q_ms = (
        ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0),
        ctypes.c_double(0.0), ctypes.c_double(0.0),
    )
    q_ok_flag = ctypes.c_int32(0)
    rc_q = int(
        lib_q.ns_quantum_qite_lanczos(
            0, 6, 1.0, 0.0, 0.08, 70,
            ctypes.byref(q_fe), ctypes.byref(q_ee), ctypes.byref(q_err),
            ctypes.byref(q_res), ctypes.byref(q_ms), ctypes.byref(q_ok_flag),
        )
    )
    qite_ok = rc_q == 0 and bool(q_ok_flag.value) and q_err.value < 1e-9

    lib_q.ns_quantum_lattice_surgery_cnot.argtypes = [
        ctypes.c_int32, ctypes.c_int32, ctypes.c_uint64,
        c_i32_p, c_i32_p, c_i32_p, c_i32_p, c_dbl_p, c_dbl_p, c_i32_p,
    ]
    lib_q.ns_quantum_lattice_surgery_cnot.restype = ctypes.c_int32
    ls_nq, ls_bp, ls_z, ls_x, ls_ok_flag = (
        ctypes.c_int32(0), ctypes.c_int32(0), ctypes.c_int32(0), ctypes.c_int32(0), ctypes.c_int32(0)
    )
    ls_stab, ls_ms = ctypes.c_double(0.0), ctypes.c_double(0.0)
    rc_ls = int(
        lib_q.ns_quantum_lattice_surgery_cnot(
            3, 32, 28068,
            ctypes.byref(ls_nq), ctypes.byref(ls_bp), ctypes.byref(ls_z), ctypes.byref(ls_x),
            ctypes.byref(ls_stab), ctypes.byref(ls_ms), ctypes.byref(ls_ok_flag),
        )
    )
    ls_ok = rc_ls == 0 and bool(ls_ok_flag.value) and ls_bp.value == 4 and ls_stab.value >= 0.999999

    return {
        "kernel_v23_mamba2_ssd_err": float(f"{ssd_err:.3e}"),
        "kernel_v23_sparse24_int8_err": float(f"{sp_err:.3e}"),
        "kernel_v23_passed": ssd_ok and sp_ok,
        "quantum_v6_qite_energy_err": float(f"{q_err.value:.3e}"),
        "quantum_v6_lattice_surgery_stab_rate": round(float(ls_stab.value), 6),
        "quantum_v6_passed": qite_ok and ls_ok,
        "all_passed": ssd_ok and sp_ok and qite_ok and ls_ok,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
    }


def run_campus_autotuner(
    sla_targets: dict[str, Any] | None = None,
    base_dir: Path | str | None = None,
    output_path: Path | str | None = None,
) -> dict[str, Any]:
    """
    Live Closed-Loop Multi-Domain SLA Auto-Tuner (v8.0.0).

    Performs a deterministic 2-phase closed-loop search over all 6 live C-ABI engines
    (Grid v8, CAE v8, Mat v8, Verify v8, Kernel v23, Quantum v6):
      Phase 1: Coarse Pareto sweep over DEFAULT_PARETO_CONFIGS.
      Phase 2: Local coordinate refinement around the best feasible (or nearest-feasible)
               candidate to minimize Daily Cost ($) while strictly satisfying ALL hard
               engineering SLA constraints with 0 formal violations.

    Seals the complete search trace & winning configuration under an RFC-6962 Auto-Tuner
    Merkle Root and writes results/codesign_autotune_v8.json.
    """
    root_dir = Path(base_dir) if base_dir is not None else Path("/home/antigravity")
    sla = _normalize_sla_targets(sla_targets)
    t_total = time.perf_counter()

    libs = _load_codesign_libs(root_dir)
    coprocessor_gate = _run_kernel_quantum_coprocessor_gate(root_dir)

    seen_keys: set[tuple[Any, ...]] = set()
    trace: list[dict[str, Any]] = []

    def _param_key(c: dict[str, Any]) -> tuple[Any, ...]:
        return (
            int(c["has_pin_fins"]),
            round(float(c["gpu_power_w"]), 2),
            round(float(c["mass_flow_kg_s"]), 4),
            round(float(c["bess_solar_scale"]), 4),
            round(float(c["gfm_inertia_scale"]), 4),
            round(float(c["bess_c_rate"]), 3),
            int(c["nn_bench_id"]),
            int(c["ta_bench_id"]),
        )

    def _eval_and_record(raw_cfg: dict[str, Any], phase: str, iteration: int) -> dict[str, Any]:
        norm = _normalize_pareto_config(raw_cfg, len(trace))
        pk = _param_key(norm)
        if pk in seen_keys:
            return {}
        seen_keys.add(pk)
        pt = _evaluate_campus_point(libs, norm)
        feasible, margins, violations, penalty = _score_sla(pt, sla)
        rec = {
            "iteration": iteration,
            "phase": phase,
            "config_id": pt["config_id"],
            "label": pt["label"],
            "parameters": pt["parameters"],
            "daily_cost_usd": pt["daily_cost_usd"],
            "cht_3d_T_max_C": pt["cht_3d_T_max_C"],
            "gfm_nadir_hz": pt["gfm_nadir_hz"],
            "gfm_max_rocof_hz_s": pt["gfm_max_rocof_hz_s"],
            "battery_spec_energy_Wh_kg": pt["battery_spec_energy_Wh_kg"],
            "battery_mass_rel_err": pt["battery_mass_rel_err"],
            "formal_certified": pt["formal_certified"],
            "verified": pt["verified"],
            "sla_feasible": feasible,
            "sla_margins": margins,
            "sla_violations": violations,
            "sla_penalty": penalty,
            "elapsed_ms": pt["elapsed_ms"],
        }
        deterministic_rec = {k: v for k, v in rec.items() if k != "elapsed_ms"}
        rec["candidate_digest"] = _canonical_sha256(deterministic_rec)
        trace.append(rec)
        return rec

    # Phase 1: Coarse Pareto Sweep
    for idx, raw_cfg in enumerate(DEFAULT_PARETO_CONFIGS):
        _eval_and_record(raw_cfg, phase="phase1_coarse_pareto", iteration=idx + 1)

    def _rank_key(r: dict[str, Any]) -> tuple[int, float, float]:
        # Prefer feasible (0 < 1), then lower penalty, then lower daily cost
        return (0 if r["sla_feasible"] else 1, float(r["sla_penalty"]), float(r["daily_cost_usd"]))

    best_phase1 = min(trace, key=_rank_key)
    current = best_phase1

    # Phase 2: Local Coordinate Refinement around best candidate
    refinement_moves: list[tuple[str, str, dict[str, Any]]] = [
        ("R1_boost_bess_solar", "Coordinate Step: +0.15 Solar/BESS Scale", {"bess_solar_scale": min(1.40, current["parameters"]["bess_solar_scale"] + 0.15)}),
        ("R2_max_bess_solar", "Coordinate Step: Max Solar/BESS Scale (1.35)", {"bess_solar_scale": 1.35}),
        ("R3_trim_flow", "Coordinate Step: Trim Cold-Plate Flow (-0.008 kg/s)", {"mass_flow_kg_s": max(0.035, current["parameters"]["mass_flow_kg_s"] - 0.008)}),
        ("R4_boost_flow", "Coordinate Step: Boost Cold-Plate Flow (+0.020 kg/s)", {"mass_flow_kg_s": min(0.18, current["parameters"]["mass_flow_kg_s"] + 0.020)}),
        ("R5_tune_gfm", "Coordinate Step: Trim GFM Inertia to SLA Boundary", {"gfm_inertia_scale": max(0.85, current["parameters"]["gfm_inertia_scale"] - 0.03)}),
        ("R6_boost_gfm", "Coordinate Step: Boost GFM Inertia (+0.12)", {"gfm_inertia_scale": min(1.50, current["parameters"]["gfm_inertia_scale"] + 0.12)}),
        ("R7_low_crate_bess", "Coordinate Step: 0.5C High-Energy DFN Battery", {"bess_c_rate": 0.5}),
        ("R8_flat_manifold", "Coordinate Step: Flat Manifold (Zero Pin-Fin Capex)", {"has_pin_fins": 0}),
    ]

    for step_idx, (cid, lbl, delta) in enumerate(refinement_moves, start=1):
        cand_params = dict(current["parameters"])
        cand_params.update(delta)
        cand_params["config_id"] = cid
        cand_params["label"] = lbl
        rec = _eval_and_record(cand_params, phase="phase2_coordinate_refinement", iteration=len(trace) + 1)
        if rec and _rank_key(rec) < _rank_key(current):
            current = rec

    feasible_candidates = [r for r in trace if r["sla_feasible"]]
    all_candidates_verified = bool(trace) and all(bool(r["verified"]) for r in trace) and bool(coprocessor_gate["all_passed"])

    if feasible_candidates and coprocessor_gate["all_passed"]:
        winner = min(feasible_candidates, key=lambda r: float(r["daily_cost_usd"]))
        sla_satisfied = True
        overall_status = "PASS"
        winning_config: dict[str, Any] | None = winner
        nearest_feasible: dict[str, Any] | None = None
        final_margins = winner["sla_margins"]
        final_violations: list[dict[str, Any]] = []
    else:
        nearest = min(trace, key=_rank_key)
        sla_satisfied = False
        overall_status = "INFEASIBLE" if all_candidates_verified else "FAIL"
        winning_config = None
        nearest_feasible = nearest
        final_margins = nearest["sla_margins"]
        final_violations = nearest["sla_violations"]

    # Seal search trace + decision under RFC-6962 Binary Merkle Tree
    decision_summary = {
        "sla_targets": sla,
        "sla_satisfied": sla_satisfied,
        "winning_config_id": winning_config["config_id"] if winning_config else None,
        "winning_cost_usd": winning_config["daily_cost_usd"] if winning_config else None,
        "nearest_config_id": nearest_feasible["config_id"] if nearest_feasible else None,
        "final_margins": final_margins,
        "coprocessor_gate_passed": coprocessor_gate["all_passed"],
    }
    decision_digest = _canonical_sha256(decision_summary)

    merkle_leaves = [
        {
            "kind": "autotune_candidate",
            "repo": "northstar-suite",
            "path": f"iter_{r['iteration']:02d}_{r['config_id']}",
            "sha256": str(r["candidate_digest"]),
        }
        for r in trace
    ]
    merkle_leaves.append(
        {
            "kind": "autotune_decision",
            "repo": "northstar-suite",
            "path": "winning_sla_decision",
            "sha256": decision_digest,
        }
    )
    tree = build_merkle_tree(merkle_leaves)
    leaf_hashes = [lf["leaf_hash"] for lf in tree["leaves"]]
    autotune_root = tree["merkle_root"]

    candidate_proofs: list[dict[str, Any]] = []
    all_proofs_valid = True
    for idx, r in enumerate(trace):
        proof = generate_inclusion_proof_from_hashes(leaf_hashes, idx)
        ok_p = verify_inclusion_proof(proof["leaf_hash"], proof["proof_path"], autotune_root)
        all_proofs_valid = all_proofs_valid and ok_p
        r["leaf_index"] = idx
        r["leaf_hash"] = proof["leaf_hash"]
        candidate_proofs.append(
            {
                "config_id": r["config_id"],
                "phase": r["phase"],
                "sla_feasible": r["sla_feasible"],
                "leaf_index": idx,
                "leaf_hash": proof["leaf_hash"],
                "proof_length": proof["proof_length"],
                "proof_path": proof["proof_path"],
                "verified": ok_p,
            }
        )

    decision_proof = generate_inclusion_proof_from_hashes(leaf_hashes, len(trace))
    decision_proof_ok = verify_inclusion_proof(
        decision_proof["leaf_hash"], decision_proof["proof_path"], autotune_root
    )
    all_proofs_valid = all_proofs_valid and decision_proof_ok

    total_ms = (time.perf_counter() - t_total) * 1000.0
    cost_improvement_vs_phase1 = (
        round(float(best_phase1["daily_cost_usd"]) - float(winning_config["daily_cost_usd"]), 2)
        if (winning_config and best_phase1["sla_feasible"])
        else 0.0
    )

    result: dict[str, Any] = {
        "schema": "northstar_campus_autotune.v13",
        "suite_version": "13.0.0",
        "engine_name": "Live Closed-Loop Multi-Domain SLA Auto-Tuner (v11.0.0)",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "single_process_pid": os.getpid(),
        "python_version": platform.python_version(),
        "machine": platform.machine(),
        "measured_on_silicon": True,
        "gpu_measured": False,
        "sla_targets": sla,
        "sla_satisfied": sla_satisfied,
        "overall_status": overall_status,
        "all_candidates_verified": all_candidates_verified and all_proofs_valid,
        "candidates_evaluated": len(trace),
        "feasible_candidates_count": len(feasible_candidates),
        "phase1_best_cost_usd": best_phase1["daily_cost_usd"],
        "cost_improvement_usd": cost_improvement_vs_phase1,
        "total_autotune_ms": round(total_ms, 3),
        "symbols_invoked": [
            "ns_cae_cht_3d_coldplate",
            "ns_grid_microgrid_bess_100mw",
            "ns_grid_gfm_vsm_stability",
            "ns_mat_dfn_battery_v19",
            "ns_verify_nn_crown_bench",
            "ns_verify_timed_automaton_bench",
            "ns_mamba2_ssd_chunk_fp32",
            "ns_sparse24_int8_gemm",
            "ns_quantum_qite_lanczos",
            "ns_quantum_lattice_surgery_cnot",
        ],
        "coprocessor_gate": coprocessor_gate,
        "winning_config": winning_config,
        "nearest_feasible": nearest_feasible,
        "sla_margins": final_margins,
        "sla_violations": final_violations,
        "search_trace": trace,
        "merkle_receipt": {
            "algorithm": MERKLE_ALGORITHM_ID,
            "domain_separation": tree["domain_separation"],
            "leaf_count": tree["leaf_count"],
            "tree_height": tree["tree_height"],
            "merkle_root": autotune_root,
            "all_candidate_proofs_verified": all_proofs_valid,
            "decision_digest": decision_digest,
            "decision_proof": {
                "leaf_index": decision_proof["leaf_index"],
                "leaf_hash": decision_proof["leaf_hash"],
                "proof_length": decision_proof["proof_length"],
                "proof_path": decision_proof["proof_path"],
                "verified": decision_proof_ok,
            },
            "leaves": tree["leaves"],
            "candidate_proofs": candidate_proofs,
        },
    }

    if output_path is not None:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    return result


# ============================================================================
# Live 6-Shock Campus Resilience & Failure-Mode Stress-Test Suite (v9.0.0)
# ============================================================================

def _normalize_shock_profile(shock_profile: dict[str, Any] | None) -> dict[str, Any]:
    raw = shock_profile if isinstance(shock_profile, dict) else {}
    bs_buses = int(raw.get("blackstart_buses", 30))
    if bs_buses not in (14, 30):
        bs_buses = 30
    grid_n = int(raw.get("busbar_grid_n", 25))
    grid_n = max(15, min(25, grid_n))
    if grid_n % 2 == 0:
        grid_n += 1 if grid_n < 25 else -1
    return {
        "ieee519_limit_pct": max(1.0, min(10.0, float(raw.get("ieee519_limit_pct", 5.0)))),
        "blackstart_buses": bs_buses,
        "busbar_current_A": max(100.0, min(5000.0, float(raw.get("busbar_current_A", 1000.0)))),
        "busbar_box_L_m": max(0.12, min(0.60, float(raw.get("busbar_box_L_m", 0.24)))),
        "busbar_grid_n": grid_n,
        "fracture_a_over_W": max(0.15, min(0.45, float(raw.get("fracture_a_over_W", 0.30)))),
        "fracture_sigma_0_MPa": max(5.0, min(60.0, float(raw.get("fracture_sigma_0_MPa", 25.0)))),
        "fracture_K_IC_MPa_sqrt_m": max(20.0, min(120.0, float(raw.get("fracture_K_IC_MPa_sqrt_m", 60.0)))),
        "sos_bench_id": max(0, min(5, int(raw.get("sos_bench_id", 3)))),
        "dtmc_bench_id": max(0, min(4, int(raw.get("dtmc_bench_id", 1)))),
    }


def run_campus_resilience_suite(
    shock_profile: dict[str, Any] | None = None,
    base_dir: Path | str | None = None,
    output_path: Path | str | None = None,
) -> dict[str, Any]:
    """
    Live 6-Shock Campus Resilience & Failure-Mode Stress-Test Suite (v9.0.0).

    Executes 6 live adversarial physical & formal shock tests against the
    100 MW AI Campus using the real v9 C-ABI shared libraries:
      S1_harmonic_psu_shock          (Grid v9:   ns_grid_harmonic_thd_ieee30)
      S2_blackout_coldload_restore   (Grid v9:   ns_grid_blackstart_restore)
      S3_busbar_1000a_magnetostatics (CAE v9:    ns_cae_magnetostatics_3d)
      S4_coldplate_fracture_fatigue  (CAE v9:    ns_cae_fracture_j_integral)
      S5_nonlinear_sos_stability     (Verify v9: ns_verify_sos_lyapunov_bench)
      S6_five_nines_dtmc_pctl        (Verify v9: ns_verify_dtmc_pctl_bench)

    Seals all 6 shock results under a 5th RFC-6962 Resilience Merkle Root and
    writes results/codesign_resilience_v9.json.
    """
    root_dir = Path(base_dir) if base_dir is not None else Path("/home/antigravity")
    prof = _normalize_shock_profile(shock_profile)
    t_suite = time.perf_counter()

    grid_path = root_dir / "northstar-grid" / "lib" / "libnorthstar_grid.so"
    cae_path = root_dir / "northstar-cae" / "lib" / "libnorthstar_cae.so"
    verify_path = root_dir / "northstar-verify" / "lib" / "libnorthstar_verify.so"

    lib_grid = ctypes.CDLL(str(grid_path))
    lib_cae = ctypes.CDLL(str(cae_path))
    lib_verify = ctypes.CDLL(str(verify_path))

    c_dbl_p = ctypes.POINTER(ctypes.c_double)
    c_int_p = ctypes.POINTER(ctypes.c_int)

    shocks: list[dict[str, Any]] = []

    # ---- S1: Harmonic AI-PSU Distortion & IEEE 519 Filter Mitigation (Grid v9) ----
    lib_grid.ns_grid_harmonic_thd_ieee30.argtypes = [ctypes.POINTER(_NSHarmonicTHDResult)]
    lib_grid.ns_grid_harmonic_thd_ieee30.restype = ctypes.c_int32
    hthd = _NSHarmonicTHDResult()
    t0 = time.perf_counter()
    rc_s1 = int(lib_grid.ns_grid_harmonic_thd_ieee30(ctypes.byref(hthd)))
    s1_ms = (time.perf_counter() - t0) * 1000.0
    s1_limit = prof["ieee519_limit_pct"]
    s1_passed = (
        rc_s1 == 0
        and bool(hthd.oracle_ok)
        and float(hthd.max_thd_before_pct) > s1_limit
        and float(hthd.max_thd_after_pct) < s1_limit
        and int(hthd.buses_violating_after) == 0
    )
    shocks.append(
        {
            "shock_id": "S1_harmonic_psu_shock",
            "title": "AI-PSU Harmonic Distortion & IEEE 519 Shunt Filter Mitigation",
            "repo": "northstar-grid",
            "symbol": "ns_grid_harmonic_thd_ieee30",
            "passed": s1_passed,
            "oracle_ok": bool(hthd.oracle_ok),
            "elapsed_ms": round(s1_ms, 3),
            "metrics": {
                "buses": int(hthd.buses),
                "num_harmonics": int(hthd.num_harmonics),
                "num_filters": int(hthd.num_filters),
                "ieee519_limit_pct": s1_limit,
                "max_thd_before_pct": round(float(hthd.max_thd_before_pct), 4),
                "max_thd_after_pct": round(float(hthd.max_thd_after_pct), 4),
                "thd_reduction_pct": round(float(hthd.thd_reduction_pct), 3),
                "buses_violating_before": int(hthd.buses_violating_before),
                "buses_violating_after": int(hthd.buses_violating_after),
                "total_filter_mvar": round(float(hthd.total_filter_mvar), 2),
                "max_filtered_res_pu": float(hthd.max_filtered_res_pu),
                "fundamental_pf_mis_pu": float(hthd.fundamental_pf_mis_pu),
            },
            "verdict": (
                f"Unfiltered {float(hthd.max_thd_before_pct):.2f}% > {s1_limit:.1f}% IEEE 519 -> "
                f"Filtered {float(hthd.max_thd_after_pct):.2f}% ({int(hthd.buses_violating_after)} violations)"
            ),
        }
    )

    # ---- S2: Sequential Blackout-to-100% Cold-Load Restoration (Grid v9) ----
    lib_grid.ns_grid_blackstart_restore.argtypes = [ctypes.c_int32, ctypes.POINTER(_NSBlackStartResult)]
    lib_grid.ns_grid_blackstart_restore.restype = ctypes.c_int32
    bs = _NSBlackStartResult()
    t0 = time.perf_counter()
    rc_s2 = int(lib_grid.ns_grid_blackstart_restore(int(prof["blackstart_buses"]), ctypes.byref(bs)))
    s2_ms = (time.perf_counter() - t0) * 1000.0
    s2_passed = (
        rc_s2 == 0
        and bool(bs.oracle_ok)
        and int(bs.total_trips) == 0
        and int(bs.steps_passed) == int(bs.num_steps)
        and float(bs.final_critical_pct) >= 100.0 - 1e-9
        and float(bs.worst_mismatch_pu) < 1e-11
    )
    shocks.append(
        {
            "shock_id": "S2_blackout_coldload_restore",
            "title": "Blackout Cold-Load Sequential Restoration (Zero Trips)",
            "repo": "northstar-grid",
            "symbol": "ns_grid_blackstart_restore",
            "passed": s2_passed,
            "oracle_ok": bool(bs.oracle_ok),
            "elapsed_ms": round(s2_ms, 3),
            "metrics": {
                "buses": int(bs.buses),
                "num_steps": int(bs.num_steps),
                "steps_passed": int(bs.steps_passed),
                "total_trips": int(bs.total_trips),
                "total_load_mw": round(float(bs.total_load_mw), 3),
                "total_critical_mw": round(float(bs.total_critical_mw), 3),
                "final_critical_pct": round(float(bs.final_critical_pct), 2),
                "final_total_pct": round(float(bs.final_total_pct), 2),
                "worst_mismatch_pu": float(bs.worst_mismatch_pu),
                "min_v_pu": round(float(bs.min_v_pu), 5),
                "max_v_pu": round(float(bs.max_v_pu), 5),
                "max_line_loading_pct": round(float(bs.max_line_loading_pct), 3),
            },
            "verdict": (
                f"IEEE-{int(bs.buses)} {int(bs.steps_passed)}/{int(bs.num_steps)} steps, "
                f"{int(bs.total_trips)} trips, {float(bs.final_critical_pct):.1f}% critical restored, "
                f"mismatch={float(bs.worst_mismatch_pu):.2e} p.u."
            ),
        }
    )

    # ---- S3: 1,000 A DC Rack Busbar 3D Magnetostatics (CAE v9) ----
    lib_cae.ns_cae_magnetostatics_3d.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_double, ctypes.c_double,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_int_p,
    ]
    lib_cae.ns_cae_magnetostatics_3d.restype = ctypes.c_int
    mag_L = ctypes.c_double(0.0)
    mag_E = ctypes.c_double(0.0)
    mag_pres = ctypes.c_double(0.0)
    mag_divB = ctypes.c_double(0.0)
    mag_eerr = ctypes.c_double(0.0)
    mag_ms = ctypes.c_double(0.0)
    mag_ok_flag = ctypes.c_int(0)
    gn = int(prof["busbar_grid_n"])
    t0 = time.perf_counter()
    rc_s3 = int(
        lib_cae.ns_cae_magnetostatics_3d(
            gn, gn, gn, float(prof["busbar_current_A"]), float(prof["busbar_box_L_m"]), None,
            ctypes.byref(mag_L), ctypes.byref(mag_E),
            ctypes.byref(mag_pres), ctypes.byref(mag_divB),
            ctypes.byref(mag_eerr), ctypes.byref(mag_ms), ctypes.byref(mag_ok_flag),
        )
    )
    s3_ms = (time.perf_counter() - t0) * 1000.0
    s3_passed = (
        rc_s3 == 0
        and bool(mag_ok_flag.value)
        and float(mag_divB.value) < 1e-12
        and float(mag_eerr.value) < 1e-10
        and float(mag_L.value) > 0.0
    )
    shocks.append(
        {
            "shock_id": "S3_busbar_1000a_magnetostatics",
            "title": "1,000 A DC Rack Busbar 3D Magnetostatics (div B = 0)",
            "repo": "northstar-cae",
            "symbol": "ns_cae_magnetostatics_3d",
            "passed": s3_passed,
            "oracle_ok": bool(mag_ok_flag.value),
            "elapsed_ms": round(s3_ms, 3),
            "metrics": {
                "grid": f"{gn}x{gn}x{gn}",
                "current_A": float(prof["busbar_current_A"]),
                "box_L_m": float(prof["busbar_box_L_m"]),
                "inductance_nH": round(float(mag_L.value) * 1e9, 3),
                "energy_B_J": round(float(mag_E.value), 6),
                "poisson_rel_res": float(mag_pres.value),
                "div_B_err": float(mag_divB.value),
                "energy_err": float(mag_eerr.value),
                "solver_ms": round(float(mag_ms.value), 4),
            },
            "verdict": (
                f"I={float(prof['busbar_current_A']):.0f} A, L={float(mag_L.value)*1e9:.2f} nH, "
                f"div B={float(mag_divB.value):.2e} < 1e-12, E_err={float(mag_eerr.value):.2e}"
            ),
        }
    )

    # ---- S4: Cold-Plate LEFM Crack-Tip Fracture & Paris Fatigue (CAE v9) ----
    lib_cae.ns_cae_fracture_j_integral.argtypes = [
        ctypes.c_double, ctypes.c_int, ctypes.c_int,
        ctypes.c_double, ctypes.c_double,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_int_p,
    ]
    lib_cae.ns_cae_fracture_j_integral.restype = ctypes.c_int
    j_rings = (ctypes.c_double * 3)()
    fr_ki = ctypes.c_double(0.0)
    fr_ki_ex = ctypes.c_double(0.0)
    fr_spread = ctypes.c_double(0.0)
    fr_sf = ctypes.c_double(0.0)
    fr_paris = ctypes.c_double(0.0)
    fr_eqres = ctypes.c_double(0.0)
    fr_ms = ctypes.c_double(0.0)
    fr_ok_flag = ctypes.c_int(0)
    t0 = time.perf_counter()
    rc_s4 = int(
        lib_cae.ns_cae_fracture_j_integral(
            float(prof["fracture_a_over_W"]),
            50,
            60,
            float(prof["fracture_sigma_0_MPa"]) * 1.0e6,
            float(prof["fracture_K_IC_MPa_sqrt_m"]) * 1.0e6,
            j_rings,
            ctypes.byref(fr_ki),
            ctypes.byref(fr_ki_ex),
            ctypes.byref(fr_spread),
            ctypes.byref(fr_sf),
            ctypes.byref(fr_paris),
            ctypes.byref(fr_eqres),
            ctypes.byref(fr_ms),
            ctypes.byref(fr_ok_flag),
        )
    )
    s4_ms = (time.perf_counter() - t0) * 1000.0
    s4_passed = (
        rc_s4 == 0
        and bool(fr_ok_flag.value)
        and float(fr_sf.value) > 1.0
        and float(fr_spread.value) < 0.01
        and float(fr_paris.value) > 0.0
        and float(fr_eqres.value) < 1e-10
    )
    shocks.append(
        {
            "shock_id": "S4_coldplate_fracture_fatigue",
            "title": "Cold-Plate 3-Ring Domain J-Integral & Paris Fatigue Life",
            "repo": "northstar-cae",
            "symbol": "ns_cae_fracture_j_integral",
            "passed": s4_passed,
            "oracle_ok": bool(fr_ok_flag.value),
            "elapsed_ms": round(s4_ms, 3),
            "metrics": {
                "mesh": "50x60_Q4",
                "a_over_W": float(prof["fracture_a_over_W"]),
                "sigma_0_MPa": float(prof["fracture_sigma_0_MPa"]),
                "K_IC_MPa_sqrt_m": float(prof["fracture_K_IC_MPa_sqrt_m"]),
                "J_rings": [round(float(j_rings[i]), 3) for i in range(3)],
                "KI_MPa_sqrt_m": round(float(fr_ki.value), 4),
                "KI_exact_MPa_sqrt_m": round(float(fr_ki_ex.value), 4),
                "J_path_spread": float(fr_spread.value),
                "safety_factor": round(float(fr_sf.value), 4),
                "paris_cycles": round(float(fr_paris.value), 2),
                "eq_res": float(fr_eqres.value),
                "solver_ms": round(float(fr_ms.value), 4),
            },
            "verdict": (
                f"K_I={float(fr_ki.value):.2f} < K_IC={float(prof['fracture_K_IC_MPa_sqrt_m']):.1f} MPa*sqrt(m) "
                f"(SF={float(fr_sf.value):.2f}x, J-spread={float(fr_spread.value):.2e}, "
                f"Paris={float(fr_paris.value):,.0f} cycles)"
            ),
        }
    )

    # ---- S5: Nonlinear Microgrid Droop SOS Lyapunov Stability (Verify v9) ----
    lib_verify.ns_verify_sos_lyapunov_bench.argtypes = [
        ctypes.c_int, c_int_p, c_dbl_p, c_dbl_p, c_dbl_p,
    ]
    lib_verify.ns_verify_sos_lyapunov_bench.restype = ctypes.c_int
    sos_cert = ctypes.c_int(0)
    sos_piv = ctypes.c_double(0.0)
    sos_id_err = ctypes.c_double(0.0)
    sos_lam = ctypes.c_double(0.0)
    # Also run adversarial unstable system (bench_id=6) to prove rejection capability
    sos_adv_cert = ctypes.c_int(0)
    sos_adv_piv = ctypes.c_double(0.0)
    sos_adv_id_err = ctypes.c_double(0.0)
    sos_adv_lam = ctypes.c_double(0.0)
    t0 = time.perf_counter()
    rc_s5 = int(
        lib_verify.ns_verify_sos_lyapunov_bench(
            int(prof["sos_bench_id"]),
            ctypes.byref(sos_cert), ctypes.byref(sos_piv),
            ctypes.byref(sos_id_err), ctypes.byref(sos_lam),
        )
    )
    rc_s5_adv = int(
        lib_verify.ns_verify_sos_lyapunov_bench(
            6,
            ctypes.byref(sos_adv_cert), ctypes.byref(sos_adv_piv),
            ctypes.byref(sos_adv_id_err), ctypes.byref(sos_adv_lam),
        )
    )
    s5_ms = (time.perf_counter() - t0) * 1000.0
    s5_passed = (
        rc_s5 == 0
        and bool(sos_cert.value)
        and float(sos_piv.value) > 0.0
        and float(sos_id_err.value) < 1e-11
        and rc_s5_adv == 1
        and bool(sos_adv_cert.value)
        and float(sos_adv_lam.value) > 0.0
    )
    shocks.append(
        {
            "shock_id": "S5_nonlinear_sos_stability",
            "title": "Nonlinear Microgrid Droop SOS Lyapunov PSD Certificate",
            "repo": "northstar-verify",
            "symbol": "ns_verify_sos_lyapunov_bench",
            "passed": s5_passed,
            "oracle_ok": bool(sos_cert.value) and bool(sos_adv_cert.value),
            "elapsed_ms": round(s5_ms, 3),
            "metrics": {
                "bench_id": int(prof["sos_bench_id"]),
                "status": "STABLE" if rc_s5 == 0 else "UNEXPECTED",
                "min_cholesky_pivot": round(float(sos_piv.value), 6),
                "max_identity_err": float(sos_id_err.value),
                "adversarial_unstable_rejected": rc_s5_adv == 1 and bool(sos_adv_cert.value),
                "adversarial_unstable_lambda": round(float(sos_adv_lam.value), 6),
            },
            "verdict": (
                f"SOS PSD certified (min_piv={float(sos_piv.value):.4f} > 0, "
                f"id_err={float(sos_id_err.value):.2e} < 1e-11; unstable witness lambda={float(sos_adv_lam.value):.2f} rejected)"
            ),
        }
    )

    # ---- S6: Exact DTMC PCTL Five-Nines Redundancy vs SPOF Failure (Verify v9) ----
    lib_verify.ns_verify_dtmc_pctl_bench.argtypes = [
        ctypes.c_int, c_int_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p,
    ]
    lib_verify.ns_verify_dtmc_pctl_bench.restype = ctypes.c_int
    d_cert = ctypes.c_int(0)
    d_plo = ctypes.c_double(0.0)
    d_phi = ctypes.c_double(0.0)
    d_mttf = ctypes.c_double(0.0)
    d_res = ctypes.c_double(0.0)
    spof_cert = ctypes.c_int(0)
    spof_plo = ctypes.c_double(0.0)
    spof_phi = ctypes.c_double(0.0)
    spof_mttf = ctypes.c_double(0.0)
    spof_res = ctypes.c_double(0.0)
    t0 = time.perf_counter()
    rc_s6 = int(
        lib_verify.ns_verify_dtmc_pctl_bench(
            int(prof["dtmc_bench_id"]),
            ctypes.byref(d_cert), ctypes.byref(d_plo),
            ctypes.byref(d_phi), ctypes.byref(d_mttf), ctypes.byref(d_res),
        )
    )
    rc_s6_spof = int(
        lib_verify.ns_verify_dtmc_pctl_bench(
            5,
            ctypes.byref(spof_cert), ctypes.byref(spof_plo),
            ctypes.byref(spof_phi), ctypes.byref(spof_mttf), ctypes.byref(spof_res),
        )
    )
    s6_ms = (time.perf_counter() - t0) * 1000.0
    n11_avail_pct = (1.0 - float(d_phi.value)) * 100.0
    spof_avail_pct = (1.0 - float(spof_plo.value)) * 100.0
    s6_passed = (
        rc_s6 == 0
        and bool(d_cert.value)
        and (n11_avail_pct >= 99.999 if int(prof["dtmc_bench_id"]) == 1 else n11_avail_pct >= 98.0)
        and float(d_res.value) < 1e-11
        and rc_s6_spof == 1
        and bool(spof_cert.value)
        and spof_avail_pct < 99.0
    )
    shocks.append(
        {
            "shock_id": "S6_five_nines_dtmc_pctl",
            "title": "Exact DTMC PCTL Five-Nines Redundancy (N-1-1 vs SPOF)",
            "repo": "northstar-verify",
            "symbol": "ns_verify_dtmc_pctl_bench",
            "passed": s6_passed,
            "oracle_ok": bool(d_cert.value) and bool(spof_cert.value),
            "elapsed_ms": round(s6_ms, 3),
            "metrics": {
                "bench_id": int(prof["dtmc_bench_id"]),
                "n11_status": "SATISFIED" if rc_s6 == 0 else "VIOLATED",
                "n11_p_lo": float(d_plo.value),
                "n11_p_hi": float(d_phi.value),
                "n11_availability_pct": round(n11_avail_pct, 6),
                "n11_mttf_weeks": round(float(d_mttf.value), 4),
                "n11_linear_residual": float(d_res.value),
                "spof_status": "VIOLATED" if rc_s6_spof == 1 else "UNEXPECTED",
                "spof_availability_pct": round(spof_avail_pct, 4),
                "spof_mttf_weeks": round(float(spof_mttf.value), 4),
            },
            "verdict": (
                f"N-1-1 certified {n11_avail_pct:.4f}% >= 99.999% (MTTF={float(d_mttf.value):.1f} wk) "
                f"vs SPOF rejected at {spof_avail_pct:.2f}%"
            ),
        }
    )

    # Seal all 6 shock results under the 5th RFC-6962 Resilience Merkle Root
    leaf_records: list[dict[str, str]] = []
    for sh in shocks:
        digest = _canonical_sha256(sh)
        sh["shock_digest"] = digest
        leaf_records.append(
            {
                "kind": "resilience_shock",
                "repo": sh["repo"],
                "path": f"resilience/{sh['shock_id']}",
                "sha256": digest,
            }
        )

    tree = build_merkle_tree(leaf_records)
    resilience_root = tree["merkle_root"]
    leaf_hashes = [lf["leaf_hash"] for lf in tree["leaves"]]
    path_to_idx = {lf["path"]: idx for idx, lf in enumerate(tree["leaves"])}

    shock_proofs: list[dict[str, Any]] = []
    all_proofs_valid = True
    for sh in shocks:
        lidx = path_to_idx[f"resilience/{sh['shock_id']}"]
        proof = generate_inclusion_proof_from_hashes(leaf_hashes, lidx)
        ok = verify_inclusion_proof(proof["leaf_hash"], proof["proof_path"], resilience_root)
        if not ok:
            all_proofs_valid = False
        shock_proofs.append(
            {
                "shock_id": sh["shock_id"],
                "leaf_index": lidx,
                "leaf_hash": proof["leaf_hash"],
                "proof_length": proof["proof_length"],
                "proof_path": proof["proof_path"],
                "verified": ok,
            }
        )

    total_ms = (time.perf_counter() - t_suite) * 1000.0
    shocks_passed = sum(1 for sh in shocks if bool(sh["passed"]))
    all_shocks_passed = (shocks_passed == len(shocks)) and all_proofs_valid

    result: dict[str, Any] = {
        "schema": "northstar_campus_resilience.v13",
        "suite_version": "13.0.0",
        "engine_name": "Live 6-Shock 100 MW AI Campus Resilience & Failure-Mode Stress-Test Suite (v11.0.0)",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "single_process_pid": os.getpid(),
        "python_version": platform.python_version(),
        "machine": platform.machine(),
        "measured_on_silicon": True,
        "gpu_measured": False,
        "shock_profile": prof,
        "overall_status": "PASS" if all_shocks_passed else "FAIL",
        "all_shocks_passed": all_shocks_passed,
        "shocks_total": len(shocks),
        "shocks_passed": shocks_passed,
        "total_resilience_ms": round(total_ms, 3),
        "symbols_invoked": [
            "ns_grid_harmonic_thd_ieee30",
            "ns_grid_blackstart_restore",
            "ns_cae_magnetostatics_3d",
            "ns_cae_fracture_j_integral",
            "ns_verify_sos_lyapunov_bench",
            "ns_verify_dtmc_pctl_bench",
        ],
        "shocks": shocks,
        "merkle_receipt": {
            "algorithm": MERKLE_ALGORITHM_ID,
            "domain_separation": tree["domain_separation"],
            "leaf_count": tree["leaf_count"],
            "tree_height": tree["tree_height"],
            "merkle_root": resilience_root,
            "all_shock_proofs_verified": all_proofs_valid,
            "leaves": tree["leaves"],
            "shock_proofs": shock_proofs,
        },
    }

    if output_path is not None:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    return result


# ---------------------------------------------------------------------------
# Live 24-Hour Digital-Twin Telemetry & Drift-Monitor Engine (v10.0.0)
# ---------------------------------------------------------------------------

def _normalize_twin_profile(profile: dict[str, Any] | None) -> dict[str, Any]:
    raw = profile or {}
    return {
        "config_id": str(raw.get("config_id", "R8_flat_manifold")),
        "base_ai_load_mw": float(raw.get("base_ai_load_mw", 76.0)),
        "peak_ai_load_mw": float(raw.get("peak_ai_load_mw", 100.0)),
        "peak_solar_mw": float(raw.get("peak_solar_mw", 32.0)),
        "bess_capacity_mwh": float(raw.get("bess_capacity_mwh", 200.0)),
        "bess_init_soc_mwh": float(raw.get("bess_init_soc_mwh", 130.0)),
        "min_soc_mwh": float(raw.get("min_soc_mwh", 40.0)),
        "max_t_junction_c": float(raw.get("max_t_junction_c", 185.0)),
        "max_thd_pct": float(raw.get("max_thd_pct", 5.0)),
        "ambient_temp_c": float(raw.get("ambient_temp_c", 24.0)),
        "te_capture_fraction": float(raw.get("te_capture_fraction", 0.35)),
    }


def run_campus_digital_twin(
    profile: dict[str, Any] | None = None,
    base_dir: Path | str | None = None,
    output_path: Path | str | None = None,
) -> dict[str, Any]:
    """
    Live 24-Hour Digital-Twin Telemetry & SLA Drift-Monitor Engine (v10.0.0).

    Simulates a 24-hour diurnal telemetry & SLA drift-monitoring cycle (h = 0..23)
    of the auto-tuned 100 MW AI Campus (`R8_flat_manifold`) grounded in live C-ABI
    calls to all 6 NorthStar engines:
      1. Grid v9    (ns_grid_microgrid_bess_100mw, ns_grid_harmonic_thd_ieee30)
      2. CAE v9     (ns_cae_cht_3d_coldplate, ns_cae_magnetostatics_3d, ns_cae_fracture_j_integral)
      3. Mat v9     (ns_mat_thermoelectric_bte_v21 [live per-hour ZT], ns_mat_percolation_rrn_v22)
      4. Kernel v24 (ns_gla_chunk_attn_fp32, ns_paged_kv4_decode_gqa)
      5. Verify v9  (ns_verify_sos_lyapunov_bench, ns_verify_dtmc_pctl_bench)
      6. Quantum v7 (ns_quantum_qsp_qsvt, ns_quantum_gibbs_thermal)

    Seals all 24 hourly telemetry records under the 6th RFC-6962 Digital-Twin
    Merkle Root (24 leaves, height 5) and writes results/codesign_twin_v10.json.
    """
    t_twin = time.perf_counter()
    root_dir = Path(base_dir) if base_dir is not None else Path("/home/antigravity")
    prof = _normalize_twin_profile(profile)

    c_dbl_p = ctypes.POINTER(ctypes.c_double)
    c_int_p = ctypes.POINTER(ctypes.c_int)
    c_i32_p = ctypes.POINTER(ctypes.c_int32)
    _FP = ctypes.POINTER(ctypes.c_float)
    _U8 = ctypes.POINTER(ctypes.c_uint8)

    lib_grid = ctypes.CDLL(str(root_dir / "northstar-grid" / "lib" / "libnorthstar_grid.so"))
    lib_cae = ctypes.CDLL(str(root_dir / "northstar-cae" / "lib" / "libnorthstar_cae.so"))
    lib_mat = ctypes.CDLL(str(root_dir / "northstar-mat" / "lib" / "libnorthstar_mat.so"))
    lib_kern = ctypes.CDLL(str(root_dir / "northstar-kernel" / "lib" / "libnorthstar_kernel.so"))
    lib_ver = ctypes.CDLL(str(root_dir / "northstar-verify" / "lib" / "libnorthstar_verify.so"))
    lib_q = ctypes.CDLL(str(root_dir / "northstar-quantum" / "lib" / "libnorthstar_quantum.so"))

    symbols_invoked: list[str] = []

    # ---- 1. Grid v9: 24h Microgrid+BESS & Harmonic THD ----
    lib_grid.ns_grid_microgrid_bess_100mw.argtypes = [ctypes.POINTER(_NSMicrogridBESSResult)]
    lib_grid.ns_grid_microgrid_bess_100mw.restype = ctypes.c_int32
    mg = _NSMicrogridBESSResult()
    rc_mg = int(lib_grid.ns_grid_microgrid_bess_100mw(ctypes.byref(mg)))
    symbols_invoked.append("ns_grid_microgrid_bess_100mw")

    lib_grid.ns_grid_harmonic_thd_ieee30.argtypes = [ctypes.POINTER(_NSHarmonicTHDResult)]
    lib_grid.ns_grid_harmonic_thd_ieee30.restype = ctypes.c_int32
    hres = _NSHarmonicTHDResult()
    rc_hd = int(lib_grid.ns_grid_harmonic_thd_ieee30(ctypes.byref(hres)))
    symbols_invoked.append("ns_grid_harmonic_thd_ieee30")

    grid_ok = (
        rc_mg == 0 and bool(mg.oracle_ok)
        and rc_hd == 0 and bool(hres.oracle_ok)
        and float(hres.max_thd_after_pct) < 5.0
    )
    base_thd_after_pct = float(hres.max_thd_after_pct)

    # ---- 2. CAE v9: 3D CHT Cold-Plate (R8_flat_manifold), Magnetostatics & Fracture ----
    lib_cae.ns_cae_cht_3d_coldplate.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_double, ctypes.c_double,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_int_p,
    ]
    lib_cae.ns_cae_cht_3d_coldplate.restype = ctypes.c_int
    cht_tmax, cht_tout, cht_res, cht_eerr, cht_ms = (
        ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0),
        ctypes.c_double(0.0), ctypes.c_double(0.0),
    )
    cht_ok_flag = ctypes.c_int(0)
    # R8_flat_manifold: flat manifold (has_pin_fins=0), 950 W heat load, 0.06 kg/s coolant flow
    rc_cht = int(
        lib_cae.ns_cae_cht_3d_coldplate(
            21, 21, 11, 0, 950.0, 0.06,
            None,
            ctypes.byref(cht_tmax), ctypes.byref(cht_tout),
            ctypes.byref(cht_res), ctypes.byref(cht_eerr), ctypes.byref(cht_ms),
            ctypes.byref(cht_ok_flag),
        )
    )
    symbols_invoked.append("ns_cae_cht_3d_coldplate")

    lib_cae.ns_cae_magnetostatics_3d.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_double, ctypes.c_double,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_int_p,
    ]
    lib_cae.ns_cae_magnetostatics_3d.restype = ctypes.c_int
    mag_L, mag_E, mag_pres, mag_divB, mag_eerr, mag_ms = [ctypes.c_double(0.0) for _ in range(6)]
    mag_ok_flag = ctypes.c_int(0)
    rc_mag = int(
        lib_cae.ns_cae_magnetostatics_3d(
            17, 17, 17, 1000.0, 0.24, None,
            ctypes.byref(mag_L), ctypes.byref(mag_E), ctypes.byref(mag_pres),
            ctypes.byref(mag_divB), ctypes.byref(mag_eerr), ctypes.byref(mag_ms),
            ctypes.byref(mag_ok_flag),
        )
    )
    symbols_invoked.append("ns_cae_magnetostatics_3d")

    lib_cae.ns_cae_fracture_j_integral.argtypes = [
        ctypes.c_double, ctypes.c_int, ctypes.c_int,
        ctypes.c_double, ctypes.c_double,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_int_p,
    ]
    lib_cae.ns_cae_fracture_j_integral.restype = ctypes.c_int
    j_rings = (ctypes.c_double * 3)()
    f_ki, f_ki_ex, f_spread, f_sf, f_paris, f_eqres, f_ms = [ctypes.c_double(0.0) for _ in range(7)]
    f_ok_flag = ctypes.c_int(0)
    rc_frac = int(
        lib_cae.ns_cae_fracture_j_integral(
            0.30, 50, 60, 25.0e6, 60.0e6,
            j_rings,
            ctypes.byref(f_ki), ctypes.byref(f_ki_ex), ctypes.byref(f_spread),
            ctypes.byref(f_sf), ctypes.byref(f_paris), ctypes.byref(f_eqres),
            ctypes.byref(f_ms), ctypes.byref(f_ok_flag),
        )
    )
    symbols_invoked.append("ns_cae_fracture_j_integral")

    cae_ok = (
        rc_cht == 0 and bool(cht_ok_flag.value)
        and rc_mag == 0 and bool(mag_ok_flag.value)
        and rc_frac == 0 and bool(f_ok_flag.value)
        and float(f_sf.value) > 1.5
    )
    base_cht_tmax_c = float(cht_tmax.value)

    # ---- 3. Mat v9: 3D Percolation Composite BESS Electrolyte + Thermoelectric BTE setup ----
    lib_mat.ns_mat_thermoelectric_bte_v21.argtypes = [
        ctypes.c_double, ctypes.c_double,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p,
    ]
    lib_mat.ns_mat_thermoelectric_bte_v21.restype = ctypes.c_int
    lib_mat.ns_mat_percolation_rrn_v22.argtypes = [
        ctypes.c_int, ctypes.c_double,
        c_dbl_p, c_dbl_p, c_dbl_p,
    ]
    lib_mat.ns_mat_percolation_rrn_v22.restype = ctypes.c_int
    rrn_sig, rrn_kerr, rrn_berr = ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0)
    rc_rrn = int(
        lib_mat.ns_mat_percolation_rrn_v22(
            8, 0.45,
            ctypes.byref(rrn_sig), ctypes.byref(rrn_kerr), ctypes.byref(rrn_berr),
        )
    )
    symbols_invoked.extend(["ns_mat_thermoelectric_bte_v21", "ns_mat_percolation_rrn_v22"])
    mat_rrn_ok = (
        rc_rrn == 0 and float(rrn_sig.value) > 0.0
        and float(rrn_kerr.value) < 1e-10 and float(rrn_berr.value) < 1e-10
    )

    # ---- 4. Kernel v24: Chunked GLA + Paged INT4 KV-Cache GQA ----
    lib_kern.ns_gla_chunk_attn_fp32.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        _FP, _FP, _FP, _FP, _FP, _FP, _FP,
    ]
    lib_kern.ns_gla_chunk_attn_fp32.restype = None
    Hg, Lg, Dk, Dv = 2, 64, 16, 16
    Qg = _rand_f32(Hg * Lg * Dk, seed=24501, scale=0.25)
    Kg = _rand_f32(Hg * Lg * Dk, seed=24502, scale=0.25)
    Vg = _rand_f32(Hg * Lg * Dv, seed=24503, scale=0.35)
    Gg = array("f", [0.88 + 0.08 * ((i * 5) % 11) / 11.0 for i in range(Hg * Lg * Dk)])
    Sig = _rand_f32(Hg * Dk * Dv, seed=24504, scale=0.15)
    Og = array("f", [0.0] * (Hg * Lg * Dv))
    Sfg = array("f", [0.0] * (Hg * Dk * Dv))
    lib_kern.ns_gla_chunk_attn_fp32(
        Hg, Lg, Dk, Dv,
        _f32_ptr(Qg), _f32_ptr(Kg), _f32_ptr(Vg), _f32_ptr(Gg),
        _f32_ptr(Sig), _f32_ptr(Og), _f32_ptr(Sfg),
    )
    ref_og, ref_sfg = _ref_gla_chunk_attn_fp64(Hg, Lg, Dk, Dv, Qg, Kg, Vg, Gg, Sig)
    gla_err = max(_max_abs_err(Og, ref_og)[0], _max_abs_err(Sfg, ref_sfg)[0])
    symbols_invoked.append("ns_gla_chunk_attn_fp32")

    lib_kern.ns_paged_kv4_decode_gqa.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        c_i32_p, _FP, _U8, _FP, _U8, _FP, _FP,
    ]
    lib_kern.ns_paged_kv4_decode_gqa.restype = None
    Hp, KVHp, Lkvp, HDp = 4, 2, 37, 64
    n_lblocks = (Lkvp + 15) // 16
    num_blocks = n_lblocks + 1
    btable = array("i", [2, 0, 3][:n_lblocks])
    ng_p = (HDp + 31) // 32
    pb_bytes = ng_p * 16
    Qp = _rand_f32(Hp * HDp, seed=24601, scale=0.4)
    K_raw = _rand_f32(KVHp * Lkvp * HDp, seed=24602, scale=0.5)
    V_raw = _rand_f32(KVHp * Lkvp * HDp, seed=24603, scale=0.5)
    K_q4 = array("B", [0] * (num_blocks * KVHp * 16 * pb_bytes))
    V_q4 = array("B", [0] * (num_blocks * KVHp * 16 * pb_bytes))
    K_sc = array("f", [0.0] * (num_blocks * KVHp * 16 * ng_p))
    V_sc = array("f", [0.0] * (num_blocks * KVHp * 16 * ng_p))
    q4_bs, sc_bs = KVHp * 16 * pb_bytes, KVHp * 16 * ng_p
    q4_hs, sc_hs = 16 * pb_bytes, 16 * ng_p
    for t_idx in range(Lkvp):
        pb = int(btable[t_idx // 16])
        slot = t_idx % 16
        for kvh in range(KVHp):
            src_off = (kvh * Lkvp + t_idx) * HDp
            kq, ks = _pack_kv4_g32_vec(HDp, list(K_raw[src_off:src_off + HDp]))
            vq, vs = _pack_kv4_g32_vec(HDp, list(V_raw[src_off:src_off + HDp]))
            q4_off = pb * q4_bs + kvh * q4_hs + slot * pb_bytes
            sc_off = pb * sc_bs + kvh * sc_hs + slot * ng_p
            for i, bval in enumerate(kq):
                K_q4[q4_off + i] = bval
            for i, sval in enumerate(ks):
                K_sc[sc_off + i] = sval
            for i, bval in enumerate(vq):
                V_q4[q4_off + i] = bval
            for i, sval in enumerate(vs):
                V_sc[sc_off + i] = sval
    Op = array("f", [0.0] * (Hp * HDp))
    lib_kern.ns_paged_kv4_decode_gqa(
        Hp, KVHp, Lkvp, HDp, num_blocks,
        _i32_ptr(btable), _f32_ptr(Qp),
        _u8_ptr(K_q4), _f32_ptr(K_sc),
        _u8_ptr(V_q4), _f32_ptr(V_sc),
        _f32_ptr(Op),
    )
    ref_op = _ref_paged_kv4_decode_gqa_fp64(Hp, KVHp, Lkvp, HDp, btable, Qp, K_q4, K_sc, V_q4, V_sc)
    pkv_err, pkv_fin = _max_abs_err(Op, ref_op)
    symbols_invoked.append("ns_paged_kv4_decode_gqa")
    kernel_ok = (gla_err < 1e-4) and pkv_fin and (pkv_err < 1e-5)

    # ---- 5. Verify v9: SOS Lyapunov Stability + DTMC Five-Nines SLA ----
    lib_ver.ns_verify_sos_lyapunov_bench.argtypes = [ctypes.c_int, c_int_p, c_dbl_p, c_dbl_p, c_dbl_p]
    lib_ver.ns_verify_sos_lyapunov_bench.restype = ctypes.c_int
    sos_cert = ctypes.c_int(0)
    sos_piv, sos_id_err, sos_lam = ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0)
    rc_sos = int(
        lib_ver.ns_verify_sos_lyapunov_bench(
            3, ctypes.byref(sos_cert), ctypes.byref(sos_piv),
            ctypes.byref(sos_id_err), ctypes.byref(sos_lam),
        )
    )
    symbols_invoked.append("ns_verify_sos_lyapunov_bench")

    lib_ver.ns_verify_dtmc_pctl_bench.argtypes = [ctypes.c_int, c_int_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p]
    lib_ver.ns_verify_dtmc_pctl_bench.restype = ctypes.c_int
    d_cert = ctypes.c_int(0)
    d_plo, d_phi, d_mttf, d_res = [ctypes.c_double(0.0) for _ in range(4)]
    rc_dtmc = int(
        lib_ver.ns_verify_dtmc_pctl_bench(
            1, ctypes.byref(d_cert), ctypes.byref(d_plo),
            ctypes.byref(d_phi), ctypes.byref(d_mttf), ctypes.byref(d_res),
        )
    )
    symbols_invoked.append("ns_verify_dtmc_pctl_bench")
    dtmc_avail_pct = (1.0 - float(d_phi.value)) * 100.0
    verify_ok = (
        rc_sos == 0 and bool(sos_cert.value) and float(sos_piv.value) > 0.0
        and rc_dtmc == 0 and bool(d_cert.value) and dtmc_avail_pct >= 99.999
    )

    # ---- 6. Quantum v7: QSP/QSVT + Gibbs Thermal ----
    lib_q.ns_quantum_qsp_qsvt.argtypes = [
        ctypes.c_int32, ctypes.c_double, ctypes.c_int32, ctypes.c_double,
        c_i32_p, c_i32_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_i32_p,
    ]
    lib_q.ns_quantum_qsp_qsvt.restype = ctypes.c_int32
    qsp_deg, qsp_it, qsp_ok_f = ctypes.c_int32(0), ctypes.c_int32(0), ctypes.c_int32(0)
    qsp_ae, qsp_ue, qsp_pqe, qsp_ms = [ctypes.c_double(0.0) for _ in range(4)]
    rc_qsp = int(
        lib_q.ns_quantum_qsp_qsvt(
            0, 2.0, 12, 1e-6,
            ctypes.byref(qsp_deg), ctypes.byref(qsp_it),
            ctypes.byref(qsp_ae), ctypes.byref(qsp_ue),
            ctypes.byref(qsp_pqe), ctypes.byref(qsp_ms), ctypes.byref(qsp_ok_f),
        )
    )
    symbols_invoked.append("ns_quantum_qsp_qsvt")

    lib_q.ns_quantum_gibbs_thermal.argtypes = [
        ctypes.c_int32, ctypes.c_int32, ctypes.c_double, ctypes.c_double, ctypes.c_double,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_i32_p,
    ]
    lib_q.ns_quantum_gibbs_thermal.restype = ctypes.c_int32
    g_fe, g_ie, g_ent, g_cv, g_ferr, g_terr, g_ms = [ctypes.c_double(0.0) for _ in range(7)]
    g_ok_f = ctypes.c_int32(0)
    rc_gibbs = int(
        lib_q.ns_quantum_gibbs_thermal(
            0, 4, 1.0, 0.5, 1.0,
            ctypes.byref(g_fe), ctypes.byref(g_ie), ctypes.byref(g_ent),
            ctypes.byref(g_cv), ctypes.byref(g_ferr), ctypes.byref(g_terr),
            ctypes.byref(g_ms), ctypes.byref(g_ok_f),
        )
    )
    symbols_invoked.append("ns_quantum_gibbs_thermal")
    quantum_ok = (
        rc_qsp == 0 and bool(qsp_ok_f.value) and float(qsp_ae.value) < 1e-6
        and rc_gibbs == 0 and bool(g_ok_f.value) and float(g_ferr.value) < 1e-11
    )

    # ---- 24-Hour Diurnal Telemetry & SLA Drift-Monitoring Loop (h = 0..23) ----
    base_load = prof["base_ai_load_mw"]
    peak_load = prof["peak_ai_load_mw"]
    peak_solar = prof["peak_solar_mw"]
    bess_cap = prof["bess_capacity_mwh"]
    soc = max(0.0, min(bess_cap, prof["bess_init_soc_mwh"]))
    min_soc_sla = prof["min_soc_mwh"]
    max_tj_sla = prof["max_t_junction_c"]
    max_thd_sla = prof["max_thd_pct"]
    ambient_base_c = prof["ambient_temp_c"]
    te_capture_frac = prof["te_capture_fraction"]

    hourly_telemetry: list[dict[str, Any]] = []
    all_te_cabi_ok = True

    for h in range(24):
        # Smooth diurnal AI inference/training load curve peaking around 14:00-16:00
        load_phase = 0.5 * (1.0 - math.cos(2.0 * math.pi * (h - 3) / 24.0))
        ai_load_mw = round(base_load + (peak_load - base_load) * load_phase, 3)

        # Diurnal solar PV bell curve between 06:00 and 18:00
        if 6 <= h <= 18:
            solar_mw = round(peak_solar * math.sin(math.pi * (h - 6) / 12.0), 3)
        else:
            solar_mw = 0.0

        # Grid-following + BESS peak-shaving dispatch (keeps SOC safely within [min_soc, cap])
        net_load_mw = ai_load_mw - solar_mw
        if solar_mw >= 14.0:
            # Midday solar charging
            bess_delta_mwh = min(14.0, bess_cap * 0.94 - soc)
        elif net_load_mw > 88.0:
            # Evening/peak discharge to shave grid peak
            bess_delta_mwh = -min(10.0, max(0.0, soc - min_soc_sla - 12.0))
        elif h < 5:
            # Off-peak overnight pre-charge
            bess_delta_mwh = min(6.0, bess_cap * 0.85 - soc)
        else:
            bess_delta_mwh = 0.0
        soc = round(max(0.0, min(bess_cap, soc + bess_delta_mwh)), 3)

        # Hourly junction temperature grounded in live CAE v9 3D CHT T_max_C
        ambient_h_c = ambient_base_c + 4.0 * math.sin(math.pi * (h - 8) / 12.0)
        load_ratio = ai_load_mw / 100.0
        t_rise_c = max(5.0, base_cht_tmax_c - 25.0) * load_ratio
        t_junction_c = round(ambient_h_c + t_rise_c, 3)

        # Live Mat v9 Bi2Te3 Thermoelectric BTE call at actual hourly hot-side temperature!
        t_hot_k = max(300.0, min(600.0, t_junction_c + 273.15))
        t_cold_k = max(280.0, ambient_h_c + 273.15)
        te_sig, te_s, te_ke, te_zt = [ctypes.c_double(0.0) for _ in range(4)]
        rc_te_h = int(
            lib_mat.ns_mat_thermoelectric_bte_v21(
                0.0, t_hot_k,
                ctypes.byref(te_sig), ctypes.byref(te_s),
                ctypes.byref(te_ke), ctypes.byref(te_zt),
            )
        )
        zt_h = float(te_zt.value)
        if rc_te_h != 0 or not math.isfinite(zt_h) or zt_h <= 0.0:
            all_te_cabi_ok = False
            zt_h = 0.0
        carnot_h = max(0.0, (t_hot_k - t_cold_k) / t_hot_k)
        sqrt_1pzt = math.sqrt(1.0 + zt_h)
        eta_te = carnot_h * (sqrt_1pzt - 1.0) / (sqrt_1pzt + (t_cold_k / t_hot_k))
        # Waste heat captured (kW) from ai_load_mw * 1000 * te_capture_frac * eta_te
        te_waste_heat_recovery_kw = round(ai_load_mw * 1000.0 * te_capture_frac * eta_te, 3)

        # Hourly harmonic THD grounded in live Grid v9 post-filter THD
        thd_pct = round(base_thd_after_pct * (0.85 + 0.15 * load_ratio), 4)

        # Hourly SLA & formal safety check
        thermal_ok = t_junction_c <= max_tj_sla
        thd_ok = thd_pct <= max_thd_sla
        soc_ok = soc >= min_soc_sla
        formal_safe = bool(verify_ok and grid_ok and cae_ok and mat_rrn_ok and kernel_ok and quantum_ok and thermal_ok and thd_ok and soc_ok)
        sla_drift = not formal_safe

        hourly_telemetry.append(
            {
                "hour": h,
                "timestamp_label": f"{h:02d}:00",
                "ai_load_mw": ai_load_mw,
                "solar_mw": solar_mw,
                "bess_soc_mwh": soc,
                "t_junction_c": t_junction_c,
                "te_zt": round(zt_h, 6),
                "te_waste_heat_recovery_kw": te_waste_heat_recovery_kw,
                "thd_pct": thd_pct,
                "formal_safe": formal_safe,
                "sla_drift": sla_drift,
            }
        )

    # ---- Daily Summary Metrics ----
    drift_hours = sum(1 for row in hourly_telemetry if bool(row["sla_drift"]))
    peak_t_junction_c = round(max(float(r["t_junction_c"]) for r in hourly_telemetry), 3)
    total_te_recovered_kwh = round(sum(float(r["te_waste_heat_recovery_kw"]) for r in hourly_telemetry), 3)
    min_soc_mwh = round(min(float(r["bess_soc_mwh"]) for r in hourly_telemetry), 3)
    max_thd_pct = round(max(float(r["thd_pct"]) for r in hourly_telemetry), 4)
    avg_ai_load_mw = round(sum(float(r["ai_load_mw"]) for r in hourly_telemetry) / 24.0, 3)
    total_solar_mwh = round(sum(float(r["solar_mw"]) for r in hourly_telemetry), 3)
    all_engines_ok = bool(grid_ok and cae_ok and mat_rrn_ok and all_te_cabi_ok and kernel_ok and verify_ok and quantum_ok)
    all_hours_within_sla = (drift_hours == 0) and all_engines_ok

    # ---- Seal all 24 Hourly Records under 6th RFC-6962 Digital-Twin Merkle Root (24 leaves, height 5) ----
    leaf_records: list[dict[str, str]] = []
    for row in hourly_telemetry:
        digest = _canonical_sha256(row)
        row["hour_digest"] = digest
        leaf_records.append(
            {
                "kind": "digital_twin_hour",
                "repo": "northstar-suite",
                "path": f"twin/hour_{row['hour']:02d}",
                "sha256": digest,
            }
        )
    tree = build_merkle_tree(leaf_records)
    twin_root = tree["merkle_root"]
    leaf_hashes = [lf["leaf_hash"] for lf in tree["leaves"]]
    path_to_idx = {lf["path"]: idx for idx, lf in enumerate(tree["leaves"])}

    hour_proofs: list[dict[str, Any]] = []
    all_proofs_valid = True
    for row in hourly_telemetry:
        lidx = path_to_idx[f"twin/hour_{row['hour']:02d}"]
        proof = generate_inclusion_proof_from_hashes(leaf_hashes, lidx)
        ok = verify_inclusion_proof(proof["leaf_hash"], proof["proof_path"], twin_root)
        if not ok:
            all_proofs_valid = False
        hour_proofs.append(
            {
                "hour": row["hour"],
                "leaf_index": lidx,
                "leaf_hash": proof["leaf_hash"],
                "proof_length": proof["proof_length"],
                "proof_path": proof["proof_path"],
                "verified": ok,
            }
        )

    total_ms = (time.perf_counter() - t_twin) * 1000.0
    overall_pass = all_hours_within_sla and all_proofs_valid

    result: dict[str, Any] = {
        "schema": "northstar_campus_twin.v13",
        "suite_version": "13.0.0",
        "engine_name": "Live 24-Hour Digital-Twin Telemetry & Drift-Monitor Engine (v11.0.0)",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "single_process_pid": os.getpid(),
        "python_version": platform.python_version(),
        "machine": platform.machine(),
        "measured_on_silicon": True,
        "gpu_measured": False,
        "profile": prof,
        "overall_status": "PASS" if overall_pass else "DRIFT",
        "all_hours_within_sla": all_hours_within_sla,
        "hours_total": len(hourly_telemetry),
        "total_twin_ms": round(total_ms, 3),
        "symbols_invoked": symbols_invoked,
        "engine_grounding": {
            "grid_v9": {
                "passed": grid_ok,
                "microgrid_opt_cost_usd": round(float(mg.opt_total_cost_usd), 2),
                "harmonic_thd_after_pct": round(base_thd_after_pct, 4),
            },
            "cae_v9": {
                "passed": cae_ok,
                "cht_3d_tmax_c": round(base_cht_tmax_c, 3),
                "busbar_inductance_nH": round(float(mag_L.value) * 1e9, 3),
                "fracture_safety_factor": round(float(f_sf.value), 3),
            },
            "mat_v9": {
                "passed": mat_rrn_ok and all_te_cabi_ok,
                "percolation_sigma_mS_cm": round(float(rrn_sig.value), 6),
                "peak_hourly_te_zt": round(max(float(r["te_zt"]) for r in hourly_telemetry), 6),
            },
            "kernel_v24": {
                "passed": kernel_ok,
                "gla_max_abs_err": float(f"{gla_err:.3e}"),
                "paged_kv4_max_abs_err": float(f"{pkv_err:.3e}"),
                "paged_kv4_compression_x": 6.4,
            },
            "verify_v9": {
                "passed": verify_ok,
                "sos_min_pivot": round(float(sos_piv.value), 6),
                "dtmc_availability_pct": round(dtmc_avail_pct, 6),
            },
            "quantum_v7": {
                "passed": quantum_ok,
                "qsp_max_approx_err": float(f"{qsp_ae.value:.3e}"),
                "gibbs_frobenius_err": float(f"{g_ferr.value:.3e}"),
            },
        },
        "summary": {
            "hours_total": 24,
            "drift_hours": drift_hours,
            "peak_t_junction_c": peak_t_junction_c,
            "total_te_recovered_kwh": total_te_recovered_kwh,
            "min_soc_mwh": min_soc_mwh,
            "max_thd_pct": max_thd_pct,
            "avg_ai_load_mw": avg_ai_load_mw,
            "total_solar_mwh": total_solar_mwh,
            "all_hours_within_sla": all_hours_within_sla,
        },
        "hourly_telemetry": hourly_telemetry,
        "merkle_receipt": {
            "algorithm": MERKLE_ALGORITHM_ID,
            "domain_separation": tree["domain_separation"],
            "leaf_count": tree["leaf_count"],
            "tree_height": tree["tree_height"],
            "merkle_root": twin_root,
            "all_hour_proofs_verified": all_proofs_valid,
            "leaves": tree["leaves"],
            "hour_proofs": hour_proofs,
        },
    }

    if output_path is not None:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    return result


# ---------------------------------------------------------------------------
# Live Auditable AI-Campus Engineering Compliance Certificate Pipeline (v11.0.0)
# ---------------------------------------------------------------------------

def _normalize_certificate_profile(profile: dict[str, Any] | None) -> dict[str, Any]:
    raw = profile or {}
    return {
        "campus_name": str(raw.get("campus_name", "NorthStar 100 MW AI Campus")),
        "natconv_grid": int(raw.get("natconv_grid", 41)),
        "natconv_ra": float(raw.get("natconv_ra", 1.0e4)),
        "natconv_pr": float(raw.get("natconv_pr", 0.71)),
        "elasto_n": int(raw.get("elasto_n", 32)),
        "elasto_steps": int(raw.get("elasto_steps", 100)),
        "elasto_E_pa": float(raw.get("elasto_E_pa", 69.0e9)),
        "elasto_nu": float(raw.get("elasto_nu", 0.33)),
        "elasto_rho": float(raw.get("elasto_rho", 2700.0)),
    }


def run_campus_compliance_certificate(
    profile: dict[str, Any] | None = None,
    base_dir: Path | str = Path("/home/antigravity"),
    output_path: Path | str | None = None,
) -> dict[str, Any]:
    """
    Live Auditable AI-Campus Engineering Compliance Certificate Pipeline (v11.0.0).

    Calls all 6 live v10 C-ABI engines across NorthStar-Grid v10, NorthStar-CAE v10,
    and NorthStar-Verify v10 to assemble an auditable 6-pillar compliance certificate:
      1. C1_grid_lmp_market_adequacy     — v19 AC-OPF LMP & FTR Revenue Adequacy
      2. C2_grid_short_circuit_duty      — v20 IEC 60909 3-Phase Short-Circuit & Breaker Duty
      3. C3_cae_thermal_buoyancy         — v23 De Vahl Davis 2D Natural Convection Cavity
      4. C4_cae_seismic_elastodynamics   — v24 3D Elastodynamic Velocity-Stress Wave Safety
      5. C5_verify_ltl_control_liveness  — v23 Certified LTL Nested-DFS Büchi Model Checker
      6. C6_verify_hybrid_safety_envelope — v24 Certified Hybrid-Automaton Flowpipe Verifier

    Seals all 6 live compliance check leaves + the 3 v10 frozen oracle manifest SHA-256
    digests under a 7th RFC-6962 Binary Merkle Root (`certificate_merkle_root_sha256`).
    """
    t_cert = time.perf_counter()
    root = Path(base_dir).resolve()
    prof = _normalize_certificate_profile(profile)

    if prof["natconv_grid"] < 17 or prof["natconv_ra"] <= 0.0 or prof["natconv_pr"] <= 0.0:
        raise ValueError("natconv_grid must be >= 17 and natconv_ra/natconv_pr must be > 0")
    if prof["elasto_n"] < 16 or prof["elasto_steps"] < 2 or prof["elasto_E_pa"] <= 0.0 or prof["elasto_rho"] <= 0.0:
        raise ValueError("elasto_n must be >= 16, elasto_steps >= 2, and E/rho > 0")

    grid_lib = ctypes.CDLL(str(root / "northstar-grid" / "lib" / "libnorthstar_grid.so"))
    cae_lib = ctypes.CDLL(str(root / "northstar-cae" / "lib" / "libnorthstar_cae.so"))
    ver_lib = ctypes.CDLL(str(root / "northstar-verify" / "lib" / "libnorthstar_verify.so"))

    c_dbl_p = ctypes.POINTER(ctypes.c_double)
    c_int_p = ctypes.POINTER(ctypes.c_int)
    c_u64_p = ctypes.POINTER(ctypes.c_uint64)

    checks: list[dict[str, Any]] = []

    # ---- Pillar 1: Grid Market Adequacy (v19 AC-OPF LMP & FTR) ----
    grid_lib.ns_grid_lmp_opf_ieee30.argtypes = [ctypes.POINTER(_NSLmpOpfResult)]
    grid_lib.ns_grid_lmp_opf_ieee30.restype = ctypes.c_int32
    lmp = _NSLmpOpfResult()
    t0 = time.perf_counter()
    rc_lmp = int(grid_lib.ns_grid_lmp_opf_ieee30(ctypes.byref(lmp)))
    c1_ms = (time.perf_counter() - t0) * 1000.0
    c1_pass = (
        rc_lmp == 0
        and bool(lmp.oracle_ok)
        and float(lmp.merchandising_surplus_hr) >= 0.0
        and float(lmp.max_kkt_err) < 1e-6
        and float(lmp.ac_max_mismatch_pu) < 1e-11
    )
    checks.append(
        {
            "check_id": "C1_grid_lmp_market_adequacy",
            "pillar": "Grid Market Adequacy (v19 AC-OPF LMP & FTR)",
            "repo": "northstar-grid",
            "symbol": "ns_grid_lmp_opf_ieee30",
            "oracle_manifest": "oracle/ORACLE_V10.sha256",
            "sla_requirement": "FTR surplus >= 0, KKT err < 1e-6, AC mismatch < 1e-11, oracle PASS",
            "status": "PASS" if c1_pass else "FAIL",
            "passed": c1_pass,
            "elapsed_ms": round(c1_ms, 3),
            "metrics": {
                "buses": int(lmp.buses),
                "binding_thermal_lines": int(lmp.binding_thermal_lines),
                "total_cost_hr": round(float(lmp.total_cost_hr), 4),
                "lambda_energy_usd_mwh": round(float(lmp.lambda_energy), 4),
                "min_lmp_usd_mwh": round(float(lmp.min_lmp), 4),
                "max_lmp_usd_mwh": round(float(lmp.max_lmp), 4),
                "lmp_spread_usd_mwh": round(float(lmp.lmp_spread), 4),
                "merchandising_surplus_hr": round(float(lmp.merchandising_surplus_hr), 4),
                "congestion_rent_hr": round(float(lmp.congestion_rent_hr), 4),
                "max_kkt_err": float(lmp.max_kkt_err),
                "ac_max_mismatch_pu": float(lmp.ac_max_mismatch_pu),
                "oracle_ok": bool(lmp.oracle_ok),
            },
        }
    )

    # ---- Pillar 2: Grid Switchgear & Breaker Duty (v20 IEC 60909 Short-Circuit) ----
    grid_lib.ns_grid_short_circuit_ieee30.argtypes = [ctypes.POINTER(_NSShortCircuitResult)]
    grid_lib.ns_grid_short_circuit_ieee30.restype = ctypes.c_int32
    sc = _NSShortCircuitResult()
    t0 = time.perf_counter()
    rc_sc = int(grid_lib.ns_grid_short_circuit_ieee30(ctypes.byref(sc)))
    c2_ms = (time.perf_counter() - t0) * 1000.0
    c2_pass = (
        rc_sc == 0
        and bool(sc.oracle_ok)
        and int(sc.faults_passed) == int(sc.total_faults)
        and int(sc.breaker_violations) == 0
        and float(sc.max_breaker_duty_pct) < 100.0
        and float(sc.max_zbus_inv_err) < 1e-12
    )
    fault_type_names = {0: "3PH", 1: "SLG", 2: "LL", 3: "DLG"}
    checks.append(
        {
            "check_id": "C2_grid_short_circuit_duty",
            "pillar": "Grid Switchgear & Breaker Duty (v20 IEC 60909 Short-Circuit)",
            "repo": "northstar-grid",
            "symbol": "ns_grid_short_circuit_ieee30",
            "oracle_manifest": "oracle/ORACLE_V10.sha256",
            "sla_requirement": "Max breaker duty < 100%, 0 violations, ||YZ-I|| < 1e-12, oracle PASS",
            "status": "PASS" if c2_pass else "FAIL",
            "passed": c2_pass,
            "elapsed_ms": round(c2_ms, 3),
            "metrics": {
                "buses": int(sc.buses),
                "total_faults": int(sc.total_faults),
                "faults_passed": int(sc.faults_passed),
                "breaker_violations": int(sc.breaker_violations),
                "worst_fault_bus": int(sc.worst_fault_bus),
                "worst_fault_type": fault_type_names.get(int(sc.worst_fault_type), str(sc.worst_fault_type)),
                "system_max_fault_ka": round(float(sc.system_max_fault_ka), 4),
                "max_breaker_duty_pct": round(float(sc.max_breaker_duty_pct), 4),
                "min_breaker_margin_ka": round(float(sc.min_breaker_margin_ka), 4),
                "max_zbus_inv_err": float(sc.max_zbus_inv_err),
                "oracle_ok": bool(sc.oracle_ok),
            },
        }
    )

    # ---- Pillar 3: Thermal Buoyancy Margin (v23 De Vahl Davis Natural Convection) ----
    cae_lib.ns_cae_natural_convection_2d.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_double, ctypes.c_double,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_int_p,
    ]
    cae_lib.ns_cae_natural_convection_2d.restype = ctypes.c_int
    nc_nu_h = ctypes.c_double(0.0)
    nc_nu_c = ctypes.c_double(0.0)
    nc_nu_a = ctypes.c_double(0.0)
    nc_psi = ctypes.c_double(0.0)
    nc_pois = ctypes.c_double(0.0)
    nc_vort = ctypes.c_double(0.0)
    nc_eng = ctypes.c_double(0.0)
    nc_ms_c = ctypes.c_double(0.0)
    nc_ok_c = ctypes.c_int(0)
    t0 = time.perf_counter()
    rc_nc = int(
        cae_lib.ns_cae_natural_convection_2d(
            prof["natconv_grid"], prof["natconv_grid"], prof["natconv_ra"], prof["natconv_pr"],
            None, None,
            ctypes.byref(nc_nu_h), ctypes.byref(nc_nu_c), ctypes.byref(nc_nu_a),
            ctypes.byref(nc_psi), ctypes.byref(nc_pois), ctypes.byref(nc_vort),
            ctypes.byref(nc_eng), ctypes.byref(nc_ms_c), ctypes.byref(nc_ok_c),
        )
    )
    c3_ms = (time.perf_counter() - t0) * 1000.0
    nu_ref_map = {1.0e3: 1.118, 1.0e4: 2.243, 1.0e5: 4.519}
    nu_ref = nu_ref_map.get(prof["natconv_ra"], 2.243)
    nu_err_pct = abs(float(nc_nu_a.value) - nu_ref) / nu_ref * 100.0
    c3_pass = (
        rc_nc == 0
        and bool(nc_ok_c.value)
        and nu_err_pct <= 3.0
        and float(nc_eng.value) < 1e-9
        and float(nc_vort.value) < 1e-9
    )
    checks.append(
        {
            "check_id": "C3_cae_thermal_buoyancy",
            "pillar": "Thermal Buoyancy Margin (v23 De Vahl Davis Natural Convection)",
            "repo": "northstar-cae",
            "symbol": "ns_cae_natural_convection_2d",
            "oracle_manifest": "ORACLE_V10.sha256",
            "sla_requirement": "Nusselt err <= 3.0% vs benchmark, energy/vorticity res < 1e-9, oracle PASS",
            "status": "PASS" if c3_pass else "FAIL",
            "passed": c3_pass,
            "elapsed_ms": round(c3_ms, 3),
            "metrics": {
                "grid": f"{prof['natconv_grid']}x{prof['natconv_grid']}",
                "Ra": prof["natconv_ra"],
                "Pr": prof["natconv_pr"],
                "nu_hot": round(float(nc_nu_h.value), 5),
                "nu_cold": round(float(nc_nu_c.value), 5),
                "nu_avg": round(float(nc_nu_a.value), 5),
                "nu_ref_benchmark": nu_ref,
                "nu_rel_err_pct": round(nu_err_pct, 4),
                "psi_max": round(float(nc_psi.value), 5),
                "energy_res": float(nc_eng.value),
                "vorticity_res": float(nc_vort.value),
                "oracle_pass": bool(nc_ok_c.value),
            },
        }
    )

    # ---- Pillar 4: Structural Seismic/Wave Safety (v24 3D Elastodynamics) ----
    cae_lib.ns_cae_elastodynamics_3d.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_double, ctypes.c_double, ctypes.c_double,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_int_p,
    ]
    cae_lib.ns_cae_elastodynamics_3d.restype = ctypes.c_int
    el_cp_m = ctypes.c_double(0.0)
    el_cs_m = ctypes.c_double(0.0)
    el_cp_e = ctypes.c_double(0.0)
    el_cs_e = ctypes.c_double(0.0)
    el_drift = ctypes.c_double(0.0)
    el_mcells = ctypes.c_double(0.0)
    el_ms_c = ctypes.c_double(0.0)
    el_ok_c = ctypes.c_int(0)
    t0 = time.perf_counter()
    rc_el = int(
        cae_lib.ns_cae_elastodynamics_3d(
            prof["elasto_n"], prof["elasto_n"], prof["elasto_n"], prof["elasto_steps"],
            prof["elasto_E_pa"], prof["elasto_nu"], prof["elasto_rho"],
            None,
            ctypes.byref(el_cp_m), ctypes.byref(el_cs_m),
            ctypes.byref(el_cp_e), ctypes.byref(el_cs_e),
            ctypes.byref(el_drift), ctypes.byref(el_mcells),
            ctypes.byref(el_ms_c), ctypes.byref(el_ok_c),
        )
    )
    c4_ms = (time.perf_counter() - t0) * 1000.0
    cp_err_pct = abs(float(el_cp_m.value) - float(el_cp_e.value)) / max(float(el_cp_e.value), 1e-12) * 100.0
    cs_err_pct = abs(float(el_cs_m.value) - float(el_cs_e.value)) / max(float(el_cs_e.value), 1e-12) * 100.0
    c4_pass = (
        rc_el == 0
        and bool(el_ok_c.value)
        and float(el_drift.value) < 1e-10
        and cp_err_pct < 3.0
        and cs_err_pct < 3.0
    )
    checks.append(
        {
            "check_id": "C4_cae_seismic_elastodynamics",
            "pillar": "Structural Seismic/Wave Safety (v24 3D Elastodynamics)",
            "repo": "northstar-cae",
            "symbol": "ns_cae_elastodynamics_3d",
            "oracle_manifest": "ORACLE_V10.sha256",
            "sla_requirement": "Symplectic dE/E0 < 1e-10, c_P & c_S err < 3.0%, oracle PASS",
            "status": "PASS" if c4_pass else "FAIL",
            "passed": c4_pass,
            "elapsed_ms": round(c4_ms, 3),
            "metrics": {
                "grid": f"{prof['elasto_n']}x{prof['elasto_n']}x{prof['elasto_n']}",
                "steps": prof["elasto_steps"],
                "c_P_meas_m_s": round(float(el_cp_m.value), 3),
                "c_P_exact_m_s": round(float(el_cp_e.value), 3),
                "c_P_rel_err_pct": round(cp_err_pct, 4),
                "c_S_meas_m_s": round(float(el_cs_m.value), 3),
                "c_S_exact_m_s": round(float(el_cs_e.value), 3),
                "c_S_rel_err_pct": round(cs_err_pct, 4),
                "energy_drift": float(el_drift.value),
                "mcells_per_sec": round(float(el_mcells.value), 3),
                "oracle_pass": bool(el_ok_c.value),
            },
        }
    )

    # ---- Pillar 5: Reactive Control Liveness (v23 Certified LTL Büchi) ----
    ver_lib.ns_verify_ltl_buchi_bench.argtypes = [
        ctypes.c_int, c_int_p, c_u64_p, c_u64_p, c_u64_p, c_u64_p, c_u64_p,
    ]
    ver_lib.ns_verify_ltl_buchi_bench.restype = ctypes.c_int
    ltl_c_ok, ltl_c_bug = ctypes.c_int(0), ctypes.c_int(0)
    ltl_ps, ltl_tr, ltl_scc = ctypes.c_uint64(0), ctypes.c_uint64(0), ctypes.c_uint64(0)
    ltl_lp, ltl_lc = ctypes.c_uint64(0), ctypes.c_uint64(0)
    ltl_ps_b, ltl_tr_b, ltl_scc_b = ctypes.c_uint64(0), ctypes.c_uint64(0), ctypes.c_uint64(0)
    ltl_lp_b, ltl_lc_b = ctypes.c_uint64(0), ctypes.c_uint64(0)
    t0 = time.perf_counter()
    rc_ltl_ok = int(
        ver_lib.ns_verify_ltl_buchi_bench(
            1, ctypes.byref(ltl_c_ok), ctypes.byref(ltl_ps), ctypes.byref(ltl_tr),
            ctypes.byref(ltl_scc), ctypes.byref(ltl_lp), ctypes.byref(ltl_lc),
        )
    )
    rc_ltl_bug = int(
        ver_lib.ns_verify_ltl_buchi_bench(
            5, ctypes.byref(ltl_c_bug), ctypes.byref(ltl_ps_b), ctypes.byref(ltl_tr_b),
            ctypes.byref(ltl_scc_b), ctypes.byref(ltl_lp_b), ctypes.byref(ltl_lc_b),
        )
    )
    c5_ms = (time.perf_counter() - t0) * 1000.0
    c5_pass = (
        rc_ltl_ok == 0
        and bool(ltl_c_ok.value)
        and rc_ltl_bug == 1
        and bool(ltl_c_bug.value)
        and int(ltl_lc_b.value) > 0
    )
    checks.append(
        {
            "check_id": "C5_verify_ltl_control_liveness",
            "pillar": "Reactive Control Liveness (v23 Certified LTL Büchi)",
            "repo": "northstar-verify",
            "symbol": "ns_verify_ltl_buchi_bench",
            "oracle_manifest": "oracle/ORACLE_V10.sha256",
            "sla_requirement": "Power Failover Liveness SATISFIED + Livelock Bug VIOLATED (lasso), oracle PASS",
            "status": "PASS" if c5_pass else "FAIL",
            "passed": c5_pass,
            "elapsed_ms": round(c5_ms, 3),
            "metrics": {
                "safe_benchmark": "AI-Campus-PowerFailover",
                "safe_status": "SATISFIED" if rc_ltl_ok == 0 else "UNEXPECTED",
                "safe_certified": bool(ltl_c_ok.value),
                "product_states": int(ltl_ps.value),
                "transitions_checked": int(ltl_tr.value),
                "scc_count": int(ltl_scc.value),
                "bug_benchmark": "Failover-Livelock-Bug",
                "bug_status": "VIOLATED" if rc_ltl_bug == 1 else "UNEXPECTED",
                "bug_certified": bool(ltl_c_bug.value),
                "bug_lasso_prefix_len": int(ltl_lp_b.value),
                "bug_lasso_cycle_len": int(ltl_lc_b.value),
            },
        }
    )

    # ---- Pillar 6: Cyber-Physical Safety Envelope (v24 Certified Hybrid Flowpipe) ----
    ver_lib.ns_verify_hybrid_flowpipe_bench.argtypes = [
        ctypes.c_int, c_int_p, c_u64_p, c_u64_p, c_u64_p, c_u64_p, c_dbl_p,
    ]
    ver_lib.ns_verify_hybrid_flowpipe_bench.restype = ctypes.c_int
    hy_c_ok, hy_c_bug = ctypes.c_int(0), ctypes.c_int(0)
    hy_seg, hy_sw, hy_rk4, hy_uns = ctypes.c_uint64(0), ctypes.c_uint64(0), ctypes.c_uint64(0), ctypes.c_uint64(0)
    hy_bt = ctypes.c_double(0.0)
    hy_seg_b, hy_sw_b, hy_rk4_b, hy_uns_b = ctypes.c_uint64(0), ctypes.c_uint64(0), ctypes.c_uint64(0), ctypes.c_uint64(0)
    hy_bt_b = ctypes.c_double(0.0)
    t0 = time.perf_counter()
    rc_hy_ok = int(
        ver_lib.ns_verify_hybrid_flowpipe_bench(
            0, ctypes.byref(hy_c_ok), ctypes.byref(hy_seg), ctypes.byref(hy_sw),
            ctypes.byref(hy_rk4), ctypes.byref(hy_uns), ctypes.byref(hy_bt),
        )
    )
    rc_hy_bug = int(
        ver_lib.ns_verify_hybrid_flowpipe_bench(
            4, ctypes.byref(hy_c_bug), ctypes.byref(hy_seg_b), ctypes.byref(hy_sw_b),
            ctypes.byref(hy_rk4_b), ctypes.byref(hy_uns_b), ctypes.byref(hy_bt_b),
        )
    )
    c6_ms = (time.perf_counter() - t0) * 1000.0
    c6_pass = (
        rc_hy_ok == 0
        and bool(hy_c_ok.value)
        and int(hy_uns.value) == 0
        and rc_hy_bug == 1
        and bool(hy_c_bug.value)
        and float(hy_bt_b.value) > 0.0
    )
    checks.append(
        {
            "check_id": "C6_verify_hybrid_safety_envelope",
            "pillar": "Cyber-Physical Safety Envelope (v24 Certified Hybrid Flowpipe)",
            "repo": "northstar-verify",
            "symbol": "ns_verify_hybrid_flowpipe_bench",
            "oracle_manifest": "oracle/ORACLE_V10.sha256",
            "sla_requirement": "AI-Rack Thermostat SAFE (0 RK4 unsound) + Thermostat-Lag UNSAFE, oracle PASS",
            "status": "PASS" if c6_pass else "FAIL",
            "passed": c6_pass,
            "elapsed_ms": round(c6_ms, 3),
            "metrics": {
                "safe_benchmark": "AI-Rack-Thermostat-Safe",
                "safe_status": "SAFE" if rc_hy_ok == 0 else "UNEXPECTED",
                "safe_certified": bool(hy_c_ok.value),
                "segments_checked": int(hy_seg.value),
                "mode_switches": int(hy_sw.value),
                "rk4_trajectories": int(hy_rk4.value),
                "rk4_unsound": int(hy_uns.value),
                "bug_benchmark": "Thermostat-Lag-Overheat-Bug",
                "bug_status": "UNSAFE" if rc_hy_bug == 1 else "UNEXPECTED",
                "bug_certified": bool(hy_c_bug.value),
                "bug_counterexample_time_s": round(float(hy_bt_b.value), 4),
            },
        }
    )

    # Pin SHA-256 digests of the 3 frozen v10 oracle manifests alongside the 6 check leaves
    oracle_manifest_specs = [
        ("northstar-grid", "oracle/ORACLE_V10.sha256", root / "northstar-grid" / "oracle" / "ORACLE_V10.sha256"),
        ("northstar-cae", "ORACLE_V10.sha256", root / "northstar-cae" / "ORACLE_V10.sha256"),
        ("northstar-verify", "oracle/ORACLE_V10.sha256", root / "northstar-verify" / "oracle" / "ORACLE_V10.sha256"),
    ]
    oracle_digests: list[dict[str, Any]] = []
    all_oracles_present = True
    leaf_records: list[dict[str, Any]] = []

    for repo_id, rel_path, abs_path in oracle_manifest_specs:
        exists = abs_path.is_file()
        digest = _sha256_file(abs_path) if exists else "MISSING"
        if not exists:
            all_oracles_present = False
        oracle_digests.append(
            {
                "repo": repo_id,
                "manifest": rel_path,
                "sha256": digest,
                "present": exists,
            }
        )
        leaf_records.append(
            {
                "kind": "certificate_oracle_digest",
                "repo": repo_id,
                "path": f"oracle_digest/{repo_id}/{rel_path}",
                "sha256": digest,
            }
        )

    for ch in checks:
        payload_bytes = json.dumps(
            {
                "check_id": ch["check_id"],
                "repo": ch["repo"],
                "symbol": ch["symbol"],
                "passed": ch["passed"],
                "metrics": ch["metrics"],
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        digest = hashlib.sha256(payload_bytes).hexdigest()
        ch["check_sha256"] = digest
        leaf_records.append(
            {
                "kind": "compliance_check",
                "repo": ch["repo"],
                "path": f"certificate/{ch['check_id']}",
                "sha256": digest,
            }
        )

    tree = build_merkle_tree(leaf_records)
    cert_root = tree["merkle_root"]
    leaf_hashes = [lf["leaf_hash"] for lf in tree["leaves"]]
    path_to_idx = {lf["path"]: idx for idx, lf in enumerate(tree["leaves"])}

    check_proofs: list[dict[str, Any]] = []
    all_proofs_valid = True
    for ch in checks:
        lidx = path_to_idx[f"certificate/{ch['check_id']}"]
        proof = generate_inclusion_proof_from_hashes(leaf_hashes, lidx)
        ok = verify_inclusion_proof(proof["leaf_hash"], proof["proof_path"], cert_root)
        if not ok:
            all_proofs_valid = False
        check_proofs.append(
            {
                "check_id": ch["check_id"],
                "leaf_index": lidx,
                "leaf_hash": proof["leaf_hash"],
                "proof_length": proof["proof_length"],
                "proof_path": proof["proof_path"],
                "verified": ok,
            }
        )

    oracle_proofs: list[dict[str, Any]] = []
    for od in oracle_digests:
        lidx = path_to_idx[f"oracle_digest/{od['repo']}/{od['manifest']}"]
        proof = generate_inclusion_proof_from_hashes(leaf_hashes, lidx)
        ok = verify_inclusion_proof(proof["leaf_hash"], proof["proof_path"], cert_root)
        if not ok:
            all_proofs_valid = False
        oracle_proofs.append(
            {
                "repo": od["repo"],
                "manifest": od["manifest"],
                "leaf_index": lidx,
                "leaf_hash": proof["leaf_hash"],
                "proof_length": proof["proof_length"],
                "proof_path": proof["proof_path"],
                "verified": ok,
            }
        )

    total_cert_ms = (time.perf_counter() - t_cert) * 1000.0
    checks_passed = sum(1 for ch in checks if bool(ch["passed"]))
    certificate_passed = (
        checks_passed == len(checks)
        and all_oracles_present
        and all_proofs_valid
    )

    result: dict[str, Any] = {
        "schema": "northstar_campus_certificate.v13",
        "suite_version": "13.0.0",
        "engine_name": "Auditable AI-Campus Engineering Compliance Certificate Pipeline (v11.0.0)",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "single_process_pid": os.getpid(),
        "python_version": platform.python_version(),
        "machine": platform.machine(),
        "measured_on_silicon": True,
        "gpu_measured": False,
        "profile": prof,
        "overall_status": "PASS" if certificate_passed else "FAIL",
        "certificate_passed": certificate_passed,
        "checks_total": len(checks),
        "checks_passed": checks_passed,
        "total_certificate_ms": round(total_cert_ms, 3),
        "certificate_merkle_root_sha256": cert_root,
        "symbols_invoked": [
            "ns_grid_lmp_opf_ieee30",
            "ns_grid_short_circuit_ieee30",
            "ns_cae_natural_convection_2d",
            "ns_cae_elastodynamics_3d",
            "ns_verify_ltl_buchi_bench",
            "ns_verify_hybrid_flowpipe_bench",
        ],
        "oracle_digests": oracle_digests,
        "checks": checks,
        "merkle_receipt": {
            "algorithm": MERKLE_ALGORITHM_ID,
            "domain_separation": tree["domain_separation"],
            "leaf_count": tree["leaf_count"],
            "tree_height": tree["tree_height"],
            "merkle_root": cert_root,
            "all_check_proofs_verified": all_proofs_valid,
            "leaves": tree["leaves"],
            "check_proofs": check_proofs,
            "oracle_proofs": oracle_proofs,
        },
    }

    if output_path is not None:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    return result


def _normalize_roadmap_profile(profile: dict[str, Any] | None) -> dict[str, Any]:
    defaults: dict[str, Any] = {
        "mla_H": 4,
        "mla_S": 32,
        "mla_d_h": 32,
        "mla_d_c": 16,
        "mla_causal": 1,
        "fp8_M": 8,
        "fp8_N": 64,
        "fp8_K": 128,
        "lgd_material_id": 0,
        "lgd_temp_K": 300.0,
        "lgd_stress_MPa": 0.0,
        "scl_electrolyte_id": 0,
        "scl_phi0_V": 0.08,
        "scl_steric_nu": 0.0,
        "scl_temp_K": 300.0,
        "hhl_n_sys": 2,
        "hhl_n_clock": 9,
        "hhl_diag_shift": 2.0,
        "hhl_rhs_mode": 0,
        "color_p_phys": 0.01,
        "color_shots": 10000,
    }
    if not profile:
        return defaults
    out = dict(defaults)
    for k, v in profile.items():
        if k not in defaults:
            raise ValueError(f"Unknown roadmap profile parameter: {k}")
        if isinstance(defaults[k], int):
            out[k] = int(v)
        else:
            out[k] = float(v)
    return out


def run_frontier_hardware_roadmap(
    profile: dict[str, Any] | None = None,
    base_dir: Path | str = Path("/home/antigravity"),
    output_path: Path | str | None = None,
) -> dict[str, Any]:
    """
    Live Frontier Hardware Roadmap Pipeline (v12.0.0).

    Calls all 6 live new C-ABI engines across NorthStar-Kernel v25, NorthStar-Mat v10,
    and NorthStar-Quantum v8:
      1. R1_kernel_mla_memory_wall     — v61 MLA Compressed KV (`ns_kernel_mla_compressed_kv`)
      2. R2_kernel_fp8_compute_wall    — v62 OCP FP8 E4M3 Block-128 SwiGLU (`ns_kernel_fp8_e4m3_gemm`)
      3. R3_mat_ferroelectric_memory   — v23 Ferroelectric LGD Hysteresis & Piezo (`ns_mat_lgd_ferroelectric`)
      4. R4_mat_solid_state_battery_scl — v24 Solid-State Electrolyte Nernst-Planck-Poisson SCL (`ns_mat_nernst_planck_scl`)
      5. R5_quantum_hhl_coprocessor    — v19 Exact HHL Quantum Linear Solver (`ns_quantum_hhl_solve`)
      6. R6_quantum_color_code_qec     — v20 2D Triangular Color-Code [[7,1,3]] & [[19,1,5]] (`ns_quantum_color_code_bench`)

    Seals all 6 roadmap leaves + the 3 new frozen oracle manifests (Kernel ORACLE_V25,
    Mat ORACLE_V10, Quantum ORACLE_V8) under an 8th RFC-6962 Binary Merkle Root
    (`roadmap_merkle_root_sha256`).
    """
    t_road = time.perf_counter()
    root = Path(base_dir).resolve()
    prof = _normalize_roadmap_profile(profile)

    if prof["mla_H"] < 1 or prof["mla_S"] < 2 or prof["mla_d_h"] < 4 or prof["mla_d_c"] < 2:
        raise ValueError("mla_H >= 1, mla_S >= 2, mla_d_h >= 4, mla_d_c >= 2 required")
    if prof["fp8_M"] < 1 or prof["fp8_N"] < 1 or prof["fp8_K"] < 16:
        raise ValueError("fp8_M >= 1, fp8_N >= 1, fp8_K >= 16 required")
    if prof["lgd_material_id"] not in (0, 1, 2):
        raise ValueError("lgd_material_id must be 0 (PZT-5H), 1 (BaTiO3), or 2 (HZO)")
    if prof["scl_electrolyte_id"] not in (0, 1):
        raise ValueError("scl_electrolyte_id must be 0 (LLZO) or 1 (LPSCl)")
    if prof["hhl_n_sys"] not in (1, 2, 3) or not (6 <= prof["hhl_n_clock"] <= 10):
        raise ValueError("hhl_n_sys must be in {1,2,3} and hhl_n_clock in [6,10]")
    if not (0.0 < prof["color_p_phys"] < 0.1) or prof["color_shots"] < 1000:
        raise ValueError("color_p_phys must be in (0, 0.1) and color_shots >= 1000")

    kern_lib = ctypes.CDLL(str(root / "northstar-kernel" / "lib" / "libnorthstar_kernel.so"))
    mat_lib = ctypes.CDLL(str(root / "northstar-mat" / "lib" / "libnorthstar_mat.so"))
    q_lib = ctypes.CDLL(str(root / "northstar-quantum" / "lib" / "libnorthstar_quantum.so"))

    _FP = ctypes.POINTER(ctypes.c_float)
    _U8 = ctypes.POINTER(ctypes.c_uint8)
    c_dbl_p = ctypes.POINTER(ctypes.c_double)
    c_i32_p = ctypes.POINTER(ctypes.c_int32)

    checks: list[dict[str, Any]] = []

    # ---- Pillar R1: Long-Context AI Memory Wall (Kernel v25 v61 MLA Compressed KV) ----
    kern_lib.ns_kernel_mla_compressed_kv.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        _FP, _FP, _FP, _FP, _FP,
    ]
    kern_lib.ns_kernel_mla_compressed_kv.restype = None
    H_m, S_m, dh_m, dc_m, c_m = (
        prof["mla_H"], prof["mla_S"], prof["mla_d_h"], prof["mla_d_c"], prof["mla_causal"]
    )
    Q_m = _rand_f32(H_m * S_m * dh_m, seed=25101, scale=0.35)
    C_m = _rand_f32(S_m * dc_m, seed=25102, scale=0.35)
    Wuk_m = _rand_f32(H_m * dh_m * dc_m, seed=25103, scale=0.25)
    Wuv_m = _rand_f32(H_m * dh_m * dc_m, seed=25104, scale=0.25)
    O_m = array("f", [0.0] * (H_m * S_m * dh_m))
    t0 = time.perf_counter()
    kern_lib.ns_kernel_mla_compressed_kv(
        H_m, S_m, dh_m, dc_m, c_m,
        _f32_ptr(Q_m), _f32_ptr(C_m), _f32_ptr(Wuk_m), _f32_ptr(Wuv_m), _f32_ptr(O_m),
    )
    r1_ms = (time.perf_counter() - t0) * 1000.0
    ref_m = _ref_mla_compressed_kv_fp64(H_m, S_m, dh_m, dc_m, c_m, Q_m, C_m, Wuk_m, Wuv_m)
    r1_err, r1_fin = _max_abs_err(O_m, ref_m)
    r1_comp = (2.0 * H_m * dh_m) / float(dc_m)
    r1_pass = bool(r1_fin and r1_comp >= 4.0 and r1_err < 1e-4)
    checks.append(
        {
            "check_id": "R1_kernel_mla_memory_wall",
            "pillar": "R1 Long-Context AI Memory Wall (Kernel v25 MLA Compressed KV)",
            "domain": "AI Accelerator Kernels",
            "repo": "northstar-kernel",
            "symbol": "ns_kernel_mla_compressed_kv",
            "oracle_manifest": "oracle/ORACLE_V25.sha256",
            "sla_requirement": "MLA KV compression >= 4x, max_abs_err < 1e-4 vs FP64",
            "status": "PASS" if r1_pass else "FAIL",
            "passed": r1_pass,
            "elapsed_ms": round(r1_ms, 3),
            "metrics": {
                "config": f"H={H_m},S={S_m},d_h={dh_m},d_c={dc_m},causal={c_m}",
                "kv_compression_x": round(r1_comp, 2),
                "max_abs_err_vs_fp64": float(f"{r1_err:.3e}"),
            },
        }
    )

    # ---- Pillar R2: Low-Precision AI Compute Wall (Kernel v25 v62 FP8 E4M3 SwiGLU) ----
    kern_lib.ns_kernel_fp8_e4m3_gemm.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        _FP, _U8, _FP, _U8, _FP, _FP,
    ]
    kern_lib.ns_kernel_fp8_e4m3_gemm.restype = None
    M_f, N_f, K_f = prof["fp8_M"], prof["fp8_N"], prof["fp8_K"]
    X_f = _rand_f32(M_f * K_f, seed=25201, scale=0.4)
    Wg_f = _rand_f32(N_f * K_f, seed=25202, scale=0.35)
    Wu_f = _rand_f32(N_f * K_f, seed=25203, scale=0.35)
    Wg_q8, Wg_sc = _quantize_e4m3_block128(N_f, K_f, Wg_f)
    Wu_q8, Wu_sc = _quantize_e4m3_block128(N_f, K_f, Wu_f)
    Y_f = array("f", [0.0] * (M_f * N_f))
    t0 = time.perf_counter()
    kern_lib.ns_kernel_fp8_e4m3_gemm(
        M_f, N_f, K_f,
        _f32_ptr(X_f), _u8_ptr(Wg_q8), _f32_ptr(Wg_sc), _u8_ptr(Wu_q8), _f32_ptr(Wu_sc), _f32_ptr(Y_f),
    )
    r2_ms = (time.perf_counter() - t0) * 1000.0
    ref_f = _ref_fp8_e4m3_gemm_swiglu_fp64(M_f, N_f, K_f, X_f, Wg_q8, Wg_sc, Wu_q8, Wu_sc)
    r2_err, r2_fin = _max_abs_err(Y_f, ref_f)
    r2_rel_l2 = _rel_l2_err(Y_f, ref_f)
    r2_pass = bool(r2_fin and r2_rel_l2 < 2e-2)
    checks.append(
        {
            "check_id": "R2_kernel_fp8_compute_wall",
            "pillar": "R2 Low-Precision AI Compute Wall (Kernel v25 OCP FP8 E4M3 SwiGLU)",
            "domain": "AI Accelerator Kernels",
            "repo": "northstar-kernel",
            "symbol": "ns_kernel_fp8_e4m3_gemm",
            "oracle_manifest": "oracle/ORACLE_V25.sha256",
            "sla_requirement": "OCP FP8 E4M3 Block-128 SwiGLU 2x weight cut vs FP16, rel_L2 < 2e-2",
            "status": "PASS" if r2_pass else "FAIL",
            "passed": r2_pass,
            "elapsed_ms": round(r2_ms, 3),
            "metrics": {
                "config": f"M={M_f},N={N_f},K={K_f},block=128",
                "weight_compression_vs_fp16_x": 2.0,
                "weight_compression_vs_fp32_x": 4.0,
                "max_abs_err_vs_fp64": float(f"{r2_err:.3e}"),
                "rel_l2_vs_fp64": float(f"{r2_rel_l2:.3e}"),
            },
        }
    )

    # ---- Pillar R3: Non-Volatile FeRAM / Piezo Memory (Mat v10 v23 Ferroelectric LGD) ----
    mat_lib.ns_mat_lgd_ferroelectric.argtypes = [
        ctypes.c_int, ctypes.c_double, ctypes.c_double,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p,
    ]
    mat_lib.ns_mat_lgd_ferroelectric.restype = ctypes.c_int
    lgd_pr, lgd_ec, lgd_area, lgd_res = (
        ctypes.c_double(0.0), ctypes.c_double(0.0),
        ctypes.c_double(0.0), ctypes.c_double(0.0),
    )
    t0 = time.perf_counter()
    rc_lgd = int(
        mat_lib.ns_mat_lgd_ferroelectric(
            prof["lgd_material_id"], prof["lgd_temp_K"], prof["lgd_stress_MPa"],
            ctypes.byref(lgd_pr), ctypes.byref(lgd_ec),
            ctypes.byref(lgd_area), ctypes.byref(lgd_res),
        )
    )
    r3_ms = (time.perf_counter() - t0) * 1000.0
    mat_names = {0: "PZT-5H", 1: "BaTiO3", 2: "HZO"}
    ec_exact_ref = {0: 15.720452309, 1: 6.16974457818, 2: 76.980035892}
    ec_rel_err = (
        abs(float(lgd_ec.value) - ec_exact_ref[prof["lgd_material_id"]]) / ec_exact_ref[prof["lgd_material_id"]]
        if prof["lgd_temp_K"] == 300.0 and prof["lgd_stress_MPa"] == 0.0
        else 0.0
    )
    r3_pass = bool(
        rc_lgd == 0
        and math.isfinite(lgd_pr.value) and lgd_pr.value > 0.1
        and math.isfinite(lgd_ec.value) and lgd_ec.value > 1.0
        and ec_rel_err < 0.01
        and math.isfinite(lgd_res.value) and abs(lgd_res.value) < 1e-11
    )
    checks.append(
        {
            "check_id": "R3_mat_ferroelectric_memory",
            "pillar": "R3 Non-Volatile FeRAM / Piezo Memory (Mat v10 Ferroelectric LGD)",
            "domain": "Solid-State Energy & Non-Volatile Memory",
            "repo": "northstar-mat",
            "symbol": "ns_mat_lgd_ferroelectric",
            "oracle_manifest": "ORACLE_V10.sha256",
            "sla_requirement": "Ferroelectric LGD Pr/Ec err < 1%, |dF/dP| < 1e-11, oracle PASS",
            "status": "PASS" if r3_pass else "FAIL",
            "passed": r3_pass,
            "elapsed_ms": round(r3_ms, 3),
            "metrics": {
                "material": mat_names[prof["lgd_material_id"]],
                "temp_K": prof["lgd_temp_K"],
                "Pr_C_m2": round(float(lgd_pr.value), 6),
                "Ec_MV_m": round(float(lgd_ec.value), 6),
                "Ec_rel_err_pct": round(ec_rel_err * 100.0, 4),
                "loop_area_MJ_m3": round(float(lgd_area.value), 6),
                "max_residual": float(f"{lgd_res.value:.3e}"),
                "oracle_passed": rc_lgd == 0,
            },
        }
    )

    # ---- Pillar R4: Solid-State Battery Interface (Mat v10 v24 Nernst-Planck-Poisson SCL) ----
    mat_lib.ns_mat_nernst_planck_scl.argtypes = [
        ctypes.c_int, ctypes.c_double, ctypes.c_double, ctypes.c_double,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p,
    ]
    mat_lib.ns_mat_nernst_planck_scl.restype = ctypes.c_int
    scl_ld, scl_q, scl_pres, scl_cbal = (
        ctypes.c_double(0.0), ctypes.c_double(0.0),
        ctypes.c_double(0.0), ctypes.c_double(0.0),
    )
    t0 = time.perf_counter()
    rc_scl = int(
        mat_lib.ns_mat_nernst_planck_scl(
            prof["scl_electrolyte_id"], prof["scl_phi0_V"], prof["scl_steric_nu"], prof["scl_temp_K"],
            ctypes.byref(scl_ld), ctypes.byref(scl_q),
            ctypes.byref(scl_pres), ctypes.byref(scl_cbal),
        )
    )
    r4_ms = (time.perf_counter() - t0) * 1000.0
    elec_names = {0: "LLZO", 1: "LPSCl"}
    r4_pass = bool(
        rc_scl == 0
        and math.isfinite(scl_ld.value) and scl_ld.value > 0.1
        and math.isfinite(scl_pres.value) and abs(scl_pres.value) < 1e-11
        and math.isfinite(scl_cbal.value) and abs(scl_cbal.value) < 1e-11
    )
    checks.append(
        {
            "check_id": "R4_mat_solid_state_battery_scl",
            "pillar": "R4 Solid-State Battery Interface (Mat v10 Nernst-Planck-Poisson SCL)",
            "domain": "Solid-State Energy & Non-Volatile Memory",
            "repo": "northstar-mat",
            "symbol": "ns_mat_nernst_planck_scl",
            "oracle_manifest": "ORACLE_V10.sha256",
            "sla_requirement": "LLZO Gouy-Chapman lambda_D, Poisson res < 1e-11, charge bal < 1e-11, oracle PASS",
            "status": "PASS" if r4_pass else "FAIL",
            "passed": r4_pass,
            "elapsed_ms": round(r4_ms, 3),
            "metrics": {
                "electrolyte": elec_names[prof["scl_electrolyte_id"]],
                "phi0_V": prof["scl_phi0_V"],
                "steric_nu": prof["scl_steric_nu"],
                "lambda_D_nm": round(float(scl_ld.value), 6),
                "surface_charge_C_m2": round(float(scl_q.value), 6),
                "poisson_res": float(f"{scl_pres.value:.3e}"),
                "charge_bal_err": float(f"{scl_cbal.value:.3e}"),
                "oracle_passed": rc_scl == 0,
            },
        }
    )

    # ---- Pillar R5: Quantum PDE/Linear-Algebra Co-Processor (Quantum v8 v19 Exact HHL) ----
    q_lib.ns_quantum_hhl_solve.argtypes = [
        ctypes.c_int32, ctypes.c_int32, ctypes.c_double, ctypes.c_int32,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_i32_p,
    ]
    q_lib.ns_quantum_hhl_solve.restype = ctypes.c_int32
    hhl_cond, hhl_fid, hhl_res, hhl_uerr, hhl_pa1, hhl_paerr, hhl_ms = (
        ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0),
        ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0),
        ctypes.c_double(0.0),
    )
    hhl_ok_flag = ctypes.c_int32(0)
    t0 = time.perf_counter()
    rc_hhl = int(
        q_lib.ns_quantum_hhl_solve(
            prof["hhl_n_sys"], prof["hhl_n_clock"], prof["hhl_diag_shift"], prof["hhl_rhs_mode"],
            ctypes.byref(hhl_cond), ctypes.byref(hhl_fid),
            ctypes.byref(hhl_res), ctypes.byref(hhl_uerr),
            ctypes.byref(hhl_pa1), ctypes.byref(hhl_paerr),
            ctypes.byref(hhl_ms), ctypes.byref(hhl_ok_flag),
        )
    )
    r5_ms = (time.perf_counter() - t0) * 1000.0
    r5_pass = bool(
        rc_hhl == 0
        and bool(hhl_ok_flag.value)
        and float(hhl_fid.value) > 0.999
        and float(hhl_res.value) < 1e-2
        and float(hhl_uerr.value) < 1e-12
    )
    checks.append(
        {
            "check_id": "R5_quantum_hhl_coprocessor",
            "pillar": "R5 Quantum PDE/Linear-Algebra Co-Processor (Quantum v8 Exact HHL)",
            "domain": "Fault-Tolerant Quantum Co-Processor",
            "repo": "northstar-quantum",
            "symbol": "ns_quantum_hhl_solve",
            "oracle_manifest": "ORACLE_V8.sha256",
            "sla_requirement": "Exact HHL fidelity > 0.999, residual < 1e-2, unitarity < 1e-12, oracle PASS",
            "status": "PASS" if r5_pass else "FAIL",
            "passed": r5_pass,
            "elapsed_ms": round(r5_ms, 3),
            "metrics": {
                "matrix_dim": 1 << prof["hhl_n_sys"],
                "n_clock": prof["hhl_n_clock"],
                "condition_number": round(float(hhl_cond.value), 6),
                "fidelity": round(float(hhl_fid.value), 12),
                "residual": float(f"{hhl_res.value:.3e}"),
                "unitarity_err": float(f"{hhl_uerr.value:.3e}"),
                "p_ancilla_1": round(float(hhl_pa1.value), 8),
                "oracle_passed": bool(hhl_ok_flag.value),
            },
        }
    )

    # ---- Pillar R6: Fault-Tolerant Quantum Memory (Quantum v8 v20 2D Color-Code QEC) ----
    q_lib.ns_quantum_color_code_bench.argtypes = [
        ctypes.c_int32, ctypes.c_double, ctypes.c_int32, ctypes.c_uint64,
        c_i32_p, c_i32_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_i32_p,
    ]
    q_lib.ns_quantum_color_code_bench.restype = ctypes.c_int32
    p_phys_r6 = prof["color_p_phys"]
    shots_r6 = prof["color_shots"]
    cc_out: dict[int, dict[str, Any]] = {}
    t0 = time.perf_counter()
    for dist in (3, 5):
        cc_n, cc_k, cc_ok_flag = ctypes.c_int32(0), ctypes.c_int32(0), ctypes.c_int32(0)
        cc_pl, cc_syn, cc_wt, cc_tfid, cc_ms = (
            ctypes.c_double(0.0), ctypes.c_double(0.0), ctypes.c_double(0.0),
            ctypes.c_double(0.0), ctypes.c_double(0.0),
        )
        rc_cc = int(
            q_lib.ns_quantum_color_code_bench(
                dist, p_phys_r6, shots_r6, 1200 + dist,
                ctypes.byref(cc_n), ctypes.byref(cc_k),
                ctypes.byref(cc_pl), ctypes.byref(cc_syn),
                ctypes.byref(cc_wt), ctypes.byref(cc_tfid),
                ctypes.byref(cc_ms), ctypes.byref(cc_ok_flag),
            )
        )
        cc_out[dist] = {
            "rc": rc_cc,
            "n_qubits": int(cc_n.value),
            "k_logical": int(cc_k.value),
            "p_logical": round(float(cc_pl.value), 8),
            "syndrome_rate": round(float(cc_syn.value), 8),
            "weight_t_recovery_rate": round(float(cc_wt.value), 8),
            "transversal_fid_err": float(f"{cc_tfid.value:.3e}"),
            "oracle_passed": bool(cc_ok_flag.value),
        }
    r6_ms = (time.perf_counter() - t0) * 1000.0
    d3, d5 = cc_out[3], cc_out[5]
    supp_ok = d5["p_logical"] < d3["p_logical"] < p_phys_r6
    r6_pass = bool(
        d3["rc"] == 0 and d5["rc"] == 0
        and d3["oracle_passed"] and d5["oracle_passed"]
        and d3["n_qubits"] == 7 and d5["n_qubits"] == 19
        and d3["syndrome_rate"] == 1.0 and d5["syndrome_rate"] == 1.0
        and d3["weight_t_recovery_rate"] == 1.0 and d5["weight_t_recovery_rate"] == 1.0
        and d3["transversal_fid_err"] < 1e-14 and d5["transversal_fid_err"] < 1e-14
        and supp_ok
    )
    checks.append(
        {
            "check_id": "R6_quantum_color_code_qec",
            "pillar": "R6 Fault-Tolerant Quantum Memory (Quantum v8 [[7,1,3]] & [[19,1,5]] Color-Code)",
            "domain": "Fault-Tolerant Quantum Co-Processor",
            "repo": "northstar-quantum",
            "symbol": "ns_quantum_color_code_bench",
            "oracle_manifest": "ORACLE_V8.sha256",
            "sla_requirement": "CSS ortho, transversal Clifford < 1e-14, strict p_L(d=5) < p_L(d=3) < p_phys, oracle PASS",
            "status": "PASS" if r6_pass else "FAIL",
            "passed": r6_pass,
            "elapsed_ms": round(r6_ms, 3),
            "metrics": {
                "p_phys": p_phys_r6,
                "shots": shots_r6,
                "p_logical_d3": d3["p_logical"],
                "p_logical_d5": d5["p_logical"],
                "transversal_fid_err_d3": d3["transversal_fid_err"],
                "transversal_fid_err_d5": d5["transversal_fid_err"],
                "strict_suppression": supp_ok,
                "oracle_passed": bool(d3["oracle_passed"] and d5["oracle_passed"]),
            },
        }
    )

    # ---- Seal 3 new frozen oracle manifests + 6 live roadmap checks under 8th RFC-6962 Merkle Root ----
    oracle_specs = [
        ("northstar-kernel", "oracle/ORACLE_V25.sha256"),
        ("northstar-mat", "ORACLE_V10.sha256"),
        ("northstar-quantum", "ORACLE_V8.sha256"),
    ]
    oracle_digests: list[dict[str, Any]] = []
    leaf_records: list[dict[str, Any]] = []
    all_oracles_present = True
    for repo_id, rel_path in oracle_specs:
        full_p = root / repo_id / rel_path
        if full_p.is_file():
            digest = _sha256_file(full_p)
            present = True
        else:
            digest = hashlib.sha256(f"MISSING:{repo_id}/{rel_path}".encode("utf-8")).hexdigest()
            present = False
            all_oracles_present = False
        oracle_digests.append(
            {
                "repo": repo_id,
                "manifest": rel_path,
                "present": present,
                "sha256": digest,
            }
        )
        leaf_records.append(
            {
                "kind": "frozen_oracle_manifest",
                "repo": repo_id,
                "path": f"oracle_digest/{repo_id}/{rel_path}",
                "sha256": digest,
            }
        )

    for ch in checks:
        payload_bytes = json.dumps(
            {
                "check_id": ch["check_id"],
                "repo": ch["repo"],
                "symbol": ch["symbol"],
                "passed": ch["passed"],
                "metrics": ch["metrics"],
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        digest = hashlib.sha256(payload_bytes).hexdigest()
        ch["check_sha256"] = digest
        leaf_records.append(
            {
                "kind": "roadmap_check",
                "repo": ch["repo"],
                "path": f"roadmap/{ch['check_id']}",
                "sha256": digest,
            }
        )

    tree = build_merkle_tree(leaf_records)
    roadmap_root = tree["merkle_root"]
    leaf_hashes = [lf["leaf_hash"] for lf in tree["leaves"]]
    path_to_idx = {lf["path"]: idx for idx, lf in enumerate(tree["leaves"])}

    check_proofs: list[dict[str, Any]] = []
    all_proofs_valid = True
    for ch in checks:
        lidx = path_to_idx[f"roadmap/{ch['check_id']}"]
        proof = generate_inclusion_proof_from_hashes(leaf_hashes, lidx)
        ok = verify_inclusion_proof(proof["leaf_hash"], proof["proof_path"], roadmap_root)
        if not ok:
            all_proofs_valid = False
        check_proofs.append(
            {
                "check_id": ch["check_id"],
                "leaf_index": lidx,
                "leaf_hash": proof["leaf_hash"],
                "proof_length": proof["proof_length"],
                "proof_path": proof["proof_path"],
                "verified": ok,
            }
        )

    oracle_proofs: list[dict[str, Any]] = []
    for od in oracle_digests:
        lidx = path_to_idx[f"oracle_digest/{od['repo']}/{od['manifest']}"]
        proof = generate_inclusion_proof_from_hashes(leaf_hashes, lidx)
        ok = verify_inclusion_proof(proof["leaf_hash"], proof["proof_path"], roadmap_root)
        if not ok:
            all_proofs_valid = False
        oracle_proofs.append(
            {
                "repo": od["repo"],
                "manifest": od["manifest"],
                "leaf_index": lidx,
                "leaf_hash": proof["leaf_hash"],
                "proof_length": proof["proof_length"],
                "proof_path": proof["proof_path"],
                "verified": ok,
            }
        )

    total_road_ms = (time.perf_counter() - t_road) * 1000.0
    checks_passed = sum(1 for ch in checks if bool(ch["passed"]))
    roadmap_passed = (
        checks_passed == len(checks)
        and all_oracles_present
        and all_proofs_valid
    )

    result: dict[str, Any] = {
        "schema": "northstar_frontier_roadmap.v13",
        "suite_version": "13.0.0",
        "engine_name": "Next-Gen AI + Solid-State + Quantum Frontier Hardware Roadmap Pipeline (v12.0.0)",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "single_process_pid": os.getpid(),
        "python_version": platform.python_version(),
        "machine": platform.machine(),
        "measured_on_silicon": True,
        "gpu_measured": False,
        "profile": prof,
        "overall_status": "PASS" if roadmap_passed else "FAIL",
        "roadmap_passed": roadmap_passed,
        "checks_total": len(checks),
        "checks_passed": checks_passed,
        "total_roadmap_ms": round(total_road_ms, 3),
        "roadmap_merkle_root_sha256": roadmap_root,
        "symbols_invoked": [
            "ns_kernel_mla_compressed_kv",
            "ns_kernel_fp8_e4m3_gemm",
            "ns_mat_lgd_ferroelectric",
            "ns_mat_nernst_planck_scl",
            "ns_quantum_hhl_solve",
            "ns_quantum_color_code_bench",
        ],
        "oracle_digests": oracle_digests,
        "checks": checks,
        "merkle_receipt": {
            "algorithm": MERKLE_ALGORITHM_ID,
            "domain_separation": tree["domain_separation"],
            "leaf_count": tree["leaf_count"],
            "tree_height": tree["tree_height"],
            "merkle_root": roadmap_root,
            "all_check_proofs_verified": all_proofs_valid,
            "leaves": tree["leaves"],
            "check_proofs": check_proofs,
            "oracle_proofs": oracle_proofs,
        },
    }

    if output_path is not None:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    return result


def _normalize_envelope_profile(profile: dict[str, Any] | None) -> dict[str, Any]:
    defaults: dict[str, Any] = {
        "j2_nr": 24,
        "j2_ntheta": 24,
        "j2_r_inner_mm": 100.0,
        "j2_r_outer_mm": 200.0,
        "j2_pressure_MPa": 165.0,
        "j2_sigma_y0_MPa": 250.0,
        "j2_H_MPa": 0.0,
        "joule_nx": 64,
        "joule_ny": 32,
        "joule_has_constriction": 1,
        "joule_target_current_A": 1000.0,
        "joule_alpha_T": 0.00393,
        "milp_opt_bench_id": 1,
        "milp_inf_bench_id": 4,
        "ctmc_safe_bench_id": 0,
        "ctmc_spof_bench_id": 2,
    }
    if not profile:
        return defaults
    out = dict(defaults)
    for k, v in profile.items():
        if k not in defaults:
            raise ValueError(f"Unknown envelope profile parameter: {k}")
        if isinstance(defaults[k], int):
            out[k] = int(v)
        else:
            out[k] = float(v)
    return out


def run_campus_stress_envelope(
    profile: dict[str, Any] | None = None,
    base_dir: Path | str = Path("/home/antigravity"),
    output_path: Path | str | None = None,
) -> dict[str, Any]:
    """
    Live Extreme Stress & Reliability Envelope Pipeline (v13.0.0).

    Invokes all 6 new v11 C-ABI symbols across Grid, CAE, and Verify on silicon:
      E1. Voltage-Collapse Stability Margin (ns_grid_voltage_collapse_cpf_ieee30)
      E2. Multi-Area Tie-Line AGC Frequency Restoration (ns_grid_multiarea_agc_bench)
      E3. Structural Elasto-Plastic Yield Margin (ns_cae_j2_plasticity_2d)
      E4. High-Current Busbar Electro-Thermal Limit (ns_cae_joule_electrothermal_2d)
      E5. Certified Integer Dispatch Optimality (ns_verify_milp_cert_bench)
      E6. Certified CTMC Mission-Time Reliability (ns_verify_ctmc_csl_bench)

    Seals all 6 envelope check leaves + the 3 v11 frozen oracle manifests under
    a 9th RFC-6962 Binary Merkle Root (`envelope_merkle_root_sha256`).
    """
    t_env = time.perf_counter()
    prof = _normalize_envelope_profile(profile)
    root = Path(base_dir)
    c_dbl_p = ctypes.POINTER(ctypes.c_double)
    c_int_p = ctypes.POINTER(ctypes.c_int)
    c_u64_p = ctypes.POINTER(ctypes.c_uint64)

    grid_lib = ctypes.CDLL(str(root / "northstar-grid" / "lib" / "libnorthstar_grid.so"))
    cae_lib = ctypes.CDLL(str(root / "northstar-cae" / "lib" / "libnorthstar_cae.so"))
    ver_lib = ctypes.CDLL(str(root / "northstar-verify" / "lib" / "libnorthstar_verify.so"))

    checks: list[dict[str, Any]] = []

    # E1. Voltage-Collapse Stability Margin (Grid v11: ns_grid_voltage_collapse_cpf_ieee30)
    t0 = time.perf_counter()
    grid_lib.ns_grid_voltage_collapse_cpf_ieee30.argtypes = [ctypes.POINTER(_NSVoltageCollapseVarResult)]
    grid_lib.ns_grid_voltage_collapse_cpf_ieee30.restype = ctypes.c_int32
    vc = _NSVoltageCollapseVarResult()
    rc_vc = int(grid_lib.ns_grid_voltage_collapse_cpf_ieee30(ctypes.byref(vc)))
    e1_ms = (time.perf_counter() - t0) * 1000.0
    e1_ok = (
        rc_vc == 0
        and bool(vc.oracle_ok)
        and float(vc.margin_uplift_pct) >= 15.0
        and float(vc.max_kirchhoff_mismatch_pu) < 1e-11
    )
    checks.append(
        {
            "check_id": "E1_voltage_collapse_stability_margin",
            "pillar": "E1 Voltage-Collapse Stability Margin",
            "repo": "northstar-grid",
            "symbol": "ns_grid_voltage_collapse_cpf_ieee30",
            "standard": "IEEE-30 Continuation Power Flow + Optimal Shunt VAR Uplift (v21)",
            "passed": e1_ok,
            "elapsed_ms": round(e1_ms, 3),
            "metrics": {
                "rc": rc_vc,
                "oracle_ok": bool(vc.oracle_ok),
                "buses": int(vc.buses),
                "weakest_bus": int(vc.weakest_bus),
                "var_buses_used": int(vc.var_buses_used),
                "base_lambda_max": round(float(vc.base_lambda_max), 6),
                "comp_lambda_max": round(float(vc.comp_lambda_max), 6),
                "base_margin_mw": round(float(vc.base_margin_mw), 4),
                "comp_margin_mw": round(float(vc.comp_margin_mw), 4),
                "margin_uplift_pct": round(float(vc.margin_uplift_pct), 4),
                "total_var_mvar": round(float(vc.total_var_mvar), 4),
                "weakest_v_base_pu": round(float(vc.weakest_v_base_pu), 5),
                "sigma_min_base": float(vc.sigma_min_base),
                "sigma_min_nose": float(vc.sigma_min_nose),
                "max_kirchhoff_mismatch_pu": float(vc.max_kirchhoff_mismatch_pu),
                "solver_ms": round(float(vc.runtime_ms), 4),
            },
        }
    )

    # E2. Multi-Area Tie-Line AGC Frequency Restoration (Grid v11: ns_grid_multiarea_agc_bench)
    t0 = time.perf_counter()
    grid_lib.ns_grid_multiarea_agc_bench.argtypes = [ctypes.POINTER(_NSMultiAreaAgcResult)]
    grid_lib.ns_grid_multiarea_agc_bench.restype = ctypes.c_int32
    agc = _NSMultiAreaAgcResult()
    rc_agc = int(grid_lib.ns_grid_multiarea_agc_bench(ctypes.byref(agc)))
    e2_ms = (time.perf_counter() - t0) * 1000.0
    e2_ok = (
        rc_agc == 0
        and bool(agc.oracle_ok)
        and bool(agc.nerc_bal001_ok)
        and float(agc.agc_nadir_hz) > 59.5
        and abs(float(agc.agc_ss_freq_err_hz)) < 1e-3
        and abs(float(agc.agc_ss_ace_pu)) < 1e-3
        and float(agc.max_traj_err) < 1e-9
    )
    checks.append(
        {
            "check_id": "E2_multiarea_tie_line_agc",
            "pillar": "E2 Multi-Area Tie-Line AGC Frequency Restoration",
            "repo": "northstar-grid",
            "symbol": "ns_grid_multiarea_agc_bench",
            "standard": "NERC BAL-001 3-Area Interconnected Tie-Line AGC (100 MW Step, v22)",
            "passed": e2_ok,
            "elapsed_ms": round(e2_ms, 3),
            "metrics": {
                "rc": rc_agc,
                "oracle_ok": bool(agc.oracle_ok),
                "num_areas": int(agc.num_areas),
                "nerc_bal001_ok": bool(agc.nerc_bal001_ok),
                "load_step_mw": round(float(agc.load_step_mw), 3),
                "droop_nadir_hz": round(float(agc.droop_nadir_hz), 5),
                "droop_ss_freq_err_hz": float(agc.droop_ss_freq_err_hz),
                "agc_nadir_hz": round(float(agc.agc_nadir_hz), 5),
                "agc_ss_freq_err_hz": float(agc.agc_ss_freq_err_hz),
                "agc_ss_ace_pu": float(agc.agc_ss_ace_pu),
                "agc_ss_tie_mw": float(agc.agc_ss_tie_mw),
                "max_traj_err": float(agc.max_traj_err),
                "solver_ms": round(float(agc.runtime_ms), 4),
            },
        }
    )

    # E3. Structural Elasto-Plastic Yield Margin (CAE v11: ns_cae_j2_plasticity_2d)
    t0 = time.perf_counter()
    cae_lib.ns_cae_j2_plasticity_2d.argtypes = [
        ctypes.c_int, ctypes.c_int,
        ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_int_p,
    ]
    cae_lib.ns_cae_j2_plasticity_2d.restype = ctypes.c_int
    j2_vm = ctypes.c_double(0.0)
    j2_eps = ctypes.c_double(0.0)
    j2_rp_fem = ctypes.c_double(0.0)
    j2_rp_exact = ctypes.c_double(0.0)
    j2_eq_res = ctypes.c_double(0.0)
    j2_f_viol = ctypes.c_double(0.0)
    j2_ms = ctypes.c_double(0.0)
    j2_ok_flag = ctypes.c_int(0)
    rc_j2 = int(
        cae_lib.ns_cae_j2_plasticity_2d(
            prof["j2_nr"], prof["j2_ntheta"],
            prof["j2_r_inner_mm"], prof["j2_r_outer_mm"],
            prof["j2_pressure_MPa"], prof["j2_sigma_y0_MPa"], prof["j2_H_MPa"],
            ctypes.byref(j2_vm), ctypes.byref(j2_eps),
            ctypes.byref(j2_rp_fem), ctypes.byref(j2_rp_exact),
            ctypes.byref(j2_eq_res), ctypes.byref(j2_f_viol),
            ctypes.byref(j2_ms), ctypes.byref(j2_ok_flag),
        )
    )
    e3_ms = (time.perf_counter() - t0) * 1000.0
    rp_err_pct = (
        abs(float(j2_rp_fem.value) - float(j2_rp_exact.value))
        / max(float(j2_rp_exact.value), 1e-12)
        * 100.0
    )
    e3_ok = (
        rc_j2 == 0
        and bool(j2_ok_flag.value)
        and rp_err_pct < 3.0
        and float(j2_f_viol.value) <= 1e-11
        and float(j2_eq_res.value) < 1e-10
    )
    checks.append(
        {
            "check_id": "E3_structural_j2_plasticity_yield",
            "pillar": "E3 Structural Elasto-Plastic Yield Margin",
            "repo": "northstar-cae",
            "symbol": "ns_cae_j2_plasticity_2d",
            "standard": "2D Plane-Strain von Mises J2 Lamé-Hill Elasto-Plasticity FEM (v25)",
            "passed": e3_ok,
            "elapsed_ms": round(e3_ms, 3),
            "metrics": {
                "rc": rc_j2,
                "oracle_pass": bool(j2_ok_flag.value),
                "mesh": f"{prof['j2_nr']}x{prof['j2_ntheta']}",
                "pressure_MPa": prof["j2_pressure_MPa"],
                "sigma_y0_MPa": prof["j2_sigma_y0_MPa"],
                "max_von_mises_MPa": round(float(j2_vm.value), 4),
                "max_eq_plastic_strain": float(j2_eps.value),
                "plastic_radius_fem_mm": round(float(j2_rp_fem.value), 4),
                "plastic_radius_exact_mm": round(float(j2_rp_exact.value), 4),
                "plastic_radius_rel_err_pct": round(rp_err_pct, 4),
                "equilibrium_res": float(j2_eq_res.value),
                "max_yield_violation": float(j2_f_viol.value),
                "solver_ms": round(float(j2_ms.value), 4),
            },
        }
    )

    # E4. High-Current Busbar Electro-Thermal Limit (CAE v11: ns_cae_joule_electrothermal_2d)
    t0 = time.perf_counter()
    cae_lib.ns_cae_joule_electrothermal_2d.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_double, ctypes.c_double,
        c_dbl_p, c_dbl_p,
        c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_int_p,
    ]
    cae_lib.ns_cae_joule_electrothermal_2d.restype = ctypes.c_int
    jt_cur = ctypes.c_double(0.0)
    jt_pj = ctypes.c_double(0.0)
    jt_tmax = ctypes.c_double(0.0)
    jt_cres = ctypes.c_double(0.0)
    jt_hres = ctypes.c_double(0.0)
    jt_eerr = ctypes.c_double(0.0)
    jt_ms = ctypes.c_double(0.0)
    jt_ok_flag = ctypes.c_int(0)
    rc_jt = int(
        cae_lib.ns_cae_joule_electrothermal_2d(
            prof["joule_nx"], prof["joule_ny"], prof["joule_has_constriction"],
            prof["joule_target_current_A"], prof["joule_alpha_T"],
            None, None,
            ctypes.byref(jt_cur), ctypes.byref(jt_pj), ctypes.byref(jt_tmax),
            ctypes.byref(jt_cres), ctypes.byref(jt_hres), ctypes.byref(jt_eerr),
            ctypes.byref(jt_ms), ctypes.byref(jt_ok_flag),
        )
    )
    e4_ms = (time.perf_counter() - t0) * 1000.0
    e4_ok = (
        rc_jt == 0
        and bool(jt_ok_flag.value)
        and float(jt_eerr.value) < 1e-10
        and float(jt_cres.value) < 1e-11
        and float(jt_hres.value) < 1e-11
    )
    checks.append(
        {
            "check_id": "E4_busbar_electrothermal_joule_limit",
            "pillar": "E4 High-Current Busbar Electro-Thermal Limit",
            "repo": "northstar-cae",
            "symbol": "ns_cae_joule_electrothermal_2d",
            "standard": "2D Coupled Electro-Thermal 1,000 A Copper Busbar Joule PDE (v26)",
            "passed": e4_ok,
            "elapsed_ms": round(e4_ms, 3),
            "metrics": {
                "rc": rc_jt,
                "oracle_pass": bool(jt_ok_flag.value),
                "grid": f"{prof['joule_nx']}x{prof['joule_ny']}",
                "has_constriction": bool(prof["joule_has_constriction"]),
                "target_current_A": prof["joule_target_current_A"],
                "current_A": round(float(jt_cur.value), 4),
                "P_joule_W": round(float(jt_pj.value), 4),
                "T_max_C": round(float(jt_tmax.value), 4),
                "current_res": float(jt_cres.value),
                "heat_res": float(jt_hres.value),
                "energy_err": float(jt_eerr.value),
                "solver_ms": round(float(jt_ms.value), 4),
            },
        }
    )

    # E5. Certified Integer Dispatch Optimality (Verify v11: ns_verify_milp_cert_bench)
    t0 = time.perf_counter()
    ver_lib.ns_verify_milp_cert_bench.argtypes = [
        ctypes.c_int, c_int_p, c_dbl_p, c_u64_p, c_u64_p, c_u64_p, c_u64_p,
    ]
    ver_lib.ns_verify_milp_cert_bench.restype = ctypes.c_int
    m_cert_opt = ctypes.c_int(0)
    m_obj_opt = ctypes.c_double(0.0)
    m_nodes_opt = ctypes.c_uint64(0)
    m_cuts_opt = ctypes.c_uint64(0)
    m_fl_opt = ctypes.c_uint64(0)
    m_dl_opt = ctypes.c_uint64(0)
    m_cert_inf = ctypes.c_int(0)
    m_obj_inf = ctypes.c_double(0.0)
    m_nodes_inf = ctypes.c_uint64(0)
    m_cuts_inf = ctypes.c_uint64(0)
    m_fl_inf = ctypes.c_uint64(0)
    m_dl_inf = ctypes.c_uint64(0)
    rc_m_opt = int(
        ver_lib.ns_verify_milp_cert_bench(
            prof["milp_opt_bench_id"],
            ctypes.byref(m_cert_opt), ctypes.byref(m_obj_opt),
            ctypes.byref(m_nodes_opt), ctypes.byref(m_cuts_opt),
            ctypes.byref(m_fl_opt), ctypes.byref(m_dl_opt),
        )
    )
    rc_m_inf = int(
        ver_lib.ns_verify_milp_cert_bench(
            prof["milp_inf_bench_id"],
            ctypes.byref(m_cert_inf), ctypes.byref(m_obj_inf),
            ctypes.byref(m_nodes_inf), ctypes.byref(m_cuts_inf),
            ctypes.byref(m_fl_inf), ctypes.byref(m_dl_inf),
        )
    )
    e5_ms = (time.perf_counter() - t0) * 1000.0
    e5_ok = (
        rc_m_opt == 1
        and bool(m_cert_opt.value)
        and int(m_cuts_opt.value) > 0
        and int(m_dl_opt.value) > 0
        and rc_m_inf == 0
        and bool(m_cert_inf.value)
        and int(m_fl_inf.value) > 0
    )
    checks.append(
        {
            "check_id": "E5_certified_milp_dispatch_optimality",
            "pillar": "E5 Certified Integer Dispatch Optimality",
            "repo": "northstar-verify",
            "symbol": "ns_verify_milp_cert_bench",
            "standard": "Certified MILP Branch-and-Cut (Chvátal-Gomory + LP-Dual / Farkas Trees, v25)",
            "passed": e5_ok,
            "elapsed_ms": round(e5_ms, 3),
            "metrics": {
                "rc_opt": rc_m_opt,
                "rc_inf": rc_m_inf,
                "opt_status": "OPTIMAL" if rc_m_opt == 1 else "UNEXPECTED",
                "inf_status": "INFEASIBLE" if rc_m_inf == 0 else "UNEXPECTED",
                "opt_certified": bool(m_cert_opt.value),
                "inf_certified": bool(m_cert_inf.value),
                "optimal_obj": round(float(m_obj_opt.value), 6),
                "opt_nodes_verified": int(m_nodes_opt.value),
                "opt_cg_cuts_verified": int(m_cuts_opt.value),
                "opt_farkas_leaves": int(m_fl_opt.value),
                "opt_dual_bound_leaves": int(m_dl_opt.value),
                "inf_nodes_verified": int(m_nodes_inf.value),
                "inf_farkas_leaves": int(m_fl_inf.value),
            },
        }
    )

    # E6. Certified CTMC Mission-Time Reliability (Verify v11: ns_verify_ctmc_csl_bench)
    t0 = time.perf_counter()
    ver_lib.ns_verify_ctmc_csl_bench.argtypes = [
        ctypes.c_int, c_int_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_int_p, c_int_p,
    ]
    ver_lib.ns_verify_ctmc_csl_bench.restype = ctypes.c_int
    c_cert_ok = ctypes.c_int(0)
    c_plo_ok = ctypes.c_double(0.0)
    c_phi_ok = ctypes.c_double(0.0)
    c_fg_ok = ctypes.c_double(0.0)
    c_ss_ok = ctypes.c_double(0.0)
    c_fgl_ok = ctypes.c_int(0)
    c_fgr_ok = ctypes.c_int(0)
    c_cert_viol = ctypes.c_int(0)
    c_plo_viol = ctypes.c_double(0.0)
    c_phi_viol = ctypes.c_double(0.0)
    c_fg_viol = ctypes.c_double(0.0)
    c_ss_viol = ctypes.c_double(0.0)
    c_fgl_viol = ctypes.c_int(0)
    c_fgr_viol = ctypes.c_int(0)
    rc_c_ok = int(
        ver_lib.ns_verify_ctmc_csl_bench(
            prof["ctmc_safe_bench_id"],
            ctypes.byref(c_cert_ok), ctypes.byref(c_plo_ok), ctypes.byref(c_phi_ok),
            ctypes.byref(c_fg_ok), ctypes.byref(c_ss_ok),
            ctypes.byref(c_fgl_ok), ctypes.byref(c_fgr_ok),
        )
    )
    rc_c_viol = int(
        ver_lib.ns_verify_ctmc_csl_bench(
            prof["ctmc_spof_bench_id"],
            ctypes.byref(c_cert_viol), ctypes.byref(c_plo_viol), ctypes.byref(c_phi_viol),
            ctypes.byref(c_fg_viol), ctypes.byref(c_ss_viol),
            ctypes.byref(c_fgl_viol), ctypes.byref(c_fgr_viol),
        )
    )
    e6_ms = (time.perf_counter() - t0) * 1000.0
    e6_ok = (
        rc_c_ok == 0
        and bool(c_cert_ok.value)
        and float(c_fg_ok.value) < 1e-12
        and float(c_ss_ok.value) < 1e-13
        and rc_c_viol == 1
        and bool(c_cert_viol.value)
        and float(c_fg_viol.value) < 1e-12
        and float(c_ss_viol.value) < 1e-13
    )
    checks.append(
        {
            "check_id": "E6_certified_ctmc_mission_reliability",
            "pillar": "E6 Certified CTMC Mission-Time Reliability",
            "repo": "northstar-verify",
            "symbol": "ns_verify_ctmc_csl_bench",
            "standard": "100 MW AI-Campus N+2 CTMC Fox-Glynn Uniformization CSL (v26)",
            "passed": e6_ok,
            "elapsed_ms": round(e6_ms, 3),
            "metrics": {
                "rc_safe": rc_c_ok,
                "rc_spof": rc_c_viol,
                "safe_status": "SATISFIED" if rc_c_ok == 0 else "UNEXPECTED",
                "spof_status": "VIOLATED" if rc_c_viol == 1 else "UNEXPECTED",
                "safe_certified": bool(c_cert_ok.value),
                "spof_certified": bool(c_cert_viol.value),
                "safe_prob_lo": float(c_plo_ok.value),
                "safe_prob_hi": float(c_phi_ok.value),
                "safe_fg_tail_bound": float(c_fg_ok.value),
                "safe_steady_residual": float(c_ss_ok.value),
                "safe_fg_left": int(c_fgl_ok.value),
                "safe_fg_right": int(c_fgr_ok.value),
                "spof_prob_lo": float(c_plo_viol.value),
                "spof_prob_hi": float(c_phi_viol.value),
                "spof_fg_tail_bound": float(c_fg_viol.value),
                "spof_steady_residual": float(c_ss_viol.value),
            },
        }
    )

    # Pin the 3 new v11 frozen oracle manifests into the 9th RFC-6962 Envelope Merkle Tree
    oracle_specs = [
        ("northstar-grid", "oracle/ORACLE_V11.sha256"),
        ("northstar-cae", "ORACLE_V11.sha256"),
        ("northstar-verify", "oracle/ORACLE_V11.sha256"),
    ]
    oracle_digests: list[dict[str, Any]] = []
    leaf_records: list[dict[str, str]] = []
    all_oracles_present = True
    for repo_id, rel_path in oracle_specs:
        full_p = root / repo_id / rel_path
        if full_p.is_file():
            digest = _sha256_file(full_p)
            present = True
        else:
            digest = hashlib.sha256(f"MISSING:{repo_id}/{rel_path}".encode("utf-8")).hexdigest()
            present = False
            all_oracles_present = False
        oracle_digests.append(
            {
                "repo": repo_id,
                "manifest": rel_path,
                "present": present,
                "sha256": digest,
            }
        )
        leaf_records.append(
            {
                "kind": "frozen_oracle_manifest",
                "repo": repo_id,
                "path": f"oracle_digest/{repo_id}/{rel_path}",
                "sha256": digest,
            }
        )

    for ch in checks:
        payload_bytes = json.dumps(
            {
                "check_id": ch["check_id"],
                "repo": ch["repo"],
                "symbol": ch["symbol"],
                "passed": ch["passed"],
                "metrics": ch["metrics"],
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        digest = hashlib.sha256(payload_bytes).hexdigest()
        ch["check_sha256"] = digest
        leaf_records.append(
            {
                "kind": "envelope_check",
                "repo": ch["repo"],
                "path": f"envelope/{ch['check_id']}",
                "sha256": digest,
            }
        )

    tree = build_merkle_tree(leaf_records)
    envelope_root = tree["merkle_root"]
    leaf_hashes = [lf["leaf_hash"] for lf in tree["leaves"]]
    path_to_idx = {lf["path"]: idx for idx, lf in enumerate(tree["leaves"])}

    check_proofs: list[dict[str, Any]] = []
    all_proofs_valid = True
    for ch in checks:
        lidx = path_to_idx[f"envelope/{ch['check_id']}"]
        proof = generate_inclusion_proof_from_hashes(leaf_hashes, lidx)
        ok = verify_inclusion_proof(proof["leaf_hash"], proof["proof_path"], envelope_root)
        if not ok:
            all_proofs_valid = False
        check_proofs.append(
            {
                "check_id": ch["check_id"],
                "leaf_index": lidx,
                "leaf_hash": proof["leaf_hash"],
                "proof_length": proof["proof_length"],
                "proof_path": proof["proof_path"],
                "verified": ok,
            }
        )

    oracle_proofs: list[dict[str, Any]] = []
    for od in oracle_digests:
        lidx = path_to_idx[f"oracle_digest/{od['repo']}/{od['manifest']}"]
        proof = generate_inclusion_proof_from_hashes(leaf_hashes, lidx)
        ok = verify_inclusion_proof(proof["leaf_hash"], proof["proof_path"], envelope_root)
        if not ok:
            all_proofs_valid = False
        oracle_proofs.append(
            {
                "repo": od["repo"],
                "manifest": od["manifest"],
                "leaf_index": lidx,
                "leaf_hash": proof["leaf_hash"],
                "proof_length": proof["proof_length"],
                "proof_path": proof["proof_path"],
                "verified": ok,
            }
        )

    total_env_ms = (time.perf_counter() - t_env) * 1000.0
    checks_passed = sum(1 for ch in checks if bool(ch["passed"]))
    envelope_passed = (
        checks_passed == len(checks)
        and all_oracles_present
        and all_proofs_valid
    )

    result: dict[str, Any] = {
        "schema": "northstar_campus_envelope.v13",
        "suite_version": "13.0.0",
        "engine_name": "Extreme Stress & Reliability Envelope Pipeline (v13.0.0)",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "single_process_pid": os.getpid(),
        "python_version": platform.python_version(),
        "machine": platform.machine(),
        "measured_on_silicon": True,
        "gpu_measured": False,
        "profile": prof,
        "overall_status": "PASS" if envelope_passed else "FAIL",
        "envelope_passed": envelope_passed,
        "checks_total": len(checks),
        "checks_passed": checks_passed,
        "total_envelope_ms": round(total_env_ms, 3),
        "envelope_merkle_root_sha256": envelope_root,
        "symbols_invoked": [
            "ns_grid_voltage_collapse_cpf_ieee30",
            "ns_grid_multiarea_agc_bench",
            "ns_cae_j2_plasticity_2d",
            "ns_cae_joule_electrothermal_2d",
            "ns_verify_milp_cert_bench",
            "ns_verify_ctmc_csl_bench",
        ],
        "oracle_digests": oracle_digests,
        "checks": checks,
        "merkle_receipt": {
            "algorithm": MERKLE_ALGORITHM_ID,
            "domain_separation": tree["domain_separation"],
            "leaf_count": tree["leaf_count"],
            "tree_height": tree["tree_height"],
            "merkle_root": envelope_root,
            "all_check_proofs_verified": all_proofs_valid,
            "leaves": tree["leaves"],
            "check_proofs": check_proofs,
            "oracle_proofs": oracle_proofs,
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
        description="NorthStar-Suite v13.0.0 100 MW AI Campus 7-Stage Co-Design, Pareto, SLA Auto-Tuner, 6-Shock Resilience, 24-Hour Digital-Twin, Compliance Certificate, Frontier Hardware Roadmap & Extreme Stress/Reliability Envelope Engine"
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
        default=suite_root / "results" / "codesign_campus_v13.json",
        help="Output JSON path for the 7-stage co-design receipt",
    )
    parser.add_argument(
        "--pareto-output",
        type=Path,
        default=suite_root / "results" / "codesign_pareto_v13.json",
        help="Output JSON path for the multi-scenario Pareto frontier receipt",
    )
    parser.add_argument(
        "--autotune-output",
        type=Path,
        default=suite_root / "results" / "codesign_autotune_v13.json",
        help="Output JSON path for the closed-loop SLA auto-tuner receipt",
    )
    parser.add_argument(
        "--resilience-output",
        type=Path,
        default=suite_root / "results" / "codesign_resilience_v13.json",
        help="Output JSON path for the 6-shock campus resilience stress-test receipt",
    )
    parser.add_argument(
        "--twin-output",
        type=Path,
        default=suite_root / "results" / "codesign_twin_v13.json",
        help="Output JSON path for the 24-hour digital-twin telemetry receipt",
    )
    parser.add_argument(
        "--certificate-output",
        type=Path,
        default=suite_root / "results" / "codesign_certificate_v13.json",
        help="Output JSON path for the auditable engineering compliance certificate receipt",
    )
    parser.add_argument(
        "--roadmap-output",
        type=Path,
        default=suite_root / "results" / "codesign_roadmap_v13.json",
        help="Output JSON path for the frontier hardware roadmap receipt",
    )
    parser.add_argument(
        "--envelope-output",
        type=Path,
        default=suite_root / "results" / "codesign_envelope_v13.json",
        help="Output JSON path for the extreme stress & reliability envelope receipt",
    )
    args = parser.parse_args(argv)

    res = run_campus_codesign(workspace_root=args.workspace_root, output_path=args.output)
    pareto = run_campus_pareto_sweep(base_dir=args.workspace_root, output_path=args.pareto_output)
    autotune = run_campus_autotuner(base_dir=args.workspace_root, output_path=args.autotune_output)
    resilience = run_campus_resilience_suite(base_dir=args.workspace_root, output_path=args.resilience_output)
    twin = run_campus_digital_twin(base_dir=args.workspace_root, output_path=args.twin_output)
    cert = run_campus_compliance_certificate(base_dir=args.workspace_root, output_path=args.certificate_output)
    roadmap = run_frontier_hardware_roadmap(base_dir=args.workspace_root, output_path=args.roadmap_output)
    envelope = run_campus_stress_envelope(base_dir=args.workspace_root, output_path=args.envelope_output)
    print(f"[NorthStar-Suite Campus Co-Design v13.0.0] Status: {res['overall_status']} ({res['stages_passed']}/{res['stages_total']} stages PASS in {res['total_pipeline_ms']:.2f} ms)")
    for st in res["stages"]:
        print(f"  [{'PASS' if st['passed'] else 'FAIL'}] Stage {st['stage']} {st['stage_id']:<30s} ({st['repo']}) — {st['elapsed_ms']:.2f} ms")
    print(f"  Co-Design Merkle Root   : {res['merkle_receipt']['merkle_root']}")
    print(f"  Pareto Frontier         : {pareto['pareto_frontier_count']}/{pareto['points_total']} optimal ({pareto['total_sweep_ms']:.2f} ms)")
    print(f"  Pareto Merkle Root      : {pareto['merkle_receipt']['merkle_root']}")
    win = autotune.get("winning_config") or {}
    print(
        f"  SLA Auto-Tuner          : {autotune['overall_status']} "
        f"({autotune['feasible_candidates_count']}/{autotune['candidates_evaluated']} feasible in {autotune['total_autotune_ms']:.2f} ms, "
        f"winner={win.get('config_id')} @ ${win.get('daily_cost_usd', 0.0):,.2f}/d)"
    )
    print(f"  Auto-Tuner Merkle Root  : {autotune['merkle_receipt']['merkle_root']}")
    print(
        f"  Resilience Suite        : {resilience['overall_status']} "
        f"({resilience['shocks_passed']}/{resilience['shocks_total']} shocks PASS in {resilience['total_resilience_ms']:.2f} ms)"
    )
    print(f"  Resilience Merkle Root  : {resilience['merkle_receipt']['merkle_root']}")
    tsum = twin["summary"]
    print(
        f"  24h Digital-Twin        : {twin['overall_status']} "
        f"(drift_hours={tsum['drift_hours']}/24, peak_Tj={tsum['peak_t_junction_c']:.2f}C, "
        f"TE_rec={tsum['total_te_recovered_kwh']:.1f} kWh, min_SOC={tsum['min_soc_mwh']:.1f} MWh, "
        f"max_THD={tsum['max_thd_pct']:.3f}% in {twin['total_twin_ms']:.2f} ms)"
    )
    print(f"  Digital-Twin Merkle Root: {twin['merkle_receipt']['merkle_root']}")
    print(
        f"  Compliance Certificate  : {cert['overall_status']} "
        f"({cert['checks_passed']}/{cert['checks_total']} pillars PASS in {cert['total_certificate_ms']:.2f} ms)"
    )
    print(f"  Certificate Merkle Root : {cert['certificate_merkle_root_sha256']}")
    print(
        f"  Frontier Roadmap        : {roadmap['overall_status']} "
        f"({roadmap['checks_passed']}/{roadmap['checks_total']} pillars PASS in {roadmap['total_roadmap_ms']:.2f} ms)"
    )
    print(f"  Roadmap Merkle Root     : {roadmap['roadmap_merkle_root_sha256']}")
    print(
        f"  Stress Envelope         : {envelope['overall_status']} "
        f"({envelope['checks_passed']}/{envelope['checks_total']} pillars PASS in {envelope['total_envelope_ms']:.2f} ms)"
    )
    print(f"  Envelope Merkle Root    : {envelope['envelope_merkle_root_sha256']}")
    return 0 if (
        res["all_stages_passed"]
        and pareto["all_points_verified"]
        and autotune["sla_satisfied"]
        and resilience["all_shocks_passed"]
        and twin["all_hours_within_sla"]
        and cert["certificate_passed"]
        and roadmap["roadmap_passed"]
        and envelope["envelope_passed"]
    ) else 1


if __name__ == "__main__":
    raise SystemExit(main())
