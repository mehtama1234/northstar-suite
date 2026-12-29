# NorthStar-Suite v4.0.0

**Unified 6-Engine C ABI Runtime Orchestrator, RFC-6962 Merkle-Proof Auditor, Live HTTP Control-Plane & Zero-CDN Command Portal**

Pure Python 3.12 standard library + `ctypes` + `http.server` + Bash. Zero external `pip` dependencies. Zero external CDN links. Strictly **read-only** across all 6 sibling NorthStar repositories.

## Architecture

NorthStar-Suite v4.0.0 unites all six sibling NorthStar C++ engines both **cryptographically** (via `ORACLE*.sha256` & RFC-6962 domain-separated SHA-256 Merkle Inclusion Proofs) and **at runtime** (via direct single-process `ctypes` orchestration of compiled `.so` shared libraries):

1. `northstar-grid` (`lib/libnorthstar_grid.so`, ABI v6) — IEEE-30 AC Power Flow, Continuation Power Flow `P-V` Voltage-Collapse Margin, `+25σ` WLS Cyber-Attack Defense, 4-Terminal ±500 kV VSC-HVDC Hybrid AC/DC (`ns_grid_hvdc_hybrid_ieee30`), & 3-Phase IEEE-123 Distribution Rebalancing (`ns_grid_3phase_rebalance_123`)
2. `northstar-cae` (`lib/libnorthstar_cae.so`, ABI v6) — 1000 W AI GPU Cold-Plate 2D Thermal Multigrid, Compliant Micro-Channel FSI, NACA 0012/2412 Vortex-Panel Aerodynamics (`ns_cae_airfoil_cl`), & 2D Symplectic Acoustic Wave (`ns_cae_acoustic_wave_2d`)
3. `northstar-mat` (`lib/libnorthstar_mat.so`, ABI v5/v6 auto-detected) — NaCl Ewald Madelung, Li+ `CI-NEB` Battery Barrier, Cahn-Hilliard Phase-Field, plus auto-detected v6 `ns_mat_lbm_poiseuille` & `ns_mat_phonon_dispersion` when `abi >= 6`
4. `northstar-kernel` (`lib/libnorthstar_kernel.so`) — AVX2+FMA/F16C `ns_fp16_matmul`, `ns_awq_int4_g128_matmul` & `ns_streaming_sink_attn_step`
5. `northstar-verify` (`lib/libnorthstar_verify.so`, ABI v5/v6 auto-detected) — Nonlinear Lyapunov Stability (`ns_verify_nra_lyapunov_safe`), Infinite-Horizon `k`-Induction (`ns_verify_railway_kinduction`), plus auto-detected v6 `ns_verify_euf_equiv` & `ns_verify_lia_branch_bound` when `abi >= 6`
6. `northstar-quantum` (`lib/libnorthstar_quantum.so`, ABI v3) — GHZ Statevector (`ns_quantum_ghz_statevec`), 1024-Qubit Stabilizer (`ns_quantum_stabilizer_1024`), VQE H2 (`ns_quantum_vqe_h2`), Surface-Code QEC (`ns_quantum_surface_code_qec`), 50-Qubit MPS (`ns_quantum_mps_ghz_50q`), QAOA Max-Cut (`ns_quantum_qaoa_maxcut`), & Shor Factorization `N = 15, 21` (`ns_quantum_shor_factor`)

### Key Components

- **RFC-6962 Cryptographic Merkle Inclusion Proof Engine (`python/northstar_suite/merkle.py`):**
  - Domain-separated SHA-256 binary Merkle tree (`0x00 || leaf`, `0x01 || left || right`) with `build_merkle_tree(leaves)`, `generate_inclusion_proof(leaves, index)`, and standalone `verify_inclusion_proof(leaf_hash, proof_path, expected_root) -> bool`.
  - Every audited frozen oracle in `results/northstar_master_proof_bundle.json` carries a verifiable `leaf_index` and `leaf_hash` supporting compact `O(log N)` inclusion proofs against the Master Merkle Root.
- **Unified 6-Engine Cross-Domain C ABI Runtime (`python/northstar_suite/runtime.py`):**
  - Loads all available compiled `.so` shared libraries via `ctypes` in a single Python 3.12 process and executes the 6-stage **AI Data-Center & Quantum Co-Design Pipeline v4** (`Grid -> CAE -> Mat -> Kernel -> Verify -> Quantum`).
  - Invokes all v6/v3 native C ABI endpoints alongside existing v5/v1 endpoints and auto-detects v6 Mat & Verify symbols when `abi >= 6`.
  - Emits structured live execution telemetry to `results/cross_domain_runtime_v4.json` (`schema: northstar_cross_domain_runtime.v4`).
- **Dynamic 6-Repo Proof-Bundle Auditor (`scripts/audit_ecosystem.py`):**
  - Discovers every `ORACLE*.sha256` manifest and verified `results/*.json` across all 6 sibling repos, runs `sha256sum -c`, ingests live C ABI v4 telemetry, and seals everything under the RFC-6962 Master Merkle Root in `results/northstar_master_proof_bundle.json` (`schema: northstar_master_proof_bundle.v4`).
- **Zero-Dep Live HTTP Control-Plane Server (`python/northstar_suite/server.py`):**
  - Pure Python stdlib `ThreadingHTTPServer` serving 7 endpoints:
    - `GET /` — Zero-CDN interactive Executive Command Portal (`site/index.html`)
    - `GET /health` — JSON health, loaded engines, Master Merkle Root & oracle counts
    - `GET /api/bundle` — Full `results/northstar_master_proof_bundle.json`
    - `GET /api/runtime` — Full `results/cross_domain_runtime_v4.json`
    - `GET /api/engines` — Structured JSON summary of all 6 live C-ABI engines (version, ABI level, `.so` SHA-256, live latency ms, checks passed, status)
    - `GET /api/summary` — Compact executive KPI JSON (repos, frozen oracles, verified checks, Merkle root, total live pipeline ms)
    - `GET /api/proof/<repo>/<oracle_basename>` — Live on-the-fly verified `O(log N)` RFC-6962 Merkle inclusion proof JSON
- **Zero-CDN Executive Command Portal (`scripts/build_portal.py` -> `site/index.html`):**
  - Self-contained dark-mode HTML5/SVG dashboard with **0 external `http://`/`https://` links**, featuring the 6-stage **Live C-ABI Co-Design** SVG pipeline, **Live C-ABI Engine Latency Breakdown** SVG bar chart (`/api/engines`), all v6/v3 live telemetry KPIs, **NorthStar-Quantum** domain tab, and interactive **Merkle Inclusion Verifier**.

## Quickstart & Verification Gate

```bash
./scripts/verify_ecosystem.sh
```

Runs all 6 verification gates:
1. Auditor & RFC-6962 Merkle proof unit tests (`tests/test_auditor.py`).
2. Live 6-Engine Cross-Domain C ABI Integration Test (`tests/test_cross_domain_e2e.py`).
3. Cross-repo read-only cryptographic audit (`scripts/audit_ecosystem.py`).
4. Zero-CDN portal build (`scripts/build_portal.py`).
5. Live HTTP Control-Plane server E2E test (`tests/test_server_e2e.py`) testing all 7 HTTP endpoints on an ephemeral port (`port=0`).
6. Proof-bundle & runtime v4 JSON schema check, full-registry `O(log N)` Merkle inclusion verification, and Zero-CDN assertion on `site/index.html`.

### Running the Live Control-Plane Server

```bash
PYTHONPATH=python python3 -m northstar_suite.server --host 127.0.0.1 --port 8765
```
