#!/usr/bin/env python3
"""
Unit tests for NorthStar-Suite v1.0.0 Cryptographic Proof-Bundle Auditor & Portal Builder.

Verifies:
1. Deterministic SHA-256 Merkle Root computation (order-independent, tamper-sensitive).
2. Tampered frozen oracle hash detection (must fail audit & return non-zero exit code).
3. Dynamic discovery of newly added v4+ ORACLE*.sha256 manifests and results/*.json files.
4. Zero-CDN HTML5/SVG portal generation (zero http:// or https:// external links).
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SUITE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUITE_ROOT / "scripts"))

import audit_ecosystem  # noqa: E402
import build_portal  # noqa: E402


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _init_mock_repo(base_dir: Path, repo_id: str, oracle_rel: str, oracle_content: bytes, manifest_rel: str, result_name: str, result_payload: dict) -> Path:
    repo = base_dir / repo_id
    (repo / "oracle").mkdir(parents=True, exist_ok=True)
    (repo / "results").mkdir(parents=True, exist_ok=True)

    oracle_path = repo / oracle_rel
    oracle_path.parent.mkdir(parents=True, exist_ok=True)
    oracle_path.write_bytes(oracle_content)

    digest = _sha256_bytes(oracle_content)
    manifest_path = repo / manifest_rel
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(f"{digest}  {oracle_rel}\n", encoding="utf-8")

    (repo / "results" / result_name).write_text(json.dumps(result_payload, indent=2), encoding="utf-8")

    subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@northstar.local"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "NorthStar Test"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "add", "."], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "tag", "v4.0.0"], cwd=repo, check=True, capture_output=True)
    return repo


class TestNorthStarAuditor(unittest.TestCase):
    def test_merkle_root_determinism_and_sensitivity(self) -> None:
        leaves_a = [
            {"kind": "oracle", "repo": "northstar-cae", "path": "oracle/pde_oracle.hpp", "sha256": "a" * 64},
            {"kind": "oracle", "repo": "northstar-grid", "path": "oracle/ac_powerflow_oracle.hpp", "sha256": "b" * 64},
            {"kind": "result_json", "repo": "northstar-mat", "path": "results/mat_v3_results.json", "sha256": "c" * 64},
        ]
        leaves_b = list(reversed(leaves_a))

        m_a = audit_ecosystem.compute_merkle_tree(leaves_a)
        m_b = audit_ecosystem.compute_merkle_tree(leaves_b)

        self.assertEqual(m_a["merkle_root"], m_b["merkle_root"])
        self.assertEqual(len(m_a["merkle_root"]), 64)
        self.assertEqual(m_a["leaf_count"], 3)

        # Mutate 1 hex char in 1 leaf -> Merkle root MUST change
        leaves_tampered = [dict(x) for x in leaves_a]
        leaves_tampered[0]["sha256"] = "d" + "a" * 63
        m_tampered = audit_ecosystem.compute_merkle_tree(leaves_tampered)
        self.assertNotEqual(m_a["merkle_root"], m_tampered["merkle_root"])

    def test_tampered_oracle_fails_audit_and_exits_nonzero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            spec = [
                {
                    "id": "northstar-cae",
                    "name": "NorthStar-CAE",
                    "domain": "Multiphysics PDE",
                    "result_patterns": ["cae_v*_results.json"],
                }
            ]
            repo = _init_mock_repo(
                base,
                "northstar-cae",
                "oracle/pde_oracle.hpp",
                b"// frozen physics oracle v1\nint verify() { return 0; }\n",
                "ORACLE.sha256",
                "cae_v1_results.json",
                {"version": "1.0.0", "gpu_measured": False, "thermal_solver_benchmarks": []},
            )

            # 1. Clean repo passes
            bundle_ok, passed_ok = audit_ecosystem.audit_ecosystem(base, repo_specs=spec)
            self.assertTrue(passed_ok)
            self.assertEqual(bundle_ok["overall_status"], "PASS")
            self.assertEqual(bundle_ok["summary"]["oracles_passed"], 1)
            self.assertEqual(bundle_ok["summary"]["oracles_failed"], 0)

            # 2. Tamper 1 byte in frozen oracle -> MUST fail!
            oracle_file = repo / "oracle" / "pde_oracle.hpp"
            oracle_file.write_bytes(oracle_file.read_bytes() + b" ")

            bundle_bad, passed_bad = audit_ecosystem.audit_ecosystem(base, repo_specs=spec)
            self.assertFalse(passed_bad)
            self.assertEqual(bundle_bad["overall_status"], "FAIL")
            self.assertEqual(bundle_bad["summary"]["oracles_failed"], 1)
            self.assertEqual(bundle_bad["oracle_registry"][0]["status"], "FAIL")

            # Also verify CLI returns non-zero when run against a directory with failing repos
            out_json = base / "out.json"
            rc = audit_ecosystem.main(["--base-dir", str(base), "--output", str(out_json)])
            self.assertNotEqual(rc, 0)
            self.assertTrue(out_json.is_file())

    def test_dynamic_v4_oracle_and_result_discovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            spec = [
                {
                    "id": "northstar-grid",
                    "name": "NorthStar-Grid",
                    "domain": "Grid",
                    "result_patterns": ["grid_v*_results.json"],
                }
            ]
            repo = _init_mock_repo(
                base,
                "northstar-grid",
                "oracle/ac_powerflow_oracle.hpp",
                b"// v1 oracle\n",
                "oracle/ORACLE.sha256",
                "grid_v3_results.json",
                {"engine": "NorthStar-Grid v3.0.0", "gpu_measured": False, "continental_scaling": []},
            )

            # Dynamically drop a v4 oracle + v4 results JSON
            v4_bytes = b"// v4 stochastic opf oracle\n"
            (repo / "oracle" / "grid_v4_oracle.hpp").write_bytes(v4_bytes)
            (repo / "oracle" / "ORACLE_V4.sha256").write_text(
                f"{_sha256_bytes(v4_bytes)}  oracle/grid_v4_oracle.hpp\n", encoding="utf-8"
            )
            (repo / "results" / "grid_v4_results.json").write_text(
                json.dumps(
                    {
                        "engine": "NorthStar-Grid v4.0.0",
                        "gpu_measured": False,
                        "stochastic_opf": [
                            {"grid": "IEEE-118", "speedup_x": 14.2, "max_mismatch_pu": 1.2e-13, "oracle_ok": True}
                        ],
                    }
                ),
                encoding="utf-8",
            )

            bundle, ok = audit_ecosystem.audit_ecosystem(base, repo_specs=spec)
            self.assertTrue(ok)
            self.assertEqual(bundle["summary"]["oracles_passed"], 2)
            self.assertEqual(bundle["summary"]["total_ingested_result_jsons"], 2)
            self.assertGreaterEqual(bundle["summary"]["total_verified_checks"], 1)
            speedups = bundle["repositories"][0]["metrics"]["speedups"]
            self.assertTrue(any(s["speedup_x"] == 14.2 for s in speedups))

    def test_portal_zero_cdn_and_required_sections(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            spec = [
                {
                    "id": "northstar-mat",
                    "name": "NorthStar-Mat",
                    "domain": "Materials",
                    "result_patterns": ["mat_v*_results.json"],
                }
            ]
            _init_mock_repo(
                base,
                "northstar-mat",
                "oracle/md_oracle.hpp",
                b"// md oracle\n",
                "ORACLE.sha256",
                "mat_v1_results.json",
                {"project": "NorthStar-Mat", "version": "1.0.0", "gpu_measured": False, "md_benchmarks": []},
            )
            bundle, ok = audit_ecosystem.audit_ecosystem(base, repo_specs=spec)
            self.assertTrue(ok)

            html_doc = build_portal.build_portal_html(bundle)
            # Zero-CDN gate: no external http:// or https:// URLs anywhere in HTML
            self.assertIsNone(re.search(r"https?://", html_doc, re.IGNORECASE))
            # Contains Master Merkle Root and hardware truth
            self.assertIn(bundle["summary"]["merkle_root"], html_doc)
            self.assertIn("gpu_measured: false", html_doc)
            self.assertIn("Oracle Registry", html_doc)
            self.assertIn("NorthStar-Kernel", html_doc)


if __name__ == "__main__":
    unittest.main()
