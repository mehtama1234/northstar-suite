#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "================================================================"
echo " NorthStar-Suite v2.0.0 — Unified Multi-Engine & Proof Verification"
echo "================================================================"

echo "[1/5] Running auditor unit tests (tests/test_auditor.py)..."
python3 -m unittest tests/test_auditor.py -v

echo "[2/5] Running live cross-domain C ABI integration test (tests/test_cross_domain_e2e.py)..."
python3 -m unittest tests/test_cross_domain_e2e.py -v

echo "[3/5] Auditing all 5 sibling NorthStar repos + live C ABI telemetry (read-only)..."
python3 scripts/audit_ecosystem.py

echo "[4/5] Building Zero-CDN Executive Command Portal (site/index.html)..."
python3 scripts/build_portal.py

echo "[5/5] Enforcing Zero-CDN & Proof-Bundle / Runtime JSON Schema Gates..."
python3 - <<'EOF'
import json, re, sys
from pathlib import Path

bundle_path = Path("results/northstar_master_proof_bundle.json")
runtime_path = Path("results/cross_domain_runtime_v2.json")
html_path = Path("site/index.html")

for p in (bundle_path, runtime_path, html_path):
    if not p.is_file():
        sys.exit(f"FAIL: Missing required artifact {p}")

runtime = json.loads(runtime_path.read_text(encoding="utf-8"))
for k in (
    "schema", "suite_version", "overall_status", "engines_total",
    "engines_loaded", "engines_passed", "engines_pending", "engines_failed",
    "total_pipeline_ms", "co_design_summary", "engines",
):
    if k not in runtime:
        sys.exit(f"FAIL: Missing key '{k}' in {runtime_path}")
if runtime["schema"] != "northstar_cross_domain_runtime.v2":
    sys.exit(f"FAIL: Unexpected runtime schema: {runtime['schema']}")
if runtime["overall_status"] != "PASS" or runtime["engines_failed"] != 0:
    sys.exit(f"FAIL: Live C ABI runtime did not pass ({runtime['overall_status']}, failed={runtime['engines_failed']})")
if runtime["engines_loaded"] < 4 or runtime["engines_passed"] != runtime["engines_loaded"]:
    sys.exit(f"FAIL: Expected >=4 loaded engines passing, got {runtime['engines_passed']}/{runtime['engines_loaded']}")

bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
required_top = [
    "schema", "suite_version", "overall_status", "hardware", "summary",
    "merkle", "cross_domain_runtime", "repositories", "oracle_registry",
]
for k in required_top:
    if k not in bundle:
        sys.exit(f"FAIL: Missing top-level key '{k}' in proof bundle")

if bundle["suite_version"] != "2.0.0":
    sys.exit(f"FAIL: Expected suite_version 2.0.0, got {bundle['suite_version']}")
if bundle["overall_status"] != "PASS":
    sys.exit(f"FAIL: Proof bundle overall_status is {bundle['overall_status']}")
if not isinstance(bundle["cross_domain_runtime"], dict):
    sys.exit("FAIL: cross_domain_runtime missing from master proof bundle")

s = bundle["summary"]
if s["repos_passed"] != 5 or s["total_repos"] != 5:
    sys.exit(f"FAIL: Expected 5/5 repos PASS, got {s['repos_passed']}/{s['total_repos']}")
if s["oracles_failed"] != 0 or s["oracles_passed"] < 1:
    sys.exit(f"FAIL: Oracle verification failed ({s['oracles_passed']}/{s['total_frozen_oracles']})")
if s["live_cabi_status"] != "PASS":
    sys.exit(f"FAIL: Live C ABI summary status is {s['live_cabi_status']}")
if not re.fullmatch(r"[0-9a-f]{64}", s["merkle_root"]):
    sys.exit(f"FAIL: Invalid Merkle root: {s['merkle_root']}")

html_text = html_path.read_text(encoding="utf-8")
cdn_hits = re.findall(r"https?://[^\s\"'<>]+", html_text, flags=re.IGNORECASE)
if cdn_hits:
    sys.exit(f"FAIL: Zero-CDN violation! Found external URLs in site/index.html: {cdn_hits[:5]}")

if s["merkle_root"] not in html_text:
    sys.exit("FAIL: Master Merkle Root missing from site/index.html")
if "Live C-ABI Co-Design" not in html_text:
    sys.exit("FAIL: 'Live C-ABI Co-Design' tab missing from site/index.html")

print(
    f"PASS: Proof bundle v{bundle['suite_version']} valid "
    f"({s['repos_passed']}/5 repos, {s['oracles_passed']}/{s['total_frozen_oracles']} oracles, "
    f"{s['live_cabi_engines_passed']}/{s['live_cabi_engines_loaded']} live C-ABI engines PASS "
    f"[{s['live_cabi_engines_pending']} pending], {s['total_verified_checks']} checks)"
)
print(f"PASS: Zero-CDN verified on site/index.html (0 external URLs, {len(html_text):,} bytes)")
print(f"PASS: Master Merkle Root = {s['merkle_root']}")
EOF

echo "================================================================"
echo " ALL NORTHSTAR-SUITE v2.0.0 VERIFICATION GATES PASSED (EXIT 0)"
echo "================================================================"
