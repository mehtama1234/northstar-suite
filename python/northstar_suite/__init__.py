"""NorthStar-Suite v5.0.0 — Unified 7-Repo Proof Auditor, 6-Engine C ABI Runtime & Control-Plane Package."""

from __future__ import annotations

from .merkle import (
    ALGORITHM_ID as MERKLE_ALGORITHM_ID,
    build_merkle_tree,
    canonicalize_leaf_records,
    generate_inclusion_proof,
    generate_inclusion_proof_from_hashes,
    hash_leaf,
    hash_node,
    verify_inclusion_proof,
)
from .runtime import CrossDomainRuntime, run_co_design_pipeline

__version__ = "5.0.0"

__all__ = [
    "CrossDomainRuntime",
    "MERKLE_ALGORITHM_ID",
    "build_merkle_tree",
    "canonicalize_leaf_records",
    "generate_inclusion_proof",
    "generate_inclusion_proof_from_hashes",
    "hash_leaf",
    "hash_node",
    "run_co_design_pipeline",
    "verify_inclusion_proof",
    "__version__",
]
