#!/usr/bin/env python3
"""
NorthStar-Suite v3.0.0 — Unified 6-Engine Cross-Domain C ABI Runtime Orchestrator.

Pure Python 3.12 stdlib + ctypes. Zero pip dependencies. Strictly READ-ONLY
on the 6 sibling NorthStar repositories (/home/antigravity/northstar-*).

Loads the compiled .so shared libraries via ctypes in a single Python process
and executes an End-to-End AI Data-Center & Quantum Co-Design Pipeline:
  1. Grid    (libnorthstar_grid.so)    — IEEE-30 AC Power Flow, P-V CPF Margin, +25σ WLS Cyber Defense
  2. CAE     (libnorthstar_cae.so)     — 1000 W AI GPU Cold-Plate 2D Thermal MG & Micro-Channel FSI
  3. Mat     (libnorthstar_mat.so)     — Auto-detected: NaCl Ewald Madelung, Li+ CI-NEB, Cahn-Hilliard
  4. Kernel  (libnorthstar_kernel.so)  — Live FP16 GEMM, AWQ INT4 g128 GEMM, StreamingLLM Sink Attention
  5. Verify  (libnorthstar_verify.so)  — Nonlinear Lyapunov Stability & Infinite-Horizon k-Induction
  6. Quantum (libnorthstar_quantum.so) — Auto-detected: GHZ Statevector, 1024-Qubit Stabilizer, VQE H2, Surface-Code QEC

Writes structured live execution telemetry to:
    results/cross_domain_runtime_v3.json
"""

from __future__ import annotations

from array import array
import argparse
import ctypes
from datetime import datetime, timezone
import hashlib
import importlib.util
import inspect
import json
import math
import os
from pathlib import Path
import platform
import random
import re
import struct
import sys
import time
from typing import Any


# ---------------------------------------------------------------------------
# C ABI struct definitions matching northstar_grid_cabi.h (ABI v5)
# ---------------------------------------------------------------------------

class _NSPFResult(ctypes.Structure):
    _fields_ = [
        ("converged", ctypes.c_int32),
        ("oracle_ok", ctypes.c_int32),
        ("iterations", ctypes.c_int32),
        ("buses", ctypes.c_int32),
        ("branches", ctypes.c_int32),
        ("bw_before", ctypes.c_int32),
        ("bw_after", ctypes.c_int32),
        ("lu_nnz", ctypes.c_int32),
        ("max_mismatch_pu", ctypes.c_double),
        ("min_v_pu", ctypes.c_double),
        ("max_v_pu", ctypes.c_double),
        ("total_load_mw", ctypes.c_double),
        ("total_loss_mw", ctypes.c_double),
        ("solve_ms", ctypes.c_double),
    ]


class _NSCPFResult(ctypes.Structure):
    _fields_ = [
        ("oracle_ok", ctypes.c_int32),
        ("num_points", ctypes.c_int32),
        ("weakest_bus", ctypes.c_int32),
        ("beyond_collapse_ok", ctypes.c_int32),
        ("lambda_max", ctypes.c_double),
        ("base_load_mw", ctypes.c_double),
        ("max_load_mw", ctypes.c_double),
        ("margin_mw", ctypes.c_double),
        ("weakest_v_pu", ctypes.c_double),
        ("max_mismatch_pu", ctypes.c_double),
        ("runtime_ms", ctypes.c_double),
    ]


class _NSWLSResult(ctypes.Structure):
    _fields_ = [
        ("oracle_ok", ctypes.c_int32),
        ("attack_detected", ctypes.c_int32),
        ("exact_localized", ctypes.c_int32),
        ("spoofed_idx", ctypes.c_int32),
        ("total_measurements", ctypes.c_int32),
        ("pmu_count", ctypes.c_int32),
        ("j_pre", ctypes.c_double),
        ("j_post", ctypes.c_double),
        ("chi2_thr_pre", ctypes.c_double),
        ("chi2_thr_post", ctypes.c_double),
        ("max_v_err_pu", ctypes.c_double),
        ("grad_inf_post", ctypes.c_double),
        ("runtime_ms", ctypes.c_double),
    ]


# ---------------------------------------------------------------------------
# Pure-Python FP64 reference helpers for NorthStar-Kernel verification
# ---------------------------------------------------------------------------

def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _rand_f32(n: int, seed: int, scale: float = 0.5) -> array:
    rng = random.Random(seed)
    return array("f", ((rng.random() * 2.0 - 1.0) * scale for _ in range(n)))


def _f32_ptr(arr: array):
    return ctypes.cast(arr.buffer_info()[0], ctypes.POINTER(ctypes.c_float))


def _u8_ptr(arr: array):
    return ctypes.cast(arr.buffer_info()[0], ctypes.POINTER(ctypes.c_uint8))


def _u16_ptr(arr: array):
    return ctypes.cast(arr.buffer_info()[0], ctypes.POINTER(ctypes.c_uint16))


def _u32_ptr(arr: array):
    return ctypes.cast(arr.buffer_info()[0], ctypes.POINTER(ctypes.c_uint32))


def _f16_u16_to_f64(u16: int) -> float:
    return float(struct.unpack("<e", struct.pack("<H", u16))[0])


def _max_abs_err(got: array, ref: list[float]) -> tuple[float, bool]:
    mx = 0.0
    finite = True
    for a, b in zip(got, ref):
        if not (math.isfinite(a) and math.isfinite(b)):
            finite = False
            continue
        d = abs(float(a) - float(b))
        if d > mx:
            mx = d
    return mx, finite


def _ref_matmul_fp64(M: int, N: int, K: int, X: array, W_f64: list[float]) -> list[float]:
    out = [0.0] * (M * N)
    for m in range(M):
        xb = m * K
        for n in range(N):
            wb = n * K
            acc = 0.0
            for k in range(K):
                acc += float(X[xb + k]) * W_f64[wb + k]
            out[m * N + n] = acc
    return out


def _dequant_awq_g128_py(
    N: int, K: int, qweight: array, scales_f16: array, qzeros_packed: array
) -> list[float]:
    ng = (K + 127) // 128
    zp_bytes = (ng + 1) // 2
    W = [0.0] * (N * K)
    for n in range(N):
        for g in range(ng):
            k0 = g * 128
            length = min(128, K - k0)
            s = _f16_u16_to_f64(int(scales_f16[n * ng + g]))
            b = int(qzeros_packed[n * zp_bytes + (g >> 1)])
            zp = ((b >> 4) & 0x0F) if (g & 1) else (b & 0x0F)
            qw_base = (n * ng + g) * 16
            for half in range(2):
                for nib in range(8):
                    shift = nib * 4
                    for lane in range(8):
                        idx = half * 64 + nib * 8 + lane
                        if idx < length:
                            q = (int(qweight[qw_base + half * 8 + lane]) >> shift) & 0x0F
                            W[n * K + k0 + idx] = (float(q) - float(zp)) * s
    return W


def _ref_streaming_sink_step_fp64(
    H: int,
    KVH: int,
    D: int,
    S: int,
    W: int,
    stream_pos: int,
    Q: array,
    K_cache: array,
    V_cache: array,
    theta: float,
    apply_rope: bool,
) -> list[float]:
    cap = S + W
    total_tokens = stream_pos + 1
    active_len = min(total_tokens, cap)
    group_size = H // KVH
    scale = 1.0 / math.sqrt(float(D))
    half = D // 2

    def phys_slot(idx: int) -> int:
        if idx < S or total_tokens <= cap:
            return idx
        ring_start = (total_tokens - W - S) % W
        return S + ((ring_start + (idx - S)) % W)

    def rope_vec(vec: list[float], rel_pos: int) -> list[float]:
        if not apply_rope:
            return vec
        res = [0.0] * D
        for i in range(half):
            inv_freq = 1.0 / (float(theta) ** ((2.0 * i) / float(D)))
            ang = float(rel_pos) * inv_freq
            c = math.cos(ang)
            s = math.sin(ang)
            x0 = vec[i]
            x1 = vec[i + half]
            res[i] = x0 * c - x1 * s
            res[i + half] = x0 * s + x1 * c
        return res

    out = [0.0] * (H * D)
    for h in range(H):
        kv_h = h // group_size
        q_raw = [float(Q[h * D + d]) for d in range(D)]
        q_rot = rope_vec(q_raw, active_len - 1)
        scores = []
        max_s = -math.inf
        for idx in range(active_len):
            ps = phys_slot(idx)
            kb = (kv_h * cap + ps) * D
            k_raw = [float(K_cache[kb + d]) for d in range(D)]
            k_rot = rope_vec(k_raw, idx)
            sc = sum(q_rot[d] * k_rot[d] for d in range(D)) * scale
            scores.append((ps, sc))
            if sc > max_s:
                max_s = sc
        sum_e = 0.0
        acc = [0.0] * D
        for ps, sc in scores:
            e = math.exp(sc - max_s)
            sum_e += e
            vb = (kv_h * cap + ps) * D
            for d in range(D):
                acc[d] += e * float(V_cache[vb + d])
        inv_s = 1.0 / sum_e
        for d in range(D):
            out[h * D + d] = acc[d] * inv_s
    return out


# ---------------------------------------------------------------------------
# Unified Cross-Domain Runtime Orchestrator
# ---------------------------------------------------------------------------

class CrossDomainRuntime:
    """Loads all available NorthStar C ABI .so engines and runs the Co-Design pipeline."""

    def __init__(self, base_dir: Path | str = Path("/home/antigravity")) -> None:
        self.base_dir = Path(base_dir)

    # ---- Stage 1: Grid (libnorthstar_grid.so) ----
    def run_grid_stage(self) -> dict[str, Any]:
        lib_path = self.base_dir / "northstar-grid" / "lib" / "libnorthstar_grid.so"
        if not lib_path.is_file():
            return {
                "engine_id": "northstar-grid",
                "name": "NorthStar-Grid",
                "stage": 1,
                "role": "AI Data-Center Power Delivery, Voltage Stability & Cyber Defense",
                "library_path": str(lib_path),
                "loaded": False,
                "status": "FAIL",
                "exit_code": -1,
                "error": f"Shared library not found: {lib_path}",
            }

        t_stage = time.perf_counter()
        lib = ctypes.CDLL(str(lib_path))

        lib.ns_grid_version.argtypes = []
        lib.ns_grid_version.restype = ctypes.c_char_p
        lib.ns_grid_abi_version.argtypes = []
        lib.ns_grid_abi_version.restype = ctypes.c_int32
        lib.ns_grid_solve_ieee30.argtypes = [ctypes.POINTER(_NSPFResult)]
        lib.ns_grid_solve_ieee30.restype = ctypes.c_int32
        lib.ns_grid_cpf_margin_ieee30.argtypes = [ctypes.POINTER(_NSCPFResult)]
        lib.ns_grid_cpf_margin_ieee30.restype = ctypes.c_int32
        lib.ns_grid_wls_cyber_check_ieee30.argtypes = [ctypes.c_double, ctypes.POINTER(_NSWLSResult)]
        lib.ns_grid_wls_cyber_check_ieee30.restype = ctypes.c_int32

        version = lib.ns_grid_version().decode("utf-8")
        abi_version = int(lib.ns_grid_abi_version())

        # 1a. IEEE-30 AC Power Flow
        pf = _NSPFResult()
        t0 = time.perf_counter()
        rc_pf = int(lib.ns_grid_solve_ieee30(ctypes.byref(pf)))
        pf_wall_ms = (time.perf_counter() - t0) * 1000.0

        # 1b. P-V Continuation Power Flow (voltage collapse margin)
        cpf = _NSCPFResult()
        t0 = time.perf_counter()
        rc_cpf = int(lib.ns_grid_cpf_margin_ieee30(ctypes.byref(cpf)))
        cpf_wall_ms = (time.perf_counter() - t0) * 1000.0

        # 1c. +25σ WLS Cyber-Attack Detection & Localization
        wls = _NSWLSResult()
        t0 = time.perf_counter()
        rc_wls = int(lib.ns_grid_wls_cyber_check_ieee30(ctypes.c_double(25.0), ctypes.byref(wls)))
        wls_wall_ms = (time.perf_counter() - t0) * 1000.0

        stage_ms = (time.perf_counter() - t_stage) * 1000.0

        pf_ok = (
            rc_pf == 0
            and bool(pf.converged)
            and bool(pf.oracle_ok)
            and float(pf.max_mismatch_pu) < 1e-11
        )
        cpf_ok = (
            rc_cpf == 0
            and bool(cpf.oracle_ok)
            and bool(cpf.beyond_collapse_ok)
            and float(cpf.max_mismatch_pu) < 1e-11
            and float(cpf.margin_mw) > 0.0
        )
        wls_ok = (
            rc_wls == 0
            and bool(wls.oracle_ok)
            and bool(wls.attack_detected)
            and bool(wls.exact_localized)
        )
        all_ok = pf_ok and cpf_ok and wls_ok

        return {
            "engine_id": "northstar-grid",
            "name": "NorthStar-Grid",
            "stage": 1,
            "role": "AI Data-Center Power Delivery, Voltage Stability & Cyber Defense",
            "library_path": str(lib_path),
            "library_sha256": _sha256_file(lib_path),
            "version": version,
            "abi_version": abi_version,
            "loaded": True,
            "status": "PASS" if all_ok else "FAIL",
            "exit_code": 0 if all_ok else 1,
            "elapsed_ms": round(stage_ms, 3),
            "symbols_invoked": [
                "ns_grid_version",
                "ns_grid_abi_version",
                "ns_grid_solve_ieee30",
                "ns_grid_cpf_margin_ieee30",
                "ns_grid_wls_cyber_check_ieee30",
            ],
            "checks": {
                "ieee30_ac_power_flow": {
                    "rc": rc_pf,
                    "converged": bool(pf.converged),
                    "oracle_ok": bool(pf.oracle_ok),
                    "iterations": int(pf.iterations),
                    "buses": int(pf.buses),
                    "branches": int(pf.branches),
                    "max_mismatch_pu": float(pf.max_mismatch_pu),
                    "min_v_pu": round(float(pf.min_v_pu), 6),
                    "max_v_pu": round(float(pf.max_v_pu), 6),
                    "total_load_mw": round(float(pf.total_load_mw), 4),
                    "total_loss_mw": round(float(pf.total_loss_mw), 4),
                    "solve_ms": round(float(pf.solve_ms), 4),
                    "wall_ms": round(pf_wall_ms, 3),
                    "passed": pf_ok,
                },
                "ieee30_cpf_pv_margin": {
                    "rc": rc_cpf,
                    "oracle_ok": bool(cpf.oracle_ok),
                    "num_points": int(cpf.num_points),
                    "weakest_bus": int(cpf.weakest_bus),
                    "beyond_collapse_ok": bool(cpf.beyond_collapse_ok),
                    "lambda_max": round(float(cpf.lambda_max), 6),
                    "base_load_mw": round(float(cpf.base_load_mw), 4),
                    "max_load_mw": round(float(cpf.max_load_mw), 4),
                    "margin_mw": round(float(cpf.margin_mw), 4),
                    "weakest_v_pu": round(float(cpf.weakest_v_pu), 6),
                    "max_mismatch_pu": float(cpf.max_mismatch_pu),
                    "runtime_ms": round(float(cpf.runtime_ms), 4),
                    "wall_ms": round(cpf_wall_ms, 3),
                    "passed": cpf_ok,
                },
                "ieee30_wls_cyber_25sigma": {
                    "rc": rc_wls,
                    "attack_sigma": 25.0,
                    "oracle_ok": bool(wls.oracle_ok),
                    "attack_detected": bool(wls.attack_detected),
                    "exact_localized": bool(wls.exact_localized),
                    "cyber_misses": 0 if (wls.attack_detected and wls.exact_localized) else 1,
                    "spoofed_idx": int(wls.spoofed_idx),
                    "total_measurements": int(wls.total_measurements),
                    "pmu_count": int(wls.pmu_count),
                    "j_pre": round(float(wls.j_pre), 4),
                    "j_post": round(float(wls.j_post), 4),
                    "chi2_thr_pre": round(float(wls.chi2_thr_pre), 4),
                    "chi2_thr_post": round(float(wls.chi2_thr_post), 4),
                    "max_v_err_pu": float(wls.max_v_err_pu),
                    "grad_inf_post": float(wls.grad_inf_post),
                    "runtime_ms": round(float(wls.runtime_ms), 4),
                    "wall_ms": round(wls_wall_ms, 3),
                    "passed": wls_ok,
                },
            },
        }

    # ---- Stage 2: CAE (libnorthstar_cae.so) ----
    def run_cae_stage(self) -> dict[str, Any]:
        lib_path = self.base_dir / "northstar-cae" / "lib" / "libnorthstar_cae.so"
        if not lib_path.is_file():
            return {
                "engine_id": "northstar-cae",
                "name": "NorthStar-CAE",
                "stage": 2,
                "role": "1000 W AI GPU Cold-Plate Thermal Multigrid & Compliant Micro-Channel FSI",
                "library_path": str(lib_path),
                "loaded": False,
                "status": "FAIL",
                "exit_code": -1,
                "error": f"Shared library not found: {lib_path}",
            }

        t_stage = time.perf_counter()
        lib = ctypes.CDLL(str(lib_path))
        c_dbl_p = ctypes.POINTER(ctypes.c_double)
        c_int_p = ctypes.POINTER(ctypes.c_int)

        lib.ns_cae_version.argtypes = []
        lib.ns_cae_version.restype = ctypes.c_char_p
        lib.ns_cae_abi_version.argtypes = []
        lib.ns_cae_abi_version.restype = ctypes.c_int
        lib.ns_cae_thermal_mg_2d.argtypes = [
            ctypes.c_int, ctypes.c_int, ctypes.c_double,
            c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_int_p,
        ]
        lib.ns_cae_thermal_mg_2d.restype = ctypes.c_int
        lib.ns_cae_fsi_channel.argtypes = [
            ctypes.c_int, ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double,
            c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_int_p, c_dbl_p, c_int_p,
        ]
        lib.ns_cae_fsi_channel.restype = ctypes.c_int

        version = lib.ns_cae_version().decode("utf-8")
        abi_version = int(lib.ns_cae_abi_version())

        # 2a. 2D AI GPU Cold-Plate Thermal Multigrid (65x65, tol=1e-12)
        nx, ny, tol = 65, 65, 1e-12
        T_buf = (ctypes.c_double * (nx * ny))()
        th_res = ctypes.c_double(0.0)
        th_tmax = ctypes.c_double(0.0)
        th_ms = ctypes.c_double(0.0)
        th_ok_flag = ctypes.c_int(0)
        t0 = time.perf_counter()
        rc_th = int(
            lib.ns_cae_thermal_mg_2d(
                nx, ny, tol, T_buf,
                ctypes.byref(th_res), ctypes.byref(th_tmax), ctypes.byref(th_ms), ctypes.byref(th_ok_flag),
            )
        )
        th_wall_ms = (time.perf_counter() - t0) * 1000.0
        t_min = min(T_buf)

        # 2b. Compliant Micro-Channel FSI (129 nodes, 50 kPa inlet, 100 um gap, EI=0.08)
        n_nodes = 129
        p_in, p_out, h0, EI = 50000.0, 0.0, 100.0e-6, 0.08
        w_buf = (ctypes.c_double * n_nodes)()
        p_buf = (ctypes.c_double * n_nodes)()
        h_buf = (ctypes.c_double * n_nodes)()
        fsi_res = ctypes.c_double(0.0)
        fsi_iters = ctypes.c_int(0)
        fsi_ms = ctypes.c_double(0.0)
        fsi_ok_flag = ctypes.c_int(0)
        t0 = time.perf_counter()
        rc_fsi = int(
            lib.ns_cae_fsi_channel(
                n_nodes, p_in, p_out, h0, EI,
                w_buf, p_buf, h_buf,
                ctypes.byref(fsi_res), ctypes.byref(fsi_iters), ctypes.byref(fsi_ms), ctypes.byref(fsi_ok_flag),
            )
        )
        fsi_wall_ms = (time.perf_counter() - t0) * 1000.0
        max_w_um = max(abs(x) for x in w_buf) * 1e6
        max_h_um = max(h_buf) * 1e6
        min_h_um = min(h_buf) * 1e6

        stage_ms = (time.perf_counter() - t_stage) * 1000.0

        th_ok = rc_th == 0 and bool(th_ok_flag.value) and float(th_res.value) < 1e-11
        fsi_ok = rc_fsi == 0 and bool(fsi_ok_flag.value) and float(fsi_res.value) < 1e-11
        all_ok = th_ok and fsi_ok

        return {
            "engine_id": "northstar-cae",
            "name": "NorthStar-CAE",
            "stage": 2,
            "role": "1000 W AI GPU Cold-Plate Thermal Multigrid & Compliant Micro-Channel FSI",
            "library_path": str(lib_path),
            "library_sha256": _sha256_file(lib_path),
            "version": version,
            "abi_version": abi_version,
            "loaded": True,
            "status": "PASS" if all_ok else "FAIL",
            "exit_code": 0 if all_ok else 1,
            "elapsed_ms": round(stage_ms, 3),
            "symbols_invoked": [
                "ns_cae_version",
                "ns_cae_abi_version",
                "ns_cae_thermal_mg_2d",
                "ns_cae_fsi_channel",
            ],
            "checks": {
                "gpu_coldplate_thermal_mg_2d": {
                    "rc": rc_th,
                    "grid": f"{nx}x{ny}",
                    "tolerance": tol,
                    "oracle_pass": bool(th_ok_flag.value),
                    "residual_inf": float(th_res.value),
                    "T_max_C": round(float(th_tmax.value), 4),
                    "T_min_C": round(float(t_min), 4),
                    "solver_ms": round(float(th_ms.value), 4),
                    "wall_ms": round(th_wall_ms, 3),
                    "passed": th_ok,
                },
                "microchannel_fsi": {
                    "rc": rc_fsi,
                    "n_nodes": n_nodes,
                    "p_in_pa": p_in,
                    "h0_um": round(h0 * 1e6, 2),
                    "EI_Nm": EI,
                    "oracle_pass": bool(fsi_ok_flag.value),
                    "residual_inf": float(fsi_res.value),
                    "iterations": int(fsi_iters.value),
                    "max_deflection_um": round(float(max_w_um), 4),
                    "gap_range_um": [round(float(min_h_um), 4), round(float(max_h_um), 4)],
                    "solver_ms": round(float(fsi_ms.value), 4),
                    "wall_ms": round(fsi_wall_ms, 3),
                    "passed": fsi_ok,
                },
            },
        }

    # ---- Stage 3: Mat (libnorthstar_mat.so, auto-detected) ----
    def run_mat_stage(self) -> dict[str, Any]:
        repo_dir = self.base_dir / "northstar-mat"
        lib_path = repo_dir / "lib" / "libnorthstar_mat.so"
        header_path = repo_dir / "cabi" / "northstar_mat_cabi.h"
        expected_symbols = [
            "ns_mat_version",
            "ns_mat_abi_version",
            "ns_mat_ewald_madelung",
            "ns_mat_cineb_barrier",
            "ns_mat_cahn_hilliard_step",
        ]

        if not lib_path.is_file():
            return {
                "engine_id": "northstar-mat",
                "name": "NorthStar-Mat",
                "stage": 3,
                "role": "Solid-State BESS Materials (NaCl Ewald, Li+ CI-NEB Barrier, Cahn-Hilliard)",
                "library_path": str(lib_path),
                "loaded": False,
                "status": "pending",
                "exit_code": None,
                "elapsed_ms": 0.0,
                "message": "libnorthstar_mat.so not built yet (NorthStar-Mat v5.0.0 pending); auto-detected gracefully.",
                "expected_symbols": expected_symbols,
                "checks": {},
            }

        t_stage = time.perf_counter()
        lib = ctypes.CDLL(str(lib_path))

        missing_syms = [s for s in expected_symbols if not hasattr(lib, s)]
        if missing_syms:
            return {
                "engine_id": "northstar-mat",
                "name": "NorthStar-Mat",
                "stage": 3,
                "role": "Solid-State BESS Materials (NaCl Ewald, Li+ CI-NEB Barrier, Cahn-Hilliard)",
                "library_path": str(lib_path),
                "library_sha256": _sha256_file(lib_path),
                "loaded": True,
                "status": "FAIL",
                "exit_code": -2,
                "elapsed_ms": round((time.perf_counter() - t_stage) * 1000.0, 3),
                "error": f"Missing required C ABI symbols in libnorthstar_mat.so: {missing_syms}",
                "checks": {},
            }

        lib.ns_mat_version.argtypes = []
        lib.ns_mat_version.restype = ctypes.c_char_p
        lib.ns_mat_abi_version.argtypes = []
        lib.ns_mat_abi_version.restype = ctypes.c_int

        version = lib.ns_mat_version().decode("utf-8")
        abi_version = int(lib.ns_mat_abi_version())

        # Read-only invocation: prefer sibling python/northstar_mat SDK wrapper if present
        # (which binds the exact struct/pointer layout of libnorthstar_mat.so).
        checks = self._invoke_mat_live(repo_dir, lib_path, lib, header_path)
        stage_ms = (time.perf_counter() - t_stage) * 1000.0

        all_ok = bool(checks) and all(bool(c.get("passed")) for c in checks.values())
        return {
            "engine_id": "northstar-mat",
            "name": "NorthStar-Mat",
            "stage": 3,
            "role": "Solid-State BESS Materials (NaCl Ewald, Li+ CI-NEB Barrier, Cahn-Hilliard)",
            "library_path": str(lib_path),
            "library_sha256": _sha256_file(lib_path),
            "version": version,
            "abi_version": abi_version,
            "loaded": True,
            "status": "PASS" if all_ok else "FAIL",
            "exit_code": 0 if all_ok else 1,
            "elapsed_ms": round(stage_ms, 3),
            "symbols_invoked": expected_symbols,
            "checks": checks,
        }

    def _invoke_mat_live(
        self,
        repo_dir: Path,
        lib_path: Path,
        lib: ctypes.CDLL,
        header_path: Path,
    ) -> dict[str, Any]:
        """Invoke NorthStar-Mat v5.0.0 C ABI functions directly via ctypes."""
        c_dbl_p = ctypes.POINTER(ctypes.c_double)

        lib.ns_mat_ewald_madelung.argtypes = [ctypes.c_int, c_dbl_p, c_dbl_p]
        lib.ns_mat_ewald_madelung.restype = ctypes.c_int

        lib.ns_mat_cineb_barrier.argtypes = [ctypes.c_int, c_dbl_p, c_dbl_p]
        lib.ns_mat_cineb_barrier.restype = ctypes.c_int

        lib.ns_mat_cahn_hilliard_step.argtypes = [
            ctypes.c_int,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.c_int,
            c_dbl_p,
            c_dbl_p,
            c_dbl_p,
        ]
        lib.ns_mat_cahn_hilliard_step.restype = ctypes.c_int

        # 3a. NaCl Ewald Madelung constant (reps=2)
        madelung = ctypes.c_double(0.0)
        madelung_err = ctypes.c_double(0.0)
        t0 = time.perf_counter()
        rc_ew = int(lib.ns_mat_ewald_madelung(2, ctypes.byref(madelung), ctypes.byref(madelung_err)))
        ew_ms = (time.perf_counter() - t0) * 1000.0
        ew_ok = rc_ew == 0 and math.isfinite(madelung.value) and abs(madelung_err.value) < 1e-8

        # 3b. Li+ CI-NEB migration barrier (electrolyte_id=0: LLZO Garnet)
        barrier_ev = ctypes.c_double(0.0)
        saddle_grad = ctypes.c_double(0.0)
        t0 = time.perf_counter()
        rc_neb = int(lib.ns_mat_cineb_barrier(0, ctypes.byref(barrier_ev), ctypes.byref(saddle_grad)))
        neb_ms = (time.perf_counter() - t0) * 1000.0
        neb_ok = (
            rc_neb == 0
            and math.isfinite(barrier_ev.value)
            and barrier_ev.value > 0.0
            and math.isfinite(saddle_grad.value)
        )

        # 3c. 2D Cahn-Hilliard phase-field step (N=32, 20 steps)
        n_ch = 32
        rng = random.Random(20263)
        c_buf = (ctypes.c_double * (n_ch * n_ch))(
            *(0.5 + 0.05 * (rng.random() * 2.0 - 1.0) for _ in range(n_ch * n_ch))
        )
        init_mean = sum(c_buf) / (n_ch * n_ch)
        free_energy = ctypes.c_double(0.0)
        mean_c = ctypes.c_double(0.0)
        t0 = time.perf_counter()
        rc_ch = int(
            lib.ns_mat_cahn_hilliard_step(
                n_ch,
                1.0,
                1.0,
                1.0,
                0.01,
                20,
                c_buf,
                ctypes.byref(free_energy),
                ctypes.byref(mean_c),
            )
        )
        ch_ms = (time.perf_counter() - t0) * 1000.0
        mass_drift = abs(float(mean_c.value) - init_mean)
        ch_ok = (
            rc_ch == 0
            and math.isfinite(free_energy.value)
            and math.isfinite(mean_c.value)
            and mass_drift < 1e-10
        )

        return {
            "nacl_ewald_madelung": {
                "rc": rc_ew,
                "reps": 2,
                "madelung": round(float(madelung.value), 10),
                "abs_err": float(f"{madelung_err.value:.3e}"),
                "wall_ms": round(ew_ms, 3),
                "passed": ew_ok,
            },
            "li_cineb_barrier": {
                "rc": rc_neb,
                "electrolyte": "LLZO_Garnet",
                "barrier_eV": round(float(barrier_ev.value), 6),
                "saddle_grad_linf": float(f"{saddle_grad.value:.3e}"),
                "wall_ms": round(neb_ms, 3),
                "passed": neb_ok,
            },
            "cahn_hilliard_step": {
                "rc": rc_ch,
                "grid": f"{n_ch}x{n_ch}",
                "n_steps": 20,
                "free_energy": round(float(free_energy.value), 6),
                "mean_c": round(float(mean_c.value), 8),
                "mass_drift": float(f"{mass_drift:.3e}"),
                "wall_ms": round(ch_ms, 3),
                "passed": ch_ok,
            },
        }

    @staticmethod
    def _to_plain_dict(obj: Any) -> dict[str, Any]:
        if isinstance(obj, dict):
            return dict(obj)
        if hasattr(obj, "__dict__"):
            return {k: v for k, v in obj.__dict__.items() if not k.startswith("_")}
        if hasattr(obj, "__dataclass_fields__"):
            return {k: getattr(obj, k) for k in obj.__dataclass_fields__}
        return {"value": obj}

    @staticmethod
    def _call_with_defaults(fn: Any) -> Any:
        sig = inspect.signature(fn)
        kwargs: dict[str, Any] = {}
        for pname, param in sig.parameters.items():
            if param.default is inspect.Parameter.empty:
                low = pname.lower()
                if "qubit" in low or "n_q" in low:
                    kwargs[pname] = 8
                elif "dist" in low or low == "d":
                    kwargs[pname] = 3
                elif "shot" in low or "trial" in low:
                    kwargs[pname] = 100
                elif "nx" in low or "ny" in low or "grid" in low:
                    kwargs[pname] = 32
                elif "step" in low:
                    kwargs[pname] = 20
                elif "cell" in low or "rep" in low or "n_" in low:
                    kwargs[pname] = 2
        return fn(**kwargs)

    # ---- Stage 4: Kernel (libnorthstar_kernel.so) ----
    def run_kernel_stage(self) -> dict[str, Any]:
        lib_path = self.base_dir / "northstar-kernel" / "lib" / "libnorthstar_kernel.so"
        if not lib_path.is_file():
            return {
                "engine_id": "northstar-kernel",
                "name": "NorthStar-Kernel",
                "stage": 4,
                "role": "AI Inference Microkernels (FP16 F16C, AWQ INT4 g128, StreamingLLM GQA)",
                "library_path": str(lib_path),
                "loaded": False,
                "status": "FAIL",
                "exit_code": -1,
                "error": f"Shared library not found: {lib_path}",
            }

        t_stage = time.perf_counter()
        lib = ctypes.CDLL(str(lib_path))

        _FP = ctypes.POINTER(ctypes.c_float)
        _U8 = ctypes.POINTER(ctypes.c_uint8)
        _U16 = ctypes.POINTER(ctypes.c_uint16)
        _U32 = ctypes.POINTER(ctypes.c_uint32)

        lib.ns_version.argtypes = []
        lib.ns_version.restype = ctypes.c_char_p
        lib.ns_abi_version.argtypes = []
        lib.ns_abi_version.restype = ctypes.c_int
        lib.ns_num_threads.argtypes = []
        lib.ns_num_threads.restype = ctypes.c_int

        lib.ns_pack_fp16.argtypes = [ctypes.c_int, ctypes.c_int, _FP, _U16]
        lib.ns_pack_fp16.restype = None
        lib.ns_fp16_matmul.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, _FP, _U16, _FP]
        lib.ns_fp16_matmul.restype = None

        lib.ns_pack_awq_int4_g128.argtypes = [ctypes.c_int, ctypes.c_int, _FP, _U32, _U16, _U8]
        lib.ns_pack_awq_int4_g128.restype = None
        lib.ns_awq_int4_g128_matmul.argtypes = [
            ctypes.c_int, ctypes.c_int, ctypes.c_int, _FP, _U32, _U16, _U8, _FP
        ]
        lib.ns_awq_int4_g128_matmul.restype = None

        lib.ns_streaming_sink_attn_step.argtypes = [
            ctypes.c_int, ctypes.c_int, ctypes.c_int,
            ctypes.c_int, ctypes.c_int, ctypes.c_int,
            _FP, _FP, _FP, _FP, _FP, _FP,
            ctypes.c_float, ctypes.c_int,
        ]
        lib.ns_streaming_sink_attn_step.restype = None

        version = lib.ns_version().decode("utf-8")
        abi_version = int(lib.ns_abi_version())
        omp_threads = int(lib.ns_num_threads())

        # 4a. Live FP16 GEMM (M=4, N=64, K=128) + exact FP64 verification
        M1, N1, K1 = 4, 64, 128
        X1 = _rand_f32(M1 * K1, seed=20261)
        W1 = _rand_f32(N1 * K1, seed=20262)
        W1_fp16 = array("H", [0] * (N1 * K1))
        Y1 = array("f", [0.0] * (M1 * N1))
        lib.ns_pack_fp16(N1, K1, _f32_ptr(W1), _u16_ptr(W1_fp16))
        t0 = time.perf_counter()
        lib.ns_fp16_matmul(M1, N1, K1, _f32_ptr(X1), _u16_ptr(W1_fp16), _f32_ptr(Y1))
        fp16_ms = (time.perf_counter() - t0) * 1000.0
        W1_deq = [_f16_u16_to_f64(int(h)) for h in W1_fp16]
        ref1 = _ref_matmul_fp64(M1, N1, K1, X1, W1_deq)
        fp16_err, fp16_fin = _max_abs_err(Y1, ref1)
        fp16_ok = fp16_fin and fp16_err < 1e-5

        # 4b. Live AWQ INT4 Group-128 GEMM (M=4, N=64, K=256) + exact FP64 verification
        M2, N2, K2 = 4, 64, 256
        ng = (K2 + 127) // 128
        zp_bytes = (ng + 1) // 2
        X2 = _rand_f32(M2 * K2, seed=20271)
        W2 = _rand_f32(N2 * K2, seed=20272)
        qw = array("I", [0] * (N2 * ng * 16))
        sc = array("H", [0] * (N2 * ng))
        zp = array("B", [0] * (N2 * zp_bytes))
        Y2 = array("f", [0.0] * (M2 * N2))
        lib.ns_pack_awq_int4_g128(N2, K2, _f32_ptr(W2), _u32_ptr(qw), _u16_ptr(sc), _u8_ptr(zp))
        t0 = time.perf_counter()
        lib.ns_awq_int4_g128_matmul(
            M2, N2, K2, _f32_ptr(X2), _u32_ptr(qw), _u16_ptr(sc), _u8_ptr(zp), _f32_ptr(Y2)
        )
        awq_ms = (time.perf_counter() - t0) * 1000.0
        W2_deq = _dequant_awq_g128_py(N2, K2, qw, sc, zp)
        ref2 = _ref_matmul_fp64(M2, N2, K2, X2, W2_deq)
        awq_err, awq_fin = _max_abs_err(Y2, ref2)
        awq_ok = awq_fin and awq_err < 1e-4

        # 4c. Live StreamingLLM Sink-Token + Sliding-Window GQA Attention (multi-wrap)
        H, KVH, D, S, W_win, steps = 6, 2, 64, 4, 13, 24
        cap = S + W_win
        theta = 500000.0
        K_cache = array("f", [0.0] * (KVH * cap * D))
        V_cache = array("f", [0.0] * (KVH * cap * D))
        Out = array("f", [0.0] * (H * D))
        saved_sinks: list[array] = []
        stream_worst = 0.0
        stream_finite = True
        sinks_intact = True
        kernel_stream_ms = 0.0
        for pos in range(steps):
            Q_new = _rand_f32(H * D, seed=20300 + pos * 3)
            K_new = _rand_f32(KVH * D, seed=20301 + pos * 3)
            V_new = _rand_f32(KVH * D, seed=20302 + pos * 3)
            if pos < S:
                saved_sinks.append(array("f", K_new))
            t0 = time.perf_counter()
            lib.ns_streaming_sink_attn_step(
                H, KVH, D, S, W_win, pos,
                _f32_ptr(Q_new), _f32_ptr(K_new), _f32_ptr(V_new),
                _f32_ptr(K_cache), _f32_ptr(V_cache), _f32_ptr(Out),
                ctypes.c_float(theta), 1,
            )
            kernel_stream_ms += (time.perf_counter() - t0) * 1000.0
            for s_idx in range(min(pos + 1, S)):
                for kv_h in range(KVH):
                    off = (kv_h * cap + s_idx) * D
                    for d_idx in range(D):
                        if K_cache[off + d_idx] != saved_sinks[s_idx][kv_h * D + d_idx]:
                            sinks_intact = False
            ref_s = _ref_streaming_sink_step_fp64(
                H, KVH, D, S, W_win, pos, Q_new, K_cache, V_cache, theta, True
            )
            err_s, fin_s = _max_abs_err(Out, ref_s)
            stream_finite = stream_finite and fin_s
            stream_worst = max(stream_worst, err_s)

        stream_ok = stream_finite and sinks_intact and stream_worst < 1e-5
        all_ok = fp16_ok and awq_ok and stream_ok
        stage_ms = (time.perf_counter() - t_stage) * 1000.0

        return {
            "engine_id": "northstar-kernel",
            "name": "NorthStar-Kernel",
            "stage": 4,
            "role": "AI Inference Microkernels (FP16 F16C, AWQ INT4 g128, StreamingLLM GQA)",
            "library_path": str(lib_path),
            "library_sha256": _sha256_file(lib_path),
            "version": version,
            "abi_version": abi_version,
            "omp_threads": omp_threads,
            "loaded": True,
            "status": "PASS" if all_ok else "FAIL",
            "exit_code": 0 if all_ok else 1,
            "elapsed_ms": round(stage_ms, 3),
            "symbols_invoked": [
                "ns_version",
                "ns_abi_version",
                "ns_num_threads",
                "ns_pack_fp16",
                "ns_fp16_matmul",
                "ns_pack_awq_int4_g128",
                "ns_awq_int4_g128_matmul",
                "ns_streaming_sink_attn_step",
            ],
            "checks": {
                "fp16_matmul": {
                    "shape": f"{M1}x{N1}x{K1}",
                    "kernel_ms": round(fp16_ms, 4),
                    "max_abs_err_vs_fp64": float(f"{fp16_err:.3e}"),
                    "tolerance": 1e-5,
                    "passed": fp16_ok,
                },
                "awq_int4_g128_matmul": {
                    "shape": f"{M2}x{N2}x{K2}",
                    "kernel_ms": round(awq_ms, 4),
                    "max_abs_err_vs_fp64": float(f"{awq_err:.3e}"),
                    "tolerance": 1e-4,
                    "passed": awq_ok,
                },
                "streaming_sink_attn_step": {
                    "config": f"H={H},KVH={KVH},D={D},S={S},W={W_win},steps={steps}",
                    "kernel_total_ms": round(kernel_stream_ms, 4),
                    "sinks_preserved": sinks_intact,
                    "max_abs_err_vs_fp64": float(f"{stream_worst:.3e}"),
                    "tolerance": 1e-5,
                    "passed": stream_ok,
                },
            },
        }

    # ---- Stage 5: Verify (libnorthstar_verify.so) ----
    def run_verify_stage(self) -> dict[str, Any]:
        lib_path = self.base_dir / "northstar-verify" / "lib" / "libnorthstar_verify.so"
        if not lib_path.is_file():
            return {
                "engine_id": "northstar-verify",
                "name": "NorthStar-Verify",
                "stage": 5,
                "role": "Formal Control-Plane Certification (Nonlinear Lyapunov & k-Induction)",
                "library_path": str(lib_path),
                "loaded": False,
                "status": "FAIL",
                "exit_code": -1,
                "error": f"Shared library not found: {lib_path}",
            }

        t_stage = time.perf_counter()
        lib = ctypes.CDLL(str(lib_path))

        lib.ns_verify_version.argtypes = []
        lib.ns_verify_version.restype = ctypes.c_char_p
        lib.ns_verify_abi_version.argtypes = []
        lib.ns_verify_abi_version.restype = ctypes.c_int
        lib.ns_verify_nra_lyapunov_safe.argtypes = [
            ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double,
            ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_uint64),
            ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double),
        ]
        lib.ns_verify_nra_lyapunov_safe.restype = ctypes.c_int
        lib.ns_verify_railway_kinduction.argtypes = [
            ctypes.c_int, ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_uint64),
        ]
        lib.ns_verify_railway_kinduction.restype = ctypes.c_int

        version = lib.ns_verify_version().decode("utf-8")
        abi_version = int(lib.ns_verify_abi_version())

        # 5a. Nonlinear Lyapunov stability V_dot(x, y) < 0 on [0.4, 1.2] x [-0.5, 0.5]
        lyap_cert = ctypes.c_int(0)
        lyap_leaves = ctypes.c_uint64(0)
        lyap_sup = ctypes.c_double(0.0)
        lyap_witness = (ctypes.c_double * 2)()
        t0 = time.perf_counter()
        rc_lyap = int(
            lib.ns_verify_nra_lyapunov_safe(
                0.4, 1.2, -0.5, 0.5,
                ctypes.byref(lyap_cert), ctypes.byref(lyap_leaves),
                ctypes.byref(lyap_sup), lyap_witness,
            )
        )
        lyap_ms = (time.perf_counter() - t0) * 1000.0

        # 5b. Infinite-horizon k-induction safety (k=2, Base DRAT + Step DRAT)
        kind_cert = ctypes.c_int(0)
        base_drat = ctypes.c_uint64(0)
        step_drat = ctypes.c_uint64(0)
        t0 = time.perf_counter()
        rc_kind = int(
            lib.ns_verify_railway_kinduction(
                2, ctypes.byref(kind_cert), ctypes.byref(base_drat), ctypes.byref(step_drat)
            )
        )
        kind_ms = (time.perf_counter() - t0) * 1000.0

        stage_ms = (time.perf_counter() - t_stage) * 1000.0

        lyap_ok = rc_lyap == 0 and bool(lyap_cert.value) and float(lyap_sup.value) < 0.0 and int(lyap_leaves.value) > 0
        kind_ok = rc_kind == 0 and bool(kind_cert.value) and int(base_drat.value) > 0 and int(step_drat.value) > 0
        cert_pct = 100.0 * (int(lyap_ok) + int(kind_ok)) / 2.0
        all_ok = lyap_ok and kind_ok

        return {
            "engine_id": "northstar-verify",
            "name": "NorthStar-Verify",
            "stage": 5,
            "role": "Formal Control-Plane Certification (Nonlinear Lyapunov & k-Induction)",
            "library_path": str(lib_path),
            "library_sha256": _sha256_file(lib_path),
            "version": version,
            "abi_version": abi_version,
            "loaded": True,
            "status": "PASS" if all_ok else "FAIL",
            "exit_code": 0 if all_ok else 1,
            "elapsed_ms": round(stage_ms, 3),
            "certification_rate_pct": round(cert_pct, 1),
            "symbols_invoked": [
                "ns_verify_version",
                "ns_verify_abi_version",
                "ns_verify_nra_lyapunov_safe",
                "ns_verify_railway_kinduction",
            ],
            "checks": {
                "nra_lyapunov_stability": {
                    "rc": rc_lyap,
                    "domain": "[0.4, 1.2] x [-0.5, 0.5]",
                    "status": "UNSAT_SAFE" if rc_lyap == 0 else "UNSAFE_OR_UNKNOWN",
                    "certified": bool(lyap_cert.value),
                    "leaf_count": int(lyap_leaves.value),
                    "max_sup_vdot": float(lyap_sup.value),
                    "wall_ms": round(lyap_ms, 3),
                    "passed": lyap_ok,
                },
                "railway_kinduction_infinite_horizon": {
                    "rc": rc_kind,
                    "k": 2,
                    "status": "UNSAT_SAFE" if rc_kind == 0 else "UNKNOWN",
                    "certified": bool(kind_cert.value),
                    "base_drat_steps": int(base_drat.value),
                    "step_drat_steps": int(step_drat.value),
                    "wall_ms": round(kind_ms, 3),
                    "passed": kind_ok,
                },
            },
        }

    # ---- Stage 6: Quantum (libnorthstar_quantum.so, auto-detected) ----
    def run_quantum_stage(self) -> dict[str, Any]:
        repo_dir = self.base_dir / "northstar-quantum"
        lib_path = repo_dir / "lib" / "libnorthstar_quantum.so"
        header_path = repo_dir / "cabi" / "northstar_quantum_cabi.h"
        expected_symbols = [
            "ns_quantum_version",
            "ns_quantum_abi_version",
            "ns_quantum_ghz_statevec",
            "ns_quantum_stabilizer_1024",
            "ns_quantum_vqe_h2",
            "ns_quantum_surface_code_qec",
        ]

        if not lib_path.is_file():
            return {
                "engine_id": "northstar-quantum",
                "name": "NorthStar-Quantum",
                "stage": 6,
                "role": "Quantum Simulation & QEC (GHZ Statevector, 1024-Qubit Stabilizer, VQE H2, Surface Code)",
                "library_path": str(lib_path),
                "loaded": False,
                "status": "pending",
                "exit_code": None,
                "elapsed_ms": 0.0,
                "message": "libnorthstar_quantum.so not built yet (NorthStar-Quantum v1.0.0 pending); auto-detected gracefully.",
                "expected_symbols": expected_symbols,
                "checks": {},
            }

        t_stage = time.perf_counter()
        lib = ctypes.CDLL(str(lib_path))

        missing_syms = [s for s in expected_symbols if not hasattr(lib, s)]
        if missing_syms:
            return {
                "engine_id": "northstar-quantum",
                "name": "NorthStar-Quantum",
                "stage": 6,
                "role": "Quantum Simulation & QEC (GHZ Statevector, 1024-Qubit Stabilizer, VQE H2, Surface Code)",
                "library_path": str(lib_path),
                "library_sha256": _sha256_file(lib_path),
                "loaded": True,
                "status": "FAIL",
                "exit_code": -2,
                "elapsed_ms": round((time.perf_counter() - t_stage) * 1000.0, 3),
                "error": f"Missing required C ABI symbols in libnorthstar_quantum.so: {missing_syms}",
                "checks": {},
            }

        lib.ns_quantum_version.argtypes = []
        lib.ns_quantum_version.restype = ctypes.c_char_p
        lib.ns_quantum_abi_version.argtypes = []
        lib.ns_quantum_abi_version.restype = ctypes.c_int

        version = lib.ns_quantum_version().decode("utf-8")
        abi_version = int(lib.ns_quantum_abi_version())

        checks = self._invoke_quantum_live(repo_dir, lib_path, lib, header_path)
        stage_ms = (time.perf_counter() - t_stage) * 1000.0

        all_ok = bool(checks) and all(bool(c.get("passed")) for c in checks.values())
        return {
            "engine_id": "northstar-quantum",
            "name": "NorthStar-Quantum",
            "stage": 6,
            "role": "Quantum Simulation & QEC (GHZ Statevector, 1024-Qubit Stabilizer, VQE H2, Surface Code)",
            "library_path": str(lib_path),
            "library_sha256": _sha256_file(lib_path),
            "version": version,
            "abi_version": abi_version,
            "loaded": True,
            "status": "PASS" if all_ok else "FAIL",
            "exit_code": 0 if all_ok else 1,
            "elapsed_ms": round(stage_ms, 3),
            "symbols_invoked": expected_symbols,
            "checks": checks,
        }

    def _invoke_quantum_live(
        self,
        repo_dir: Path,
        lib_path: Path,
        lib: ctypes.CDLL,
        header_path: Path,
    ) -> dict[str, Any]:
        """Invoke NorthStar-Quantum v1.0.0 C ABI functions directly via ctypes."""
        c_dbl_p = ctypes.POINTER(ctypes.c_double)
        c_i32_p = ctypes.POINTER(ctypes.c_int32)

        lib.ns_quantum_ghz_statevec.argtypes = [
            ctypes.c_int32, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p,
        ]
        lib.ns_quantum_ghz_statevec.restype = ctypes.c_int32

        lib.ns_quantum_stabilizer_1024.argtypes = [
            ctypes.c_int32, ctypes.c_int32, ctypes.c_uint64, c_i32_p, c_dbl_p,
        ]
        lib.ns_quantum_stabilizer_1024.restype = ctypes.c_int32

        lib.ns_quantum_vqe_h2.argtypes = [
            ctypes.c_double, c_dbl_p, c_dbl_p, c_dbl_p, c_i32_p,
        ]
        lib.ns_quantum_vqe_h2.restype = ctypes.c_int32

        lib.ns_quantum_surface_code_qec.argtypes = [
            ctypes.c_int32, ctypes.c_double, ctypes.c_int32, ctypes.c_uint64,
            c_dbl_p, c_dbl_p, c_i32_p,
        ]
        lib.ns_quantum_surface_code_qec.restype = ctypes.c_int32

        # 6a. 16-Qubit GHZ Statevector (AVX2+OpenMP)
        p0 = ctypes.c_double(0.0)
        p1 = ctypes.c_double(0.0)
        norm_err = ctypes.c_double(0.0)
        ghz_ms = ctypes.c_double(0.0)
        t0 = time.perf_counter()
        rc_ghz = int(
            lib.ns_quantum_ghz_statevec(
                16, ctypes.byref(p0), ctypes.byref(p1), ctypes.byref(norm_err), ctypes.byref(ghz_ms)
            )
        )
        ghz_wall_ms = (time.perf_counter() - t0) * 1000.0
        ghz_ok = (
            rc_ghz == 0
            and abs(p0.value - 0.5) < 1e-11
            and abs(p1.value - 0.5) < 1e-11
            and abs(norm_err.value) < 1e-11
        )

        # 6b. 1024-Qubit Bit-Packed CHP Stabilizer (depth=10)
        parity_ok = ctypes.c_int32(0)
        stab_ms = ctypes.c_double(0.0)
        t0 = time.perf_counter()
        rc_stab = int(
            lib.ns_quantum_stabilizer_1024(
                1024, 10, 20261, ctypes.byref(parity_ok), ctypes.byref(stab_ms)
            )
        )
        stab_wall_ms = (time.perf_counter() - t0) * 1000.0
        stab_ok = rc_stab == 0 and bool(parity_ok.value)

        # 6c. 4-Qubit H2 Jordan-Wigner VQE at equilibrium R=0.735 Å
        energy_ha = ctypes.c_double(0.0)
        exact_ha = ctypes.c_double(0.0)
        err_ha = ctypes.c_double(0.0)
        vqe_oracle_ok = ctypes.c_int32(0)
        t0 = time.perf_counter()
        rc_vqe = int(
            lib.ns_quantum_vqe_h2(
                0.735,
                ctypes.byref(energy_ha),
                ctypes.byref(exact_ha),
                ctypes.byref(err_ha),
                ctypes.byref(vqe_oracle_ok),
            )
        )
        vqe_wall_ms = (time.perf_counter() - t0) * 1000.0
        vqe_ok = rc_vqe == 0 and bool(vqe_oracle_ok.value) and abs(err_ha.value) < 1e-3

        # 6d. Planar Surface-Code QEC (distance=5, p_err=0.01, 200 shots)
        logical_err = ctypes.c_double(0.0)
        recovery_rate = ctypes.c_double(0.0)
        qec_oracle_ok = ctypes.c_int32(0)
        t0 = time.perf_counter()
        rc_qec = int(
            lib.ns_quantum_surface_code_qec(
                5, 0.01, 200, 20262,
                ctypes.byref(logical_err),
                ctypes.byref(recovery_rate),
                ctypes.byref(qec_oracle_ok),
            )
        )
        qec_wall_ms = (time.perf_counter() - t0) * 1000.0
        qec_ok = rc_qec == 0 and bool(qec_oracle_ok.value) and recovery_rate.value >= 0.999999

        return {
            "ghz_statevec": {
                "rc": rc_ghz,
                "n_qubits": 16,
                "prob_0": round(float(p0.value), 12),
                "prob_all1": round(float(p1.value), 12),
                "norm_err": float(f"{norm_err.value:.3e}"),
                "solver_ms": round(float(ghz_ms.value), 4),
                "wall_ms": round(ghz_wall_ms, 3),
                "passed": ghz_ok,
            },
            "stabilizer_1024": {
                "rc": rc_stab,
                "n_qubits": 1024,
                "depth": 10,
                "parity_ok": bool(parity_ok.value),
                "solver_ms": round(float(stab_ms.value), 4),
                "wall_ms": round(stab_wall_ms, 3),
                "passed": stab_ok,
            },
            "vqe_h2": {
                "rc": rc_vqe,
                "bond_length_angstrom": 0.735,
                "energy_ha": round(float(energy_ha.value), 8),
                "exact_ha": round(float(exact_ha.value), 8),
                "err_ha": float(f"{err_ha.value:.3e}"),
                "oracle_passed": bool(vqe_oracle_ok.value),
                "wall_ms": round(vqe_wall_ms, 3),
                "passed": vqe_ok,
            },
            "surface_code_qec": {
                "rc": rc_qec,
                "distance": 5,
                "p_err": 0.01,
                "shots": 200,
                "logical_err_rate": round(float(logical_err.value), 6),
                "codespace_recovery_rate": round(float(recovery_rate.value), 6),
                "oracle_passed": bool(qec_oracle_ok.value),
                "wall_ms": round(qec_wall_ms, 3),
                "passed": qec_ok,
            },
        }

    def run_all(self) -> dict[str, Any]:
        t_start = time.perf_counter()
        engines = [
            self.run_grid_stage(),
            self.run_cae_stage(),
            self.run_mat_stage(),
            self.run_kernel_stage(),
            self.run_verify_stage(),
            self.run_quantum_stage(),
        ]
        total_ms = (time.perf_counter() - t_start) * 1000.0

        loaded_engines = [e for e in engines if e.get("loaded")]
        passed_engines = [e for e in engines if e.get("status") == "PASS"]
        pending_engines = [e for e in engines if e.get("status") == "pending"]
        failed_engines = [e for e in engines if e.get("status") == "FAIL"]

        overall_pass = (
            len(failed_engines) == 0
            and len(passed_engines) == len(loaded_engines)
            and len(loaded_engines) >= 4
        )

        by_id = {e["engine_id"]: e for e in engines}
        grid_c = by_id["northstar-grid"].get("checks", {})
        cae_c = by_id["northstar-cae"].get("checks", {})
        mat_c = by_id["northstar-mat"].get("checks", {})
        kern_c = by_id["northstar-kernel"].get("checks", {})
        ver_c = by_id["northstar-verify"].get("checks", {})
        q_c = by_id["northstar-quantum"].get("checks", {})

        co_design_summary = {
            "grid_ieee30_mismatch_pu": grid_c.get("ieee30_ac_power_flow", {}).get("max_mismatch_pu"),
            "grid_pv_margin_mw": grid_c.get("ieee30_cpf_pv_margin", {}).get("margin_mw"),
            "grid_cyber_25sigma_misses": grid_c.get("ieee30_wls_cyber_25sigma", {}).get("cyber_misses"),
            "cae_gpu_coldplate_T_max_C": cae_c.get("gpu_coldplate_thermal_mg_2d", {}).get("T_max_C"),
            "cae_thermal_residual_inf": cae_c.get("gpu_coldplate_thermal_mg_2d", {}).get("residual_inf"),
            "cae_fsi_residual_inf": cae_c.get("microchannel_fsi", {}).get("residual_inf"),
            "cae_fsi_max_deflection_um": cae_c.get("microchannel_fsi", {}).get("max_deflection_um"),
            "mat_status": by_id["northstar-mat"].get("status"),
            "mat_ewald_madelung": mat_c.get("nacl_ewald_madelung", {}).get("madelung"),
            "mat_cineb_barrier_eV": mat_c.get("li_cineb_barrier", {}).get("barrier_eV"),
            "kernel_fp16_max_err": kern_c.get("fp16_matmul", {}).get("max_abs_err_vs_fp64"),
            "kernel_awq_max_err": kern_c.get("awq_int4_g128_matmul", {}).get("max_abs_err_vs_fp64"),
            "kernel_streaming_max_err": kern_c.get("streaming_sink_attn_step", {}).get("max_abs_err_vs_fp64"),
            "verify_certification_rate_pct": by_id["northstar-verify"].get("certification_rate_pct"),
            "verify_lyapunov_max_sup": ver_c.get("nra_lyapunov_stability", {}).get("max_sup_vdot"),
            "verify_kinduction_drat_steps": (
                int(ver_c.get("railway_kinduction_infinite_horizon", {}).get("base_drat_steps", 0))
                + int(ver_c.get("railway_kinduction_infinite_horizon", {}).get("step_drat_steps", 0))
            ),
            "quantum_status": by_id["northstar-quantum"].get("status"),
            "quantum_checks_passed": sum(1 for c in q_c.values() if isinstance(c, dict) and c.get("passed")),
        }

        return {
            "schema": "northstar_cross_domain_runtime.v3",
            "suite_version": "3.0.0",
            "pipeline_name": "AI Data-Center & Quantum Co-Design Pipeline (Grid -> CAE -> Mat -> Kernel -> Verify -> Quantum)",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "single_process_pid": os.getpid(),
            "python_version": platform.python_version(),
            "machine": platform.machine(),
            "measured_on_silicon": True,
            "gpu_measured": False,
            "overall_status": "PASS" if overall_pass else "FAIL",
            "engines_total": len(engines),
            "engines_loaded": len(loaded_engines),
            "engines_passed": len(passed_engines),
            "engines_pending": len(pending_engines),
            "engines_failed": len(failed_engines),
            "total_pipeline_ms": round(total_ms, 3),
            "co_design_summary": co_design_summary,
            "engines": engines,
        }


def run_co_design_pipeline(
    base_dir: Path | str = Path("/home/antigravity"),
    output_path: Path | str | None = None,
) -> dict[str, Any]:
    rt = CrossDomainRuntime(base_dir=base_dir)
    telemetry = rt.run_all()
    if output_path is not None:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(telemetry, indent=2) + "\n", encoding="utf-8")
    return telemetry


def main(argv: list[str] | None = None) -> int:
    suite_root = Path(__file__).resolve().parent.parent.parent
    parser = argparse.ArgumentParser(
        description="NorthStar-Suite v3.0.0 Unified 6-Engine Cross-Domain C ABI Runtime Orchestrator"
    )
    parser.add_argument(
        "--base-dir",
        type=Path,
        default=Path("/home/antigravity"),
        help="Parent directory containing the 6 sibling northstar-* repositories",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=suite_root / "results" / "cross_domain_runtime_v3.json",
        help="Output JSON path for live cross-domain execution telemetry",
    )
    args = parser.parse_args(argv)

    telemetry = run_co_design_pipeline(base_dir=args.base_dir, output_path=args.output)
    print(f"[NorthStar-Suite Runtime v3.0.0] Status: {telemetry['overall_status']} (PID {telemetry['single_process_pid']})")
    print(
        f"  Engines: {telemetry['engines_passed']}/{telemetry['engines_loaded']} loaded PASS "
        f"({telemetry['engines_pending']} pending, {telemetry['engines_failed']} failed) "
        f"in {telemetry['total_pipeline_ms']:.2f} ms"
    )
    for e in telemetry["engines"]:
        ver = f"v{e['version']} ABI v{e['abi_version']}" if e.get("loaded") else "not built yet"
        print(f"    [{e['status']:7s}] Stage {e['stage']} {e['name']:<17s} ({ver}) — {e.get('elapsed_ms', 0.0):.2f} ms")
    print(f"  Written to: {args.output}")
    return 0 if telemetry["overall_status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
