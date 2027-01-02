#!/usr/bin/env python3
"""
NorthStar-Suite v13.0.0 — Zero-Dependency Live HTTP Control-Plane Server (15 Endpoints).

Pure Python 3.12 stdlib (`http.server.ThreadingHTTPServer`). Zero pip deps.
Zero external CDN links.

Endpoints:
  GET  /                                -> Zero-CDN interactive portal (site/index.html)
  GET  /health                          -> JSON health, loaded engines, Merkle root & oracle counts
  GET  /api/bundle                      -> Full results/northstar_master_proof_bundle.json
  GET  /api/runtime                     -> Full results/cross_domain_runtime_v13.json (fallback v12..v2)
  GET  /api/engines                     -> Structured JSON summary of all 6 live C-ABI engines
  GET  /api/summary                     -> Compact executive KPI JSON
  GET  /api/proof/<repo>/<oracle_base>  -> Live O(log N) RFC-6962 Merkle inclusion proof JSON
  POST /api/codesign                    -> Live 7-stage 100 MW AI Campus Co-Design Pipeline + Merkle Receipt
  POST /api/codesign/pareto             -> Live Multi-Scenario Pareto Co-Design Engine + Pareto Merkle Root
  POST /api/codesign/autotune           -> Live Closed-Loop Multi-Domain SLA Auto-Tuner + Auto-Tuner Merkle Root
  POST /api/codesign/resilience         -> Live 6-Shock Campus Resilience & Failure-Mode Stress-Test Suite + Resilience Merkle Root
  POST /api/codesign/twin               -> Live 24-Hour Digital-Twin Telemetry & Drift-Monitor Engine + Digital-Twin Merkle Root
  GET|POST /api/codesign/certificate    -> Auditable AI-Campus Engineering Compliance Certificate + 7th Merkle Root
  GET|POST /api/codesign/roadmap        -> Next-Gen AI + Solid-State + Quantum Frontier Hardware Roadmap + 8th Merkle Root
  GET|POST /api/codesign/envelope       -> Extreme Stress & Reliability Envelope (Grid/CAE/Verify v11) + 9th Merkle Root
"""

from __future__ import annotations

import argparse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from .codesign_pipeline import (
    run_campus_autotuner,
    run_campus_codesign,
    run_campus_compliance_certificate,
    run_campus_digital_twin,
    run_campus_pareto_sweep,
    run_campus_resilience_suite,
    run_campus_stress_envelope,
    run_frontier_hardware_roadmap,
)
from .merkle import (
    generate_inclusion_proof_from_hashes,
    verify_inclusion_proof,
)


def _find_runtime_path(suite_root: Path) -> Path:
    for name in (
        "cross_domain_runtime_v13.json",
        "cross_domain_runtime_v12.json",
        "cross_domain_runtime_v11.json",
        "cross_domain_runtime_v10.json",
        "cross_domain_runtime_v9.json",
        "cross_domain_runtime_v8.json",
        "cross_domain_runtime_v7.json",
        "cross_domain_runtime_v6.json",
        "cross_domain_runtime_v5.json",
        "cross_domain_runtime_v4.json",
        "cross_domain_runtime_v3.json",
        "cross_domain_runtime_v2.json",
    ):
        cand = suite_root / "results" / name
        if cand.is_file():
            return cand
    return suite_root / "results" / "cross_domain_runtime_v13.json"


def _load_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def build_engines_response(runtime: dict[str, Any]) -> dict[str, Any]:
    """Build a structured JSON summary of all 6 live C-ABI engines."""
    engines_out: list[dict[str, Any]] = []
    for e in runtime.get("engines", []):
        checks = e.get("checks", {})
        checks_total = len(checks) if isinstance(checks, dict) else 0
        checks_passed = (
            sum(1 for c in checks.values() if isinstance(c, dict) and c.get("passed"))
            if isinstance(checks, dict)
            else 0
        )
        engines_out.append(
            {
                "stage": e.get("stage"),
                "engine_id": e.get("engine_id"),
                "name": e.get("name"),
                "role": e.get("role"),
                "version": e.get("version"),
                "abi_version": e.get("abi_version"),
                "library_sha256": e.get("library_sha256"),
                "latency_ms": float(e.get("elapsed_ms", 0.0)),
                "checks_passed": checks_passed,
                "checks_total": checks_total,
                "symbols_invoked_count": len(e.get("symbols_invoked", [])),
                "loaded": bool(e.get("loaded")),
                "status": e.get("status"),
            }
        )
    ver = runtime.get("suite_version", "13.0.0")
    return {
        "version": ver,
        "suite_version": ver,
        "schema": runtime.get("schema", "northstar_cross_domain_runtime.v13"),
        "endpoints_total": 15,
        "overall_status": runtime.get("overall_status"),
        "engines_total": int(runtime.get("engines_total", len(engines_out))),
        "engines_loaded": int(runtime.get("engines_loaded", 0)),
        "engines_passed": int(runtime.get("engines_passed", 0)),
        "engines_pending": int(runtime.get("engines_pending", 0)),
        "engines_failed": int(runtime.get("engines_failed", 0)),
        "total_pipeline_ms": float(runtime.get("total_pipeline_ms", 0.0)),
        "engines": engines_out,
    }


def build_summary_response(
    bundle: dict[str, Any],
    runtime: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a compact executive KPI JSON summary."""
    s = bundle.get("summary", {})
    total_pipeline_ms = float(
        runtime.get("total_pipeline_ms", s.get("live_cabi_pipeline_ms", 0.0))
        if runtime
        else s.get("live_cabi_pipeline_ms", 0.0)
    )
    ver = bundle.get("suite_version", "13.0.0")
    cert_root = s.get("certificate_merkle_root_sha256") or s.get("campus_certificate_merkle_root")
    roadmap_root = s.get("roadmap_merkle_root_sha256") or s.get("campus_roadmap_merkle_root")
    envelope_root = s.get("envelope_merkle_root_sha256") or s.get("campus_envelope_merkle_root")
    return {
        "version": ver,
        "suite_version": ver,
        "schema": bundle.get("schema", "northstar_master_proof_bundle.v13"),
        "endpoints_total": 15,
        "overall_status": bundle.get("overall_status"),
        "repos_passed": int(s.get("repos_passed", 0)),
        "repos_total": int(s.get("total_repos", 8)),
        "repos_pending": int(s.get("repos_pending", 0)),
        "repos_failed": int(s.get("repos_failed", 0)),
        "frozen_oracles_passed": int(s.get("oracles_passed", 0)),
        "frozen_oracles_total": int(s.get("total_frozen_oracles", 0)),
        "frozen_oracles_failed": int(s.get("oracles_failed", 0)),
        "verified_checks": int(s.get("total_verified_checks", 0)),
        "ingested_result_jsons": int(s.get("total_ingested_result_jsons", 0)),
        "merkle_algorithm": s.get("merkle_algorithm"),
        "merkle_root": s.get("merkle_root"),
        "merkle_leaf_count": int(s.get("merkle_leaf_count", 0)),
        "merkle_tree_height": int(s.get("merkle_tree_height", 0)),
        "live_cabi_engines_passed": int(s.get("live_cabi_engines_passed", 0)),
        "live_cabi_engines_loaded": int(s.get("live_cabi_engines_loaded", 0)),
        "live_cabi_engines_total": int(s.get("live_cabi_engines_total", 6)),
        "total_live_pipeline_ms": round(total_pipeline_ms, 3),
        "campus_codesign_status": s.get("campus_codesign_status", "NOT_RUN"),
        "campus_codesign_stages_passed": int(s.get("campus_codesign_stages_passed", 0)),
        "campus_codesign_stages_total": int(s.get("campus_codesign_stages_total", 7)),
        "campus_codesign_merkle_root": s.get("campus_codesign_merkle_root"),
        "campus_pareto_status": s.get("campus_pareto_status", "NOT_RUN"),
        "campus_pareto_points_total": int(s.get("campus_pareto_points_total", 0)),
        "campus_pareto_frontier_count": int(s.get("campus_pareto_frontier_count", 0)),
        "campus_pareto_merkle_root": s.get("campus_pareto_merkle_root"),
        "campus_autotune_status": s.get("campus_autotune_status", "NOT_RUN"),
        "campus_autotune_sla_satisfied": bool(s.get("campus_autotune_sla_satisfied", False)),
        "campus_autotune_candidates_evaluated": int(s.get("campus_autotune_candidates_evaluated", 0)),
        "campus_autotune_winning_config_id": s.get("campus_autotune_winning_config_id"),
        "campus_autotune_winning_cost_usd": s.get("campus_autotune_winning_cost_usd"),
        "campus_autotune_merkle_root": s.get("campus_autotune_merkle_root"),
        "campus_resilience_status": s.get("campus_resilience_status", "NOT_RUN"),
        "campus_resilience_shocks_passed": int(s.get("campus_resilience_shocks_passed", 0)),
        "campus_resilience_shocks_total": int(s.get("campus_resilience_shocks_total", 6)),
        "campus_resilience_merkle_root": s.get("campus_resilience_merkle_root"),
        "campus_twin_status": s.get("campus_twin_status", "NOT_RUN"),
        "campus_twin_hours_total": int(s.get("campus_twin_hours_total", 24)),
        "campus_twin_drift_hours": int(s.get("campus_twin_drift_hours", 0)),
        "campus_twin_total_te_recovered_kwh": s.get("campus_twin_total_te_recovered_kwh"),
        "campus_twin_merkle_root": s.get("campus_twin_merkle_root"),
        "campus_certificate_status": s.get("campus_certificate_status", "NOT_RUN"),
        "campus_certificate_passed": bool(s.get("campus_certificate_passed", False)),
        "campus_certificate_checks_passed": int(s.get("campus_certificate_checks_passed", 0)),
        "campus_certificate_checks_total": int(s.get("campus_certificate_checks_total", 6)),
        "campus_certificate_merkle_root": cert_root,
        "certificate_merkle_root_sha256": cert_root,
        "campus_roadmap_status": s.get("campus_roadmap_status", "NOT_RUN"),
        "campus_roadmap_passed": bool(s.get("campus_roadmap_passed", False)),
        "campus_roadmap_checks_passed": int(s.get("campus_roadmap_checks_passed", 0)),
        "campus_roadmap_checks_total": int(s.get("campus_roadmap_checks_total", 6)),
        "campus_roadmap_merkle_root": roadmap_root,
        "roadmap_merkle_root_sha256": roadmap_root,
        "campus_envelope_status": s.get("campus_envelope_status", "NOT_RUN"),
        "campus_envelope_passed": bool(s.get("campus_envelope_passed", False)),
        "campus_envelope_checks_passed": int(s.get("campus_envelope_checks_passed", 0)),
        "campus_envelope_checks_total": int(s.get("campus_envelope_checks_total", 6)),
        "campus_envelope_merkle_root": envelope_root,
        "envelope_merkle_root_sha256": envelope_root,
        "measured_on_silicon": bool(bundle.get("measured_on_silicon", True)),
        "gpu_measured": bool(bundle.get("gpu_measured", False)),
    }


def build_oracle_proof_response(
    bundle: dict[str, Any],
    repo: str,
    oracle_basename: str,
) -> dict[str, Any] | None:
    """
    Look up an audited frozen oracle by (repo, oracle_basename) and generate +
    verify its O(log N) Merkle inclusion proof against the Master Merkle Root.
    """
    oracles = bundle.get("oracle_registry", [])
    matched: dict[str, Any] | None = None
    for o in oracles:
        if o.get("repo") != repo:
            continue
        ofile = str(o.get("oracle_file", ""))
        if Path(ofile).name == oracle_basename or ofile == oracle_basename:
            matched = o
            break

    if matched is None:
        return None

    merkle = bundle.get("merkle", {})
    leaves = merkle.get("leaves", [])
    leaf_hashes = [str(lf["leaf_hash"]) for lf in leaves]
    expected_root = str(merkle.get("merkle_root", ""))

    leaf_index = matched.get("leaf_index")
    if not isinstance(leaf_index, int) or leaf_index < 0 or leaf_index >= len(leaf_hashes):
        return None

    proof = generate_inclusion_proof_from_hashes(leaf_hashes, leaf_index)
    verified = verify_inclusion_proof(
        proof["leaf_hash"],
        proof["proof_path"],
        expected_root,
    )

    return {
        "repo": matched["repo"],
        "manifest": matched.get("manifest"),
        "oracle_file": matched["oracle_file"],
        "oracle_basename": Path(str(matched["oracle_file"])).name,
        "expected_sha256": matched.get("expected_sha256"),
        "actual_sha256": matched.get("actual_sha256"),
        "oracle_status": matched.get("status"),
        "algorithm": proof["algorithm"],
        "leaf_index": proof["leaf_index"],
        "tree_size": proof["tree_size"],
        "leaf_hash": proof["leaf_hash"],
        "merkle_root": expected_root,
        "proof_length": proof["proof_length"],
        "proof_path": proof["proof_path"],
        "verified": verified,
    }


def create_server(
    suite_root: Path | str,
    host: str = "127.0.0.1",
    port: int = 8765,
    quiet: bool = False,
) -> ThreadingHTTPServer:
    root = Path(suite_root).resolve()

    class NorthStarControlPlaneHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt: str, *args: Any) -> None:
            if not quiet:
                super().log_message(fmt, *args)

        def _send_bytes(self, status: int, content_type: str, body: bytes) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _send_json(self, status: int, payload: Any) -> None:
            raw = (json.dumps(payload, indent=2) + "\n").encode("utf-8")
            self._send_bytes(status, "application/json; charset=utf-8", raw)

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path

            # 1. GET / -> Zero-CDN interactive portal
            if path in ("/", "/index.html"):
                html_path = root / "site" / "index.html"
                if not html_path.is_file():
                    self._send_json(
                        HTTPStatus.NOT_FOUND,
                        {"error": "Portal not built yet", "expected": str(html_path)},
                    )
                    return
                self._send_bytes(
                    HTTPStatus.OK,
                    "text/html; charset=utf-8",
                    html_path.read_bytes(),
                )
                return

            # 2. GET /health
            if path == "/health":
                bundle = _load_json(root / "results" / "northstar_master_proof_bundle.json")
                runtime = _load_json(_find_runtime_path(root))
                if bundle is None:
                    self._send_json(
                        HTTPStatus.SERVICE_UNAVAILABLE,
                        {"status": "degraded", "error": "Master proof bundle not generated yet"},
                    )
                    return

                s = bundle.get("summary", {})
                loaded_engines = []
                if runtime and isinstance(runtime.get("engines"), list):
                    loaded_engines = [
                        {
                            "engine_id": e.get("engine_id"),
                            "name": e.get("name"),
                            "stage": e.get("stage"),
                            "version": e.get("version"),
                            "abi_version": e.get("abi_version"),
                            "status": e.get("status"),
                            "loaded": bool(e.get("loaded")),
                        }
                        for e in runtime["engines"]
                    ]

                ver = bundle.get("suite_version", "13.0.0")
                cert_root = s.get("certificate_merkle_root_sha256") or s.get("campus_certificate_merkle_root")
                roadmap_root = s.get("roadmap_merkle_root_sha256") or s.get("campus_roadmap_merkle_root")
                envelope_root = s.get("envelope_merkle_root_sha256") or s.get("campus_envelope_merkle_root")
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "status": "ok" if bundle.get("overall_status") == "PASS" else "degraded",
                        "version": ver,
                        "suite_version": ver,
                        "endpoints_total": 15,
                        "overall_status": bundle.get("overall_status"),
                        "merkle_algorithm": s.get("merkle_algorithm"),
                        "merkle_root": s.get("merkle_root"),
                        "merkle_leaf_count": s.get("merkle_leaf_count", 0),
                        "oracles_passed": s.get("oracles_passed", 0),
                        "oracles_total": s.get("total_frozen_oracles", 0),
                        "oracles_failed": s.get("oracles_failed", 0),
                        "engines_total": s.get("live_cabi_engines_total", 6),
                        "engines_loaded": s.get("live_cabi_engines_loaded", 0),
                        "engines_passed": s.get("live_cabi_engines_passed", 0),
                        "engines_pending": s.get("live_cabi_engines_pending", 0),
                        "campus_codesign_status": s.get("campus_codesign_status", "NOT_RUN"),
                        "campus_codesign_merkle_root": s.get("campus_codesign_merkle_root"),
                        "campus_pareto_status": s.get("campus_pareto_status", "NOT_RUN"),
                        "campus_pareto_merkle_root": s.get("campus_pareto_merkle_root"),
                        "campus_autotune_status": s.get("campus_autotune_status", "NOT_RUN"),
                        "campus_autotune_sla_satisfied": bool(s.get("campus_autotune_sla_satisfied", False)),
                        "campus_autotune_merkle_root": s.get("campus_autotune_merkle_root"),
                        "campus_resilience_status": s.get("campus_resilience_status", "NOT_RUN"),
                        "campus_resilience_shocks_passed": int(s.get("campus_resilience_shocks_passed", 0)),
                        "campus_resilience_shocks_total": int(s.get("campus_resilience_shocks_total", 6)),
                        "campus_resilience_merkle_root": s.get("campus_resilience_merkle_root"),
                        "campus_twin_status": s.get("campus_twin_status", "NOT_RUN"),
                        "campus_twin_hours_total": int(s.get("campus_twin_hours_total", 24)),
                        "campus_twin_drift_hours": int(s.get("campus_twin_drift_hours", 0)),
                        "campus_twin_merkle_root": s.get("campus_twin_merkle_root"),
                        "campus_certificate_status": s.get("campus_certificate_status", "NOT_RUN"),
                        "campus_certificate_passed": bool(s.get("campus_certificate_passed", False)),
                        "campus_certificate_checks_passed": int(s.get("campus_certificate_checks_passed", 0)),
                        "campus_certificate_checks_total": int(s.get("campus_certificate_checks_total", 6)),
                        "campus_certificate_merkle_root": cert_root,
                        "certificate_merkle_root_sha256": cert_root,
                        "campus_roadmap_status": s.get("campus_roadmap_status", "NOT_RUN"),
                        "campus_roadmap_passed": bool(s.get("campus_roadmap_passed", False)),
                        "campus_roadmap_checks_passed": int(s.get("campus_roadmap_checks_passed", 0)),
                        "campus_roadmap_checks_total": int(s.get("campus_roadmap_checks_total", 6)),
                        "campus_roadmap_merkle_root": roadmap_root,
                        "roadmap_merkle_root_sha256": roadmap_root,
                        "campus_envelope_status": s.get("campus_envelope_status", "NOT_RUN"),
                        "campus_envelope_passed": bool(s.get("campus_envelope_passed", False)),
                        "campus_envelope_checks_passed": int(s.get("campus_envelope_checks_passed", 0)),
                        "campus_envelope_checks_total": int(s.get("campus_envelope_checks_total", 6)),
                        "campus_envelope_merkle_root": envelope_root,
                        "envelope_merkle_root_sha256": envelope_root,
                        "loaded_engines": loaded_engines,
                    },
                )
                return

            # 3. GET /api/bundle
            if path == "/api/bundle":
                bundle_path = root / "results" / "northstar_master_proof_bundle.json"
                if not bundle_path.is_file():
                    self._send_json(
                        HTTPStatus.NOT_FOUND,
                        {"error": "Proof bundle not found"},
                    )
                    return
                self._send_bytes(
                    HTTPStatus.OK,
                    "application/json; charset=utf-8",
                    bundle_path.read_bytes(),
                )
                return

            # 4. GET /api/runtime
            if path == "/api/runtime":
                rt_path = _find_runtime_path(root)
                if not rt_path.is_file():
                    self._send_json(
                        HTTPStatus.NOT_FOUND,
                        {"error": "Cross-domain runtime telemetry not found"},
                    )
                    return
                self._send_bytes(
                    HTTPStatus.OK,
                    "application/json; charset=utf-8",
                    rt_path.read_bytes(),
                )
                return

            # 5. GET /api/engines
            if path == "/api/engines":
                runtime = _load_json(_find_runtime_path(root))
                if runtime is None:
                    self._send_json(
                        HTTPStatus.NOT_FOUND,
                        {"error": "Cross-domain runtime telemetry not found"},
                    )
                    return
                self._send_json(HTTPStatus.OK, build_engines_response(runtime))
                return

            # 6. GET /api/summary
            if path == "/api/summary":
                bundle = _load_json(root / "results" / "northstar_master_proof_bundle.json")
                if bundle is None:
                    self._send_json(
                        HTTPStatus.SERVICE_UNAVAILABLE,
                        {"error": "Master proof bundle not available"},
                    )
                    return
                runtime = _load_json(_find_runtime_path(root))
                self._send_json(HTTPStatus.OK, build_summary_response(bundle, runtime))
                return

            # 7. GET /api/proof/<repo>/<oracle_basename>
            if path.startswith("/api/proof/"):
                rest = path[len("/api/proof/"):]
                parts = [unquote(p) for p in rest.split("/") if p]
                if len(parts) < 2:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": "Expected /api/proof/<repo>/<oracle_basename>"},
                    )
                    return
                repo = parts[0]
                oracle_basename = "/".join(parts[1:])

                bundle = _load_json(root / "results" / "northstar_master_proof_bundle.json")
                if bundle is None:
                    self._send_json(
                        HTTPStatus.SERVICE_UNAVAILABLE,
                        {"error": "Master proof bundle not available"},
                    )
                    return

                proof_resp = build_oracle_proof_response(bundle, repo, oracle_basename)
                if proof_resp is None:
                    self._send_json(
                        HTTPStatus.NOT_FOUND,
                        {
                            "error": "Audited frozen oracle not found",
                            "repo": repo,
                            "oracle_basename": oracle_basename,
                        },
                    )
                    return

                self._send_json(HTTPStatus.OK, proof_resp)
                return

            # 13a. GET /api/codesign/certificate -> Return latest verified cached certificate or run on demand
            if path == "/api/codesign/certificate":
                cert_path = root / "results" / "codesign_certificate_v13.json"
                if not cert_path.is_file():
                    cert_path = root / "results" / "codesign_certificate_v12.json"
                if not cert_path.is_file():
                    cert_path = root / "results" / "codesign_certificate_v11.json"
                cached = _load_json(cert_path)
                if cached is not None:
                    self._send_json(HTTPStatus.OK, cached)
                    return
                result = run_campus_compliance_certificate(base_dir=root.parent)
                status = HTTPStatus.OK if result.get("certificate_passed") else HTTPStatus.INTERNAL_SERVER_ERROR
                self._send_json(status, result)
                return

            # 14a. GET /api/codesign/roadmap -> Return latest verified cached frontier roadmap or run on demand
            if path == "/api/codesign/roadmap":
                road_path = root / "results" / "codesign_roadmap_v13.json"
                if not road_path.is_file():
                    road_path = root / "results" / "codesign_roadmap_v12.json"
                cached = _load_json(road_path)
                if cached is not None:
                    self._send_json(HTTPStatus.OK, cached)
                    return
                result = run_frontier_hardware_roadmap(base_dir=root.parent)
                status = HTTPStatus.OK if result.get("roadmap_passed") else HTTPStatus.INTERNAL_SERVER_ERROR
                self._send_json(status, result)
                return

            # 15a. GET /api/codesign/envelope -> Return latest verified cached stress envelope or run on demand
            if path == "/api/codesign/envelope":
                env_path = root / "results" / "codesign_envelope_v13.json"
                cached = _load_json(env_path)
                if cached is not None:
                    self._send_json(HTTPStatus.OK, cached)
                    return
                result = run_campus_stress_envelope(base_dir=root.parent)
                status = HTTPStatus.OK if result.get("envelope_passed") else HTTPStatus.INTERNAL_SERVER_ERROR
                self._send_json(status, result)
                return

            self._send_json(
                HTTPStatus.NOT_FOUND,
                {"error": "Not found", "path": path},
            )

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path

            # 8. POST /api/codesign -> Live 7-stage 100 MW AI Campus Co-Design Pipeline
            if path == "/api/codesign":
                raw_len = self.headers.get("Content-Length", "0")
                try:
                    content_len = max(0, int(raw_len))
                except ValueError:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": "Invalid Content-Length header"},
                    )
                    return
                if content_len > 65536:
                    self._send_json(
                        HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                        {"error": "Scenario payload exceeds 64 KiB limit"},
                    )
                    return

                scenario: dict[str, Any] | None = None
                if content_len > 0:
                    raw_body = self.rfile.read(content_len)
                    try:
                        parsed_body = json.loads(raw_body.decode("utf-8"))
                    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                        self._send_json(
                            HTTPStatus.BAD_REQUEST,
                            {"error": f"Invalid JSON body: {exc}"},
                        )
                        return
                    if parsed_body is not None and not isinstance(parsed_body, dict):
                        self._send_json(
                            HTTPStatus.BAD_REQUEST,
                            {"error": "JSON body must be an object of optional scenario parameters"},
                        )
                        return
                    scenario = parsed_body

                result = run_campus_codesign(scenario=scenario, workspace_root=root.parent)
                status = HTTPStatus.OK if result.get("all_stages_passed") else HTTPStatus.INTERNAL_SERVER_ERROR
                self._send_json(status, result)
                return

            # 9. POST /api/codesign/pareto -> Live Multi-Scenario Pareto Co-Design Engine
            if path == "/api/codesign/pareto":
                raw_len = self.headers.get("Content-Length", "0")
                try:
                    content_len = max(0, int(raw_len))
                except ValueError:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": "Invalid Content-Length header"},
                    )
                    return
                if content_len > 65536:
                    self._send_json(
                        HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                        {"error": "Pareto payload exceeds 64 KiB limit"},
                    )
                    return

                configs: list[dict[str, Any]] | None = None
                if content_len > 0:
                    raw_body = self.rfile.read(content_len)
                    try:
                        parsed_body = json.loads(raw_body.decode("utf-8"))
                    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                        self._send_json(
                            HTTPStatus.BAD_REQUEST,
                            {"error": f"Invalid JSON body: {exc}"},
                        )
                        return
                    if isinstance(parsed_body, dict):
                        raw_cfgs = parsed_body.get("configs")
                        if raw_cfgs is not None:
                            if not isinstance(raw_cfgs, list) or not all(isinstance(x, dict) for x in raw_cfgs):
                                self._send_json(
                                    HTTPStatus.BAD_REQUEST,
                                    {"error": "'configs' must be a list of configuration objects"},
                                )
                                return
                            configs = raw_cfgs
                    elif isinstance(parsed_body, list):
                        if not all(isinstance(x, dict) for x in parsed_body):
                            self._send_json(
                                HTTPStatus.BAD_REQUEST,
                                {"error": "JSON list must contain configuration objects"},
                            )
                            return
                        configs = parsed_body
                    elif parsed_body is not None:
                        self._send_json(
                            HTTPStatus.BAD_REQUEST,
                            {"error": "JSON body must be an object or list of configuration objects"},
                        )
                        return

                result = run_campus_pareto_sweep(configs=configs, base_dir=root.parent)
                status = HTTPStatus.OK if result.get("all_points_verified") else HTTPStatus.INTERNAL_SERVER_ERROR
                self._send_json(status, result)
                return

            # 10. POST /api/codesign/autotune -> Live Closed-Loop Multi-Domain SLA Auto-Tuner
            if path == "/api/codesign/autotune":
                raw_len = self.headers.get("Content-Length", "0")
                try:
                    content_len = max(0, int(raw_len))
                except ValueError:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": "Invalid Content-Length header"},
                    )
                    return
                if content_len > 65536:
                    self._send_json(
                        HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                        {"error": "Auto-tuner payload exceeds 64 KiB limit"},
                    )
                    return

                sla_targets: dict[str, Any] | None = None
                if content_len > 0:
                    raw_body = self.rfile.read(content_len)
                    try:
                        parsed_body = json.loads(raw_body.decode("utf-8"))
                    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                        self._send_json(
                            HTTPStatus.BAD_REQUEST,
                            {"error": f"Invalid JSON body: {exc}"},
                        )
                        return
                    if parsed_body is not None and not isinstance(parsed_body, dict):
                        self._send_json(
                            HTTPStatus.BAD_REQUEST,
                            {"error": "JSON body must be an object of optional SLA target parameters"},
                        )
                        return
                    if isinstance(parsed_body, dict):
                        nested = parsed_body.get("sla_targets")
                        if nested is not None:
                            if not isinstance(nested, dict):
                                self._send_json(
                                    HTTPStatus.BAD_REQUEST,
                                    {"error": "'sla_targets' must be a JSON object"},
                                )
                                return
                            sla_targets = nested
                        else:
                            sla_targets = parsed_body

                try:
                    result = run_campus_autotuner(sla_targets=sla_targets, base_dir=root.parent)
                except (TypeError, ValueError) as exc:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": f"Invalid SLA target value: {exc}"},
                    )
                    return
                status = HTTPStatus.OK if result.get("all_candidates_verified") else HTTPStatus.INTERNAL_SERVER_ERROR
                self._send_json(status, result)
                return

            # 11. POST /api/codesign/resilience -> Live 6-Shock Campus Resilience & Failure-Mode Stress-Test Suite
            if path == "/api/codesign/resilience":
                raw_len = self.headers.get("Content-Length", "0")
                try:
                    content_len = max(0, int(raw_len))
                except ValueError:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": "Invalid Content-Length header"},
                    )
                    return
                if content_len > 65536:
                    self._send_json(
                        HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                        {"error": "Resilience payload exceeds 64 KiB limit"},
                    )
                    return

                shock_profile: dict[str, Any] | None = None
                if content_len > 0:
                    raw_body = self.rfile.read(content_len)
                    try:
                        parsed_body = json.loads(raw_body.decode("utf-8"))
                    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                        self._send_json(
                            HTTPStatus.BAD_REQUEST,
                            {"error": f"Invalid JSON body: {exc}"},
                        )
                        return
                    if parsed_body is not None and not isinstance(parsed_body, dict):
                        self._send_json(
                            HTTPStatus.BAD_REQUEST,
                            {"error": "JSON body must be an object of optional shock profile parameters"},
                        )
                        return
                    if isinstance(parsed_body, dict):
                        nested = parsed_body.get("shock_profile")
                        if nested is not None:
                            if not isinstance(nested, dict):
                                self._send_json(
                                    HTTPStatus.BAD_REQUEST,
                                    {"error": "'shock_profile' must be a JSON object"},
                                )
                                return
                            shock_profile = nested
                        else:
                            shock_profile = parsed_body

                try:
                    result = run_campus_resilience_suite(shock_profile=shock_profile, base_dir=root.parent)
                except (TypeError, ValueError) as exc:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": f"Invalid shock profile value: {exc}"},
                    )
                    return
                status = HTTPStatus.OK if result.get("merkle_receipt", {}).get("all_shock_proofs_verified") else HTTPStatus.INTERNAL_SERVER_ERROR
                self._send_json(status, result)
                return

            # 12. POST /api/codesign/twin -> Live 24-Hour Digital-Twin Telemetry & Drift-Monitor Engine
            if path == "/api/codesign/twin":
                raw_len = self.headers.get("Content-Length", "0")
                try:
                    content_len = max(0, int(raw_len))
                except ValueError:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": "Invalid Content-Length header"},
                    )
                    return
                if content_len > 65536:
                    self._send_json(
                        HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                        {"error": "Digital-Twin payload exceeds 64 KiB limit"},
                    )
                    return

                twin_profile: dict[str, Any] | None = None
                if content_len > 0:
                    raw_body = self.rfile.read(content_len)
                    try:
                        parsed_body = json.loads(raw_body.decode("utf-8"))
                    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                        self._send_json(
                            HTTPStatus.BAD_REQUEST,
                            {"error": f"Invalid JSON body: {exc}"},
                        )
                        return
                    if parsed_body is not None and not isinstance(parsed_body, dict):
                        self._send_json(
                            HTTPStatus.BAD_REQUEST,
                            {"error": "JSON body must be an object of optional diurnal profile parameters"},
                        )
                        return
                    if isinstance(parsed_body, dict):
                        nested = parsed_body.get("profile")
                        if nested is not None:
                            if not isinstance(nested, dict):
                                self._send_json(
                                    HTTPStatus.BAD_REQUEST,
                                    {"error": "'profile' must be a JSON object"},
                                )
                                return
                            twin_profile = nested
                        else:
                            twin_profile = parsed_body

                try:
                    result = run_campus_digital_twin(profile=twin_profile, base_dir=root.parent)
                except (TypeError, ValueError) as exc:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": f"Invalid diurnal profile value: {exc}"},
                    )
                    return
                status = HTTPStatus.OK if result.get("merkle_receipt", {}).get("all_hour_proofs_verified") else HTTPStatus.INTERNAL_SERVER_ERROR
                self._send_json(status, result)
                return

            # 13. POST /api/codesign/certificate -> Live Auditable AI-Campus Engineering Compliance Certificate
            if path == "/api/codesign/certificate":
                raw_len = self.headers.get("Content-Length", "0")
                try:
                    content_len = max(0, int(raw_len))
                except ValueError:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": "Invalid Content-Length header"},
                    )
                    return
                if content_len > 65536:
                    self._send_json(
                        HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                        {"error": "Certificate payload exceeds 64 KiB limit"},
                    )
                    return

                cert_profile: dict[str, Any] | None = None
                if content_len > 0:
                    raw_body = self.rfile.read(content_len)
                    try:
                        parsed_body = json.loads(raw_body.decode("utf-8"))
                    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                        self._send_json(
                            HTTPStatus.BAD_REQUEST,
                            {"error": f"Invalid JSON body: {exc}"},
                        )
                        return
                    if parsed_body is not None and not isinstance(parsed_body, dict):
                        self._send_json(
                            HTTPStatus.BAD_REQUEST,
                            {"error": "JSON body must be an object of optional compliance profile parameters"},
                        )
                        return
                    if isinstance(parsed_body, dict):
                        nested = parsed_body.get("profile")
                        if nested is not None:
                            if not isinstance(nested, dict):
                                self._send_json(
                                    HTTPStatus.BAD_REQUEST,
                                    {"error": "'profile' must be a JSON object"},
                                )
                                return
                            cert_profile = nested
                        else:
                            cert_profile = parsed_body

                try:
                    result = run_campus_compliance_certificate(profile=cert_profile, base_dir=root.parent)
                except (TypeError, ValueError) as exc:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": f"Invalid compliance certificate profile value: {exc}"},
                    )
                    return
                status = HTTPStatus.OK if result.get("certificate_passed") else HTTPStatus.INTERNAL_SERVER_ERROR
                self._send_json(status, result)
                return

            # 14. POST /api/codesign/roadmap -> Live Next-Gen AI + Solid-State + Quantum Frontier Hardware Roadmap
            if path == "/api/codesign/roadmap":
                raw_len = self.headers.get("Content-Length", "0")
                try:
                    content_len = max(0, int(raw_len))
                except ValueError:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": "Invalid Content-Length header"},
                    )
                    return
                if content_len > 65536:
                    self._send_json(
                        HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                        {"error": "Roadmap payload exceeds 64 KiB limit"},
                    )
                    return

                roadmap_profile: dict[str, Any] | None = None
                if content_len > 0:
                    raw_body = self.rfile.read(content_len)
                    try:
                        parsed_body = json.loads(raw_body.decode("utf-8"))
                    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                        self._send_json(
                            HTTPStatus.BAD_REQUEST,
                            {"error": f"Invalid JSON body: {exc}"},
                        )
                        return
                    if parsed_body is not None and not isinstance(parsed_body, dict):
                        self._send_json(
                            HTTPStatus.BAD_REQUEST,
                            {"error": "JSON body must be an object of optional roadmap profile parameters"},
                        )
                        return
                    if isinstance(parsed_body, dict):
                        nested = parsed_body.get("profile")
                        if nested is not None:
                            if not isinstance(nested, dict):
                                self._send_json(
                                    HTTPStatus.BAD_REQUEST,
                                    {"error": "'profile' must be a JSON object"},
                                )
                                return
                            roadmap_profile = nested
                        else:
                            roadmap_profile = parsed_body

                try:
                    result = run_frontier_hardware_roadmap(profile=roadmap_profile, base_dir=root.parent)
                except (TypeError, ValueError) as exc:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": f"Invalid frontier roadmap profile value: {exc}"},
                    )
                    return
                status = HTTPStatus.OK if result.get("roadmap_passed") else HTTPStatus.INTERNAL_SERVER_ERROR
                self._send_json(status, result)
                return

            # 15. POST /api/codesign/envelope -> Live Extreme Stress & Reliability Envelope (Grid/CAE/Verify v11)
            if path == "/api/codesign/envelope":
                raw_len = self.headers.get("Content-Length", "0")
                try:
                    content_len = max(0, int(raw_len))
                except ValueError:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": "Invalid Content-Length header"},
                    )
                    return
                if content_len > 65536:
                    self._send_json(
                        HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                        {"error": "Envelope payload exceeds 64 KiB limit"},
                    )
                    return

                envelope_profile: dict[str, Any] | None = None
                if content_len > 0:
                    raw_body = self.rfile.read(content_len)
                    try:
                        parsed_body = json.loads(raw_body.decode("utf-8"))
                    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                        self._send_json(
                            HTTPStatus.BAD_REQUEST,
                            {"error": f"Invalid JSON body: {exc}"},
                        )
                        return
                    if parsed_body is not None and not isinstance(parsed_body, dict):
                        self._send_json(
                            HTTPStatus.BAD_REQUEST,
                            {"error": "JSON body must be an object of optional envelope profile parameters"},
                        )
                        return
                    if isinstance(parsed_body, dict):
                        nested = parsed_body.get("profile")
                        if nested is not None:
                            if not isinstance(nested, dict):
                                self._send_json(
                                    HTTPStatus.BAD_REQUEST,
                                    {"error": "'profile' must be a JSON object"},
                                )
                                return
                            envelope_profile = nested
                        else:
                            envelope_profile = parsed_body

                try:
                    result = run_campus_stress_envelope(profile=envelope_profile, base_dir=root.parent)
                except (TypeError, ValueError) as exc:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": f"Invalid stress envelope profile value: {exc}"},
                    )
                    return
                status = HTTPStatus.OK if result.get("envelope_passed") else HTTPStatus.INTERNAL_SERVER_ERROR
                self._send_json(status, result)
                return

            self._send_json(
                HTTPStatus.NOT_FOUND,
                {"error": "Not found", "path": path},
            )

    return ThreadingHTTPServer((host, port), NorthStarControlPlaneHandler)


def main(argv: list[str] | None = None) -> int:
    suite_root = Path(__file__).resolve().parent.parent.parent
    parser = argparse.ArgumentParser(
        description="NorthStar-Suite v13.0.0 Zero-Dep Live HTTP Control-Plane Server (15 Endpoints)"
    )
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Bind port (default: 8765)")
    parser.add_argument(
        "--suite-root",
        type=Path,
        default=suite_root,
        help="Path to northstar-suite root directory",
    )
    args = parser.parse_args(argv)

    server = create_server(args.suite_root, host=args.host, port=args.port)
    bind_host, bind_port = server.server_address
    print(f"[NorthStar-Suite Control Plane v13.0.0] Serving http://{bind_host}:{bind_port}")
    print("  Endpoints: /  /health  /api/bundle  /api/runtime  /api/engines  /api/summary  /api/proof/<repo>/<oracle>  POST /api/codesign  POST /api/codesign/pareto  POST /api/codesign/autotune  POST /api/codesign/resilience  POST /api/codesign/twin  GET|POST /api/codesign/certificate  GET|POST /api/codesign/roadmap  GET|POST /api/codesign/envelope")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
