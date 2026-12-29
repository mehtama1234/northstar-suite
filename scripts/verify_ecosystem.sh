#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "================================================================"
echo " NorthStar-Suite v1.0.0 — Ecosystem Cryptographic Verification"
echo "================================================================"

echo "[1/4] Running unit tests (tests/test_auditor.py)..."
python3 -m unittest discover -s tests -v

echo "[2/4] Auditing all 5 sibling NorthStar repositories (read-only)..."
python3 scripts/audit_ecosystem.py

echo "[3/4] Building Zero-CDN Executive Command Portal (site/index.html)..."
python3 scripts/build_portal.py

echo "[4/4] Enforcing Zero-CDN & Proof-Bundle JSON Schema Gates..."
python3 - <<'EOF'
import json, re, sys
from pathlib import Path

bundle_path = Path("results/northstar_master_proof_bundle.json")
html_path = Path("site/index.html")

if not bundle_path.is_file():
    sys.exit("FAIL: Missing results/northstar_master_proof_bundle.json")
if not html_path.is_file():
    sys.exit("FAIL: Missing site/index.html")

bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
required_top = ["schema", "suite_version", "overall_status", "hardware", "summary", "merkle", "repositories", "oracle_registry"]
for k in required_top:
    if k not in bundle:
        sys.exit(f"FAIL: Missing top-level key '{k}' in proof bundle")

if bundle["overall_status"] != "PASS":
    sys.exit(f"FAIL: Proof bundle overall_status is {bundle['overall_status']}")

s = bundle["summary"]
if s["repos_passed"] != 5 or s["total_repos"] != 5:
    sys.exit(f"FAIL: Expected 5/5 repos PASS, got {s['repos_passed']}/{s['total_repos']}")
if s["oracles_failed"] != 0 or s["oracles_passed"] < 1:
    sys.exit(f"FAIL: Oracle verification failed ({s['oracles_passed']}/{s['total_frozen_oracles']})")
if not re.fullmatch(r"[0-9a-f]{64}", s["merkle_root"]):
    sys.exit(f"FAIL: Invalid Merkle root: {s['merkle_root']}")

html_text = html_path.read_text(encoding="utf-8")
cdn_hits = re.findall(r"https?://[^\s\"'<>]+", html_text, flags=re.IGNORECASE)
if cdn_hits:
    sys.exit(f"FAIL: Zero-CDN violation! Found external URLs in site/index.html: {cdn_hits[:5]}")

if s["merkle_root"] not in html_text:
    sys.exit("FAIL: Master Merkle Root missing from site/index.html")

print(f"PASS: Proof bundle schema valid ({s['repos_passed']}/5 repos, {s['oracles_passed']}/{s['total_frozen_oracles']} oracles, {s['total_verified_checks']} checks)")
print(f"PASS: Zero-CDN verified on site/index.html (0 external URLs, {len(html_text):,} bytes)")
print(f"PASS: Master Merkle Root = {s['merkle_root']}")
EOF

echo "================================================================"
echo " ALL NORTHSTAR-SUITE VERIFICATION GATES PASSED (EXIT 0)"
echo "================================================================"
