# NorthStar-Suite v2.0.0

**Unified Multi-Engine C ABI Runtime Orchestrator, Cryptographic Proof-Bundle Auditor & Zero-CDN Executive Command Portal**

Pure Python 3.12 standard library + `ctypes` + Bash. Zero external `pip` dependencies. Zero external CDN links. Strictly **read-only** across all 5 sibling NorthStar repositories.

## Architecture

NorthStar-Suite v2.0.0 unites all five sibling NorthStar C++ engines both **cryptographically** (via `ORACLE*.sha256` & Merkle Root auditing) and **at runtime** (via direct single-process `ctypes` orchestration of compiled `.so` shared libraries):

1. `northstar-grid` (`lib/libnorthstar_grid.so`) — IEEE-30 AC Power Flow, Continuation Power Flow `P-V` Voltage-Collapse Margin, `+25σ` WLS Cyber-Attack Defense
2. `northstar-cae` (`lib/libnorthstar_cae.so`) — 1000 W AI GPU Cold-Plate 2D Thermal Multigrid & Compliant Micro-Channel FSI
3. `northstar-mat` (`lib/libnorthstar_mat.so`, auto-detected) — NaCl Ewald Madelung, Li+ `CI-NEB` Battery Barrier & Cahn-Hilliard Phase-Field
4. `northstar-kernel` (`lib/libnorthstar_kernel.so`) — AVX2+FMA/F16C `ns_fp16_matmul`, `ns_awq_int4_g128_matmul` & `ns_streaming_sink_attn_step`
5. `northstar-verify` (`lib/libnorthstar_verify.so`) — Nonlinear Lyapunov Stability (`ns_verify_nra_lyapunov_safe`) & Infinite-Horizon `k`-Induction (`ns_verify_railway_kinduction`)

### What It Does

- **Unified Cross-Domain C ABI Runtime (`python/northstar_suite/runtime.py`):**
  - Loads the compiled `.so` shared libraries via `ctypes` in a single Python 3.12 process and executes an end-to-end **AI Data-Center Co-Design Pipeline** (`Grid -> CAE -> Mat -> Kernel -> Verify`).
  - Auto-detects `northstar-mat`'s `lib/libnorthstar_mat.so`: executes all 3 materials C ABI kernels when built, or gracefully marks `northstar-mat` as `pending` while running the remaining live `.so` engines.
  - Emits structured live execution telemetry (wall-clock latencies, `.so` SHA-256 digests, physics residuals, cyber localization, FP64 reference error bounds, and formal certification rates) to `results/cross_domain_runtime_v2.json`.
- **Dynamic Oracle Discovery & Verification (`scripts/audit_ecosystem.py`):**
  - Discovers every `ORACLE*.sha256` manifest (both repo root and `oracle/`) in all 5 sibling repositories without hardcoding versions.
  - Executes `sha256sum -c` on every manifest and exits **non-zero** if any frozen oracle or live C ABI engine fails verification.
  - Ingests `results/cross_domain_runtime_v2.json` alongside verified `results/*.json` receipts across all 5 repos and seals them into a canonical, deterministic **SHA-256 Binary Merkle Root** (`results/northstar_master_proof_bundle.json`).
- **Zero-CDN Executive Command Portal (`scripts/build_portal.py` -> `site/index.html`):**
  - Generates a self-contained dark-mode HTML5/SVG dashboard with **0 external `http://`/`https://` links**.
  - Includes a dedicated **Live C-ABI Co-Design** tab featuring a 5-stage inline SVG execution pipeline diagram, live multi-engine telemetry, `.so` SHA-256 copy controls, and verified physics/formal-proof bounds alongside `Overview`, per-domain tabs, and `Oracle Registry`.

## Quickstart & Verification Gate

```bash
./scripts/verify_ecosystem.sh
```

This single command runs all 5 verification gates:
1. Unit tests (`tests/test_auditor.py`) — Merkle determinism, tampered oracle failure detection, dynamic v4+ discovery, and Zero-CDN verification.
2. Live Cross-Domain C ABI Integration Test (`tests/test_cross_domain_e2e.py`) — executes `Grid -> CAE -> Mat -> Kernel -> Verify` via `ctypes` and enforces exact math/physics/formal bounds (`||r|| < 1e-11`, `0` cyber misses, `100%` formal certification).
3. Cross-repo read-only cryptographic audit (`scripts/audit_ecosystem.py`).
4. Self-contained portal build (`scripts/build_portal.py`).
5. Proof-bundle & runtime JSON schema check + Zero-CDN assertion on `site/index.html`.
