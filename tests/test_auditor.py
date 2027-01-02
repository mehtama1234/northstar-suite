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
            self.assertIn("Merkle Inclusion Verifier", html_doc)
            self.assertIn("NorthStar-Kernel", html_doc)
            self.assertIn("NorthStar-Quantum", html_doc)

    def test_rfc6962_merkle_inclusion_proofs_and_tamper_detection(self) -> None:
        sys.path.insert(0, str(SUITE_ROOT / "python"))
        from northstar_suite.merkle import (
            build_merkle_tree,
            generate_inclusion_proof,
            hash_leaf,
            hash_node,
            verify_inclusion_proof,
        )

        # Verify RFC-6962 domain separation: H(0x00 || x) != H(0x01 || left || right)
        leaf_d = hash_leaf(b"northstar-oracle")
        self.assertEqual(leaf_d, hashlib.sha256(b"\x00northstar-oracle").digest())
        node_d = hash_node(leaf_d, leaf_d)
        self.assertEqual(node_d, hashlib.sha256(b"\x01" + leaf_d + leaf_d).digest())

        # Test across tree sizes N = 1, 2, 3, 7, 16
        for n in (1, 2, 3, 7, 16):
            leaves = [f"oracle-leaf-{i}" for i in range(n)]
            tree = build_merkle_tree(leaves)
            root = tree["merkle_root"]
            self.assertEqual(tree["leaf_count"], n)

            for idx in range(n):
                proof = generate_inclusion_proof(leaves, idx)
                self.assertEqual(proof["merkle_root"], root)
                self.assertEqual(proof["leaf_index"], idx)
                self.assertEqual(proof["tree_size"], n)
                self.assertTrue(
                    verify_inclusion_proof(proof["leaf_hash"], proof["proof_path"], root),
                    f"Valid proof failed for N={n}, idx={idx}",
                )

                # Tampered leaf hash MUST fail
                bad_leaf = ("0" if proof["leaf_hash"][0] != "0" else "1") + proof["leaf_hash"][1:]
                self.assertFalse(verify_inclusion_proof(bad_leaf, proof["proof_path"], root))

                # Tampered root MUST fail
                bad_root = ("0" if root[0] != "0" else "1") + root[1:]
                self.assertFalse(verify_inclusion_proof(proof["leaf_hash"], proof["proof_path"], bad_root))

                # Tampered sibling hash in proof path MUST fail (when N > 1)
                if proof["proof_path"]:
                    tampered_path = [dict(step) for step in proof["proof_path"]]
                    h0 = tampered_path[0]["hash"]
                    tampered_path[0]["hash"] = ("0" if h0[0] != "0" else "1") + h0[1:]
                    self.assertFalse(verify_inclusion_proof(proof["leaf_hash"], tampered_path, root))

    def test_audited_oracle_leaf_index_and_optional_pending_quantum(self) -> None:
        sys.path.insert(0, str(SUITE_ROOT / "python"))
        from northstar_suite.merkle import (
            generate_inclusion_proof_from_hashes,
            verify_inclusion_proof,
        )

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            specs = [
                {
                    "id": "northstar-cae",
                    "name": "NorthStar-CAE",
                    "domain": "Multiphysics PDE",
                    "result_patterns": ["cae_v*_results.json"],
                },
                {
                    "id": "northstar-quantum",
                    "name": "NorthStar-Quantum",
                    "domain": "Quantum",
                    "result_patterns": ["quantum_v*_results.json"],
                    "optional_pending": True,
                },
            ]
            _init_mock_repo(
                base,
                "northstar-cae",
                "oracle/pde_oracle.hpp",
                b"// pde oracle\n",
                "ORACLE.sha256",
                "cae_v1_results.json",
                {"version": "1.0.0", "gpu_measured": False, "thermal_solver_benchmarks": []},
            )

            # northstar-quantum does not exist yet -> audit must still PASS with 1 pending repo
            bundle, ok = audit_ecosystem.audit_ecosystem(base, repo_specs=specs)
            self.assertTrue(ok)
            self.assertEqual(bundle["schema"], "northstar_master_proof_bundle.v11")
            self.assertEqual(bundle["suite_version"], "11.0.0")
            self.assertEqual(bundle["summary"]["repos_passed"], 1)
            self.assertEqual(bundle["summary"]["repos_pending"], 1)
            self.assertEqual(bundle["summary"]["repos_failed"], 0)

            # Every audited oracle has a verifiable leaf_index
            oracle = bundle["oracle_registry"][0]
            self.assertIsInstance(oracle["leaf_index"], int)
            leaf_hashes = [lf["leaf_hash"] for lf in bundle["merkle"]["leaves"]]
            proof = generate_inclusion_proof_from_hashes(leaf_hashes, oracle["leaf_index"])
            self.assertTrue(
                verify_inclusion_proof(
                    proof["leaf_hash"],
                    proof["proof_path"],
                    bundle["merkle"]["merkle_root"],
                )
            )

    def test_optional_and_present_northstar_eda_provenance_audit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            specs = [
                {
                    "id": "northstar-eda",
                    "name": "NorthStar-EDA",
                    "domain": "Autonomous Silicon Design",
                    "result_patterns": [],
                    "audit_mode": "provenance_doc",
                    "provenance_doc": "docs/PROVENANCE_AUDIT.md",
                    "optional_pending": True,
                },
                {
                    "id": "northstar-cae",
                    "name": "NorthStar-CAE",
                    "domain": "Multiphysics PDE",
                    "result_patterns": ["cae_v*_results.json"],
                },
            ]
            _init_mock_repo(
                base,
                "northstar-cae",
                "oracle/pde_oracle.hpp",
                b"// pde oracle\n",
                "ORACLE.sha256",
                "cae_v1_results.json",
                {"version": "1.0.0", "gpu_measured": False, "thermal_solver_benchmarks": []},
            )

            # 1. Absent northstar-eda in synthetic fixture -> pending & overall PASS
            b1, ok1 = audit_ecosystem.audit_ecosystem(base, repo_specs=specs)
            self.assertTrue(ok1)
            self.assertEqual(b1["summary"]["repos_passed"], 1)
            self.assertEqual(b1["summary"]["repos_pending"], 1)

            # 2. Present northstar-eda with docs/PROVENANCE_AUDIT.md -> PASS & Merkle-pinned
            eda_dir = base / "northstar-eda"
            (eda_dir / "docs").mkdir(parents=True, exist_ok=True)
            prov_text = (
                "# NorthStar-EDA `v15.0.0` Provenance Audit\n"
                "- **Total Audited Components:** **104**\n"
                "| **Tier A** | def | **35** | **17** | **52** |\n"
                "| **Tier B** | def | **36** | **8** | **44** |\n"
                "| **Tier C** | def | **5** | **3** | **8** |\n"
            )
            (eda_dir / "docs" / "PROVENANCE_AUDIT.md").write_text(prov_text, encoding="utf-8")
            subprocess.run(["git", "init", "-b", "main"], cwd=eda_dir, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.email", "test@northstar.local"], cwd=eda_dir, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.name", "NorthStar Test"], cwd=eda_dir, check=True, capture_output=True)
            subprocess.run(["git", "add", "."], cwd=eda_dir, check=True, capture_output=True)
            subprocess.run(["git", "commit", "-m", "init"], cwd=eda_dir, check=True, capture_output=True)

            b2, ok2 = audit_ecosystem.audit_ecosystem(base, repo_specs=specs)
            self.assertTrue(ok2)
            self.assertEqual(b2["summary"]["repos_passed"], 2)
            self.assertEqual(b2["summary"]["repos_pending"], 0)
            eda_rep = next(r for r in b2["repositories"] if r["id"] == "northstar-eda")
            self.assertEqual(eda_rep["version"], "v15.0.0")
            self.assertEqual(eda_rep["provenance_audit"]["audited_components"], 104)
            self.assertIsInstance(eda_rep["provenance_audit"]["leaf_index"], int)
            self.assertNotEqual(b1["merkle"]["merkle_root"], b2["merkle"]["merkle_root"])

    def test_optional_and_present_northstar_or_audit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            specs = [
                {
                    "id": "northstar-or",
                    "name": "NorthStar-OR",
                    "domain": "39-Domain Operations Research",
                    "result_patterns": ["*_leaderboard.json", "leaderboard.json"],
                    "optional_pending": True,
                },
                {
                    "id": "northstar-cae",
                    "name": "NorthStar-CAE",
                    "domain": "Multiphysics PDE",
                    "result_patterns": ["cae_v*_results.json"],
                },
            ]
            _init_mock_repo(
                base,
                "northstar-cae",
                "oracle/pde_oracle.hpp",
                b"// pde oracle\n",
                "ORACLE.sha256",
                "cae_v1_results.json",
                {"version": "1.0.0", "gpu_measured": False, "thermal_solver_benchmarks": []},
            )

            # 1. Absent northstar-or in synthetic fixture -> optional pending & overall PASS
            b1, ok1 = audit_ecosystem.audit_ecosystem(base, repo_specs=specs)
            self.assertTrue(ok1)
            self.assertEqual(b1["summary"]["repos_passed"], 1)
            self.assertEqual(b1["summary"]["repos_pending"], 1)
            self.assertEqual(b1["summary"]["repos_failed"], 0)

            # 2. Present northstar-or with oracle/ORACLE.sha256 & leaderboard JSON -> PASS & Merkle-pinned
            _init_mock_repo(
                base,
                "northstar-or",
                "oracle/verify.py",
                b"# frozen northstar-or verifier\n",
                "oracle/ORACLE.sha256",
                "mlkem_leaderboard.json",
                {
                    "domain": "MLKEM_NTT",
                    "solvers": {
                        "mlkem_v1_avx2": {
                            "splits": {
                                "test_heldout": {
                                    "feasible": 4,
                                    "total": 4,
                                    "speedup_vs_numpy": 42.5,
                                }
                            }
                        }
                    },
                },
            )
            b2, ok2 = audit_ecosystem.audit_ecosystem(base, repo_specs=specs)
            self.assertTrue(ok2)
            self.assertEqual(b2["summary"]["repos_passed"], 2)
            self.assertEqual(b2["summary"]["repos_pending"], 0)
            self.assertEqual(b2["summary"]["oracles_passed"], 2)
            or_rep = next(r for r in b2["repositories"] if r["id"] == "northstar-or")
            self.assertEqual(or_rep["status"], "PASS")
            self.assertEqual(or_rep["metrics"]["verified_checks_count"], 4)
            self.assertTrue(any(s["speedup_x"] == 42.5 for s in or_rep["metrics"]["speedups"]))
            self.assertNotEqual(b1["merkle"]["merkle_root"], b2["merkle"]["merkle_root"])


if __name__ == "__main__":
    unittest.main()
