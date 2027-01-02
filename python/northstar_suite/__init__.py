"""NorthStar-Suite v13.0.0 — Unified 8-Repo Proof Auditor, 6-Engine C ABI Runtime, 7-Stage Co-Design, Pareto, SLA Auto-Tuner, 6-Shock Resilience, 24-Hour Digital-Twin, Auditable Compliance Certificate, Frontier Hardware Roadmap & Extreme Stress/Reliability Envelope Package."""

from __future__ import annotations

from .codesign_pipeline import (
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

__version__ = "13.0.0"

__all__ = [
    "CrossDomainRuntime",
    "MERKLE_ALGORITHM_ID",
    "build_merkle_tree",
    "canonicalize_leaf_records",
    "compute_pareto_dominance",
    "generate_inclusion_proof",
    "generate_inclusion_proof_from_hashes",
    "hash_leaf",
    "hash_node",
    "run_campus_autotuner",
    "run_campus_codesign",
    "run_campus_compliance_certificate",
    "run_campus_digital_twin",
    "run_campus_pareto_sweep",
    "run_campus_resilience_suite",
    "run_campus_stress_envelope",
    "run_co_design_pipeline",
    "run_frontier_hardware_roadmap",
    "verify_inclusion_proof",
    "__version__",
]
