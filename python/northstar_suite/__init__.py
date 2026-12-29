"""NorthStar-Suite v2.0.0 — Unified Cross-Domain C ABI Runtime Package."""

from __future__ import annotations

from .runtime import CrossDomainRuntime, run_co_design_pipeline

__version__ = "2.0.0"

__all__ = [
    "CrossDomainRuntime",
    "run_co_design_pipeline",
    "__version__",
]
