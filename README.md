# NorthStar-Suite v1.0.0

**Unified Cross-NorthStar Cryptographic Proof-Bundle Auditor & Zero-CDN Executive Command Portal**

Pure Python 3.12 standard library + Bash. Zero external `pip` dependencies. Zero external CDN links. Strictly **read-only** across all 5 sibling NorthStar repositories.

## Architecture

NorthStar-Suite dynamically audits all five sibling NorthStar engineering repositories:

1. `northstar-kernel` — LLM Inference & SIMD Microkernels (AVX2+FMA/F16C, Streaming Attention, AWQ/MXFP4, C-ABI v4)
2. `northstar-cae` — Multiphysics PDE, 2D/3D Thermal Multigrid, CFD, CHT Coldplate, 3D Hex8 Elasticity & Helmholtz
3. `northstar-grid` — AC Power Flow (RCM-LU), SC-AC-OPF, Transient Stability, N-1-1 Cascade & 24h SCUC
4. `northstar-verify` — CDCL Inprocessing + DRAT Proof Certification, SMT Bit-Vectors, Certified MaxSAT & Raft/Railway BMC
5. `northstar-mat` — Molecular Dynamics, MLIP AVX2, 3D Ewald Electrostatics, Elastic Tensors, Docking & Retrosynthesis

### What It Does

- **Dynamic Oracle Discovery & Verification (`scripts/audit_ecosystem.py`):**
  - Discovers every `ORACLE*.sha256` manifest (both repo root and `oracle/`) in all 5 sibling repositories without hardcoding versions.
  - Executes `sha256sum -c` on every manifest and exits **non-zero** if any frozen oracle fails cryptographic verification.
  - Dynamically ingests verified `results/*.json` receipts across all 5 repos, extracting real measured speedups, precision/residual tables, and verified check counts.
  - Computes a canonical, deterministic **SHA-256 Binary Merkle Root** over all frozen oracle hashes and ingested result JSON hashes, writing `results/northstar_master_proof_bundle.json`.
- **Zero-CDN Executive Command Portal (`scripts/build_portal.py` -> `site/index.html`):**
  - Generates a self-contained dark-mode HTML5/SVG dashboard with **0 external `http://`/`https://` links**.
  - Top KPI strip: Audited Repositories, Frozen Oracles Verified, Verified Checks/Rows, Click-to-Copy Master Merkle Root, and Hardware Profile (`4-core x86_64 AVX2+FMA`, `gpu_measured: false`).
  - Interactive domain tabs (`Overview`, `NorthStar-Kernel`, `NorthStar-CAE`, `NorthStar-Grid`, `NorthStar-Verify`, `NorthStar-Mat`, `Oracle Registry`) with inline SVG speedup bar charts, precision/residual tables, and a searchable cryptographic oracle hash registry.

## Quickstart & Verification Gate

```bash
./scripts/verify_ecosystem.sh
```

This single command runs:
1. Unit tests (`tests/test_auditor.py`) — Merkle determinism, tampered oracle failure detection, dynamic v4+ discovery, and Zero-CDN verification.
2. Cross-repo read-only cryptographic audit (`scripts/audit_ecosystem.py`).
3. Self-contained portal build (`scripts/build_portal.py`).
4. Proof-bundle JSON schema check & Zero-CDN assertion on `site/index.html`.
