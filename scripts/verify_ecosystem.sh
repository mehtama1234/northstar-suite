#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "========================================================================"
echo " NorthStar-Suite v13.0.0 — 8-Repo, 58-Oracle, 6-Engine, Pareto, AutoTune, Resilience, 24h Twin, Compliance Cert, Frontier Roadmap & Stress Envelope"
echo "========================================================================"

echo "[1/7] Running auditor & RFC-6962 Merkle proof unit tests (tests/test_auditor.py)..."
python3 -m unittest tests/test_auditor.py -v

echo "[2/7] Running live 6-engine cross-domain C ABI integration test (tests/test_cross_domain_e2e.py)..."
python3 -m unittest tests/test_cross_domain_e2e.py -v

echo "[3/7] Running live 7-stage Co-Design, Pareto, SLA Auto-Tuner, 6-Shock Resilience, 24h Twin, Compliance Cert, Frontier Roadmap & Stress Envelope E2E test (tests/test_codesign_e2e.py)..."
python3 -m unittest tests/test_codesign_e2e.py -v

echo "[4/7] Auditing all 8 sibling NorthStar repos + live C ABI v13, Co-Design, Pareto, Auto-Tuner, Resilience, 24h Twin, Compliance Cert, Frontier Roadmap & Stress Envelope telemetry (read-only)..."
python3 scripts/audit_ecosystem.py

echo "[5/7] Building Zero-CDN Executive Command Portal (site/index.html)..."
python3 scripts/build_portal.py

echo "[6/7] Running live 15-endpoint HTTP Control-Plane server E2E test (tests/test_server_e2e.py)..."
python3 -m unittest tests/test_server_e2e.py -v

echo "[7/7] Enforcing Zero-CDN, 9x Merkle Proof & JSON Schema Gates..."
PYTHONPATH=python python3 - <<'EOF'
import json, re, sys
from pathlib import Path
from northstar_suite.merkle import (
    generate_inclusion_proof_from_hashes,
    verify_inclusion_proof,
)

bundle_path = Path("results/northstar_master_proof_bundle.json")
runtime_path = Path("results/cross_domain_runtime_v13.json")
codesign_path = Path("results/codesign_campus_v13.json")
pareto_path = Path("results/codesign_pareto_v13.json")
autotune_path = Path("results/codesign_autotune_v13.json")
resilience_path = Path("results/codesign_resilience_v13.json")
twin_path = Path("results/codesign_twin_v13.json")
cert_path = Path("results/codesign_certificate_v13.json")
roadmap_path = Path("results/codesign_roadmap_v13.json")
envelope_path = Path("results/codesign_envelope_v13.json")
html_path = Path("site/index.html")

for p in (bundle_path, runtime_path, codesign_path, pareto_path, autotune_path, resilience_path, twin_path, cert_path, roadmap_path, envelope_path, html_path):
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
if runtime["schema"] != "northstar_cross_domain_runtime.v13":
    sys.exit(f"FAIL: Unexpected runtime schema: {runtime['schema']}")
if runtime["suite_version"] != "13.0.0":
    sys.exit(f"FAIL: Unexpected runtime suite_version: {runtime['suite_version']}")
if runtime["engines_total"] != 6:
    sys.exit(f"FAIL: Expected 6 engines_total, got {runtime['engines_total']}")
if runtime["overall_status"] != "PASS" or runtime["engines_failed"] != 0:
    sys.exit(f"FAIL: Live C ABI runtime did not pass ({runtime['overall_status']}, failed={runtime['engines_failed']})")
if runtime["engines_loaded"] != 6 or runtime["engines_passed"] != 6:
    sys.exit(f"FAIL: Expected 6/6 loaded engines passing, got {runtime['engines_passed']}/{runtime['engines_loaded']}")
if not runtime.get("measured_on_silicon") or runtime.get("gpu_measured"):
    sys.exit("FAIL: Runtime telemetry hardware truth flags violated")

codesign = json.loads(codesign_path.read_text(encoding="utf-8"))
if codesign.get("schema") != "northstar_campus_codesign.v13" or codesign.get("suite_version") != "13.0.0":
    sys.exit(f"FAIL: Unexpected codesign schema/version: {codesign.get('schema')} / {codesign.get('suite_version')}")
if not codesign.get("all_stages_passed") or codesign.get("stages_passed") != 7:
    sys.exit(f"FAIL: Campus Co-Design did not pass all 7 stages ({codesign.get('stages_passed')}/7)")
if not codesign.get("measured_on_silicon") or codesign.get("gpu_measured"):
    sys.exit("FAIL: Co-Design telemetry hardware truth flags violated")
cd_receipt = codesign["merkle_receipt"]
cd_root = cd_receipt["merkle_root"]
if not re.fullmatch(r"[0-9a-f]{64}", cd_root):
    sys.exit(f"FAIL: Invalid Co-Design Merkle root: {cd_root}")
for sp in cd_receipt["stage_proofs"]:
    if not verify_inclusion_proof(sp["leaf_hash"], sp["proof_path"], cd_root):
        sys.exit(f"FAIL: Co-Design stage Merkle proof failed for {sp['stage_id']}")

pareto = json.loads(pareto_path.read_text(encoding="utf-8"))
if pareto.get("schema") != "northstar_campus_pareto.v13" or pareto.get("suite_version") != "13.0.0":
    sys.exit(f"FAIL: Unexpected pareto schema/version: {pareto.get('schema')} / {pareto.get('suite_version')}")
if not pareto.get("all_points_verified") or pareto.get("points_total") != 6:
    sys.exit(f"FAIL: Pareto sweep did not verify all 6 points ({pareto.get('points_total')})")
if not pareto.get("measured_on_silicon") or pareto.get("gpu_measured"):
    sys.exit("FAIL: Pareto telemetry hardware truth flags violated")
par_receipt = pareto["merkle_receipt"]
par_root = par_receipt["merkle_root"]
if not re.fullmatch(r"[0-9a-f]{64}", par_root):
    sys.exit(f"FAIL: Invalid Pareto Merkle root: {par_root}")
for pp in par_receipt["point_proofs"]:
    if not verify_inclusion_proof(pp["leaf_hash"], pp["proof_path"], par_root):
        sys.exit(f"FAIL: Pareto point Merkle proof failed for {pp['config_id']}")

autotune = json.loads(autotune_path.read_text(encoding="utf-8"))
if autotune.get("schema") != "northstar_campus_autotune.v13" or autotune.get("suite_version") != "13.0.0":
    sys.exit(f"FAIL: Unexpected autotune schema/version: {autotune.get('schema')} / {autotune.get('suite_version')}")
if not autotune.get("sla_satisfied") or autotune.get("overall_status") != "PASS":
    sys.exit(f"FAIL: SLA Auto-Tuner did not satisfy default SLA ({autotune.get('overall_status')})")
if not autotune.get("measured_on_silicon") or autotune.get("gpu_measured"):
    sys.exit("FAIL: Auto-Tuner telemetry hardware truth flags violated")
at_receipt = autotune["merkle_receipt"]
at_root = at_receipt["merkle_root"]
if not re.fullmatch(r"[0-9a-f]{64}", at_root):
    sys.exit(f"FAIL: Invalid Auto-Tuner Merkle root: {at_root}")
for cp in at_receipt["candidate_proofs"]:
    if not verify_inclusion_proof(cp["leaf_hash"], cp["proof_path"], at_root):
        sys.exit(f"FAIL: Auto-Tuner candidate Merkle proof failed for {cp['config_id']}")
dp = at_receipt["decision_proof"]
if not verify_inclusion_proof(dp["leaf_hash"], dp["proof_path"], at_root):
    sys.exit("FAIL: Auto-Tuner decision Merkle proof failed")

resilience = json.loads(resilience_path.read_text(encoding="utf-8"))
if resilience.get("schema") != "northstar_campus_resilience.v13" or resilience.get("suite_version") != "13.0.0":
    sys.exit(f"FAIL: Unexpected resilience schema/version: {resilience.get('schema')} / {resilience.get('suite_version')}")
if not resilience.get("all_shocks_passed") or resilience.get("shocks_passed") != 6 or resilience.get("shocks_total") != 6:
    sys.exit(f"FAIL: Resilience suite did not pass all 6 shocks ({resilience.get('shocks_passed')}/{resilience.get('shocks_total')})")
if not resilience.get("measured_on_silicon") or resilience.get("gpu_measured"):
    sys.exit("FAIL: Resilience telemetry hardware truth flags violated")
rs_receipt = resilience["merkle_receipt"]
rs_root = rs_receipt["merkle_root"]
if not re.fullmatch(r"[0-9a-f]{64}", rs_root):
    sys.exit(f"FAIL: Invalid Resilience Merkle root: {rs_root}")
for sp in rs_receipt["shock_proofs"]:
    if not verify_inclusion_proof(sp["leaf_hash"], sp["proof_path"], rs_root):
        sys.exit(f"FAIL: Resilience shock Merkle proof failed for {sp['shock_id']}")

twin = json.loads(twin_path.read_text(encoding="utf-8"))
if twin.get("schema") != "northstar_campus_twin.v13" or twin.get("suite_version") != "13.0.0":
    sys.exit(f"FAIL: Unexpected digital-twin schema/version: {twin.get('schema')} / {twin.get('suite_version')}")
if not twin.get("all_hours_within_sla") or twin.get("overall_status") != "PASS" or twin.get("hours_total") != 24:
    sys.exit(f"FAIL: 24h Digital-Twin did not pass all 24 hours within SLA ({twin.get('overall_status')})")
if twin.get("summary", {}).get("drift_hours") != 0:
    sys.exit(f"FAIL: Expected 0 drift_hours, got {twin.get('summary', {}).get('drift_hours')}")
if not twin.get("measured_on_silicon") or twin.get("gpu_measured"):
    sys.exit("FAIL: Digital-Twin telemetry hardware truth flags violated")
tw_receipt = twin["merkle_receipt"]
tw_root = tw_receipt["merkle_root"]
if not re.fullmatch(r"[0-9a-f]{64}", tw_root):
    sys.exit(f"FAIL: Invalid Digital-Twin Merkle root: {tw_root}")
if tw_receipt.get("leaf_count") != 24 or tw_receipt.get("tree_height") != 5:
    sys.exit(f"FAIL: Expected 24 leaves / height 5 for Digital-Twin Merkle tree, got {tw_receipt.get('leaf_count')}/{tw_receipt.get('tree_height')}")
for hp in tw_receipt["hour_proofs"]:
    if not verify_inclusion_proof(hp["leaf_hash"], hp["proof_path"], tw_root):
        sys.exit(f"FAIL: Digital-Twin hour Merkle proof failed for hour {hp['hour']}")

cert = json.loads(cert_path.read_text(encoding="utf-8"))
if cert.get("schema") != "northstar_campus_certificate.v13" or cert.get("suite_version") != "13.0.0":
    sys.exit(f"FAIL: Unexpected compliance certificate schema/version: {cert.get('schema')} / {cert.get('suite_version')}")
if not cert.get("certificate_passed") or cert.get("overall_status") != "PASS" or cert.get("checks_passed") != 6 or cert.get("checks_total") != 6:
    sys.exit(f"FAIL: Compliance Certificate did not pass all 6 pillars ({cert.get('checks_passed')}/{cert.get('checks_total')})")
if not cert.get("measured_on_silicon") or cert.get("gpu_measured"):
    sys.exit("FAIL: Compliance Certificate hardware truth flags violated")
cert_receipt = cert["merkle_receipt"]
cert_root = cert["certificate_merkle_root_sha256"]
if cert_root != cert_receipt["merkle_root"] or not re.fullmatch(r"[0-9a-f]{64}", cert_root):
    sys.exit(f"FAIL: Invalid Compliance Certificate Merkle root: {cert_root}")
if cert_receipt.get("leaf_count") != 9:
    sys.exit(f"FAIL: Expected 9 leaves for Compliance Certificate Merkle tree, got {cert_receipt.get('leaf_count')}")
for cp in cert_receipt["check_proofs"] + cert_receipt["oracle_proofs"]:
    if not verify_inclusion_proof(cp["leaf_hash"], cp["proof_path"], cert_root):
        sys.exit(f"FAIL: Compliance Certificate Merkle proof failed for {cp}")

roadmap = json.loads(roadmap_path.read_text(encoding="utf-8"))
if roadmap.get("schema") != "northstar_frontier_roadmap.v13" or roadmap.get("suite_version") != "13.0.0":
    sys.exit(f"FAIL: Unexpected frontier roadmap schema/version: {roadmap.get('schema')} / {roadmap.get('suite_version')}")
if not roadmap.get("roadmap_passed") or roadmap.get("overall_status") != "PASS" or roadmap.get("checks_passed") != 6 or roadmap.get("checks_total") != 6:
    sys.exit(f"FAIL: Frontier Hardware Roadmap did not pass all 6 pillars ({roadmap.get('checks_passed')}/{roadmap.get('checks_total')})")
if not roadmap.get("measured_on_silicon") or roadmap.get("gpu_measured"):
    sys.exit("FAIL: Frontier Hardware Roadmap hardware truth flags violated")
road_receipt = roadmap["merkle_receipt"]
road_root = roadmap["roadmap_merkle_root_sha256"]
if road_root != road_receipt["merkle_root"] or not re.fullmatch(r"[0-9a-f]{64}", road_root):
    sys.exit(f"FAIL: Invalid Frontier Hardware Roadmap Merkle root: {road_root}")
if road_receipt.get("leaf_count") != 9:
    sys.exit(f"FAIL: Expected 9 leaves for Frontier Hardware Roadmap Merkle tree, got {road_receipt.get('leaf_count')}")
for rp in road_receipt["check_proofs"] + road_receipt["oracle_proofs"]:
    if not verify_inclusion_proof(rp["leaf_hash"], rp["proof_path"], road_root):
        sys.exit(f"FAIL: Frontier Hardware Roadmap Merkle proof failed for {rp}")

envelope = json.loads(envelope_path.read_text(encoding="utf-8"))
if envelope.get("schema") != "northstar_campus_envelope.v13" or envelope.get("suite_version") != "13.0.0":
    sys.exit(f"FAIL: Unexpected stress envelope schema/version: {envelope.get('schema')} / {envelope.get('suite_version')}")
if not envelope.get("envelope_passed") or envelope.get("overall_status") != "PASS" or envelope.get("checks_passed") != 6 or envelope.get("checks_total") != 6:
    sys.exit(f"FAIL: Extreme Stress & Reliability Envelope did not pass all 6 pillars ({envelope.get('checks_passed')}/{envelope.get('checks_total')})")
if not envelope.get("measured_on_silicon") or envelope.get("gpu_measured"):
    sys.exit("FAIL: Extreme Stress & Reliability Envelope hardware truth flags violated")
env_receipt = envelope["merkle_receipt"]
env_root = envelope["envelope_merkle_root_sha256"]
if env_root != env_receipt["merkle_root"] or not re.fullmatch(r"[0-9a-f]{64}", env_root):
    sys.exit(f"FAIL: Invalid Extreme Stress & Reliability Envelope Merkle root: {env_root}")
if env_receipt.get("leaf_count") != 9:
    sys.exit(f"FAIL: Expected 9 leaves for Stress Envelope Merkle tree, got {env_receipt.get('leaf_count')}")
for ep in env_receipt["check_proofs"] + env_receipt["oracle_proofs"]:
    if not verify_inclusion_proof(ep["leaf_hash"], ep["proof_path"], env_root):
        sys.exit(f"FAIL: Extreme Stress & Reliability Envelope Merkle proof failed for {ep}")

bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
required_top = [
    "schema", "suite_version", "overall_status", "hardware", "summary",
    "merkle", "cross_domain_runtime", "campus_codesign", "campus_pareto",
    "campus_autotune", "campus_resilience", "campus_twin", "campus_certificate",
    "campus_roadmap", "campus_envelope", "repositories", "oracle_registry",
]
for k in required_top:
    if k not in bundle:
        sys.exit(f"FAIL: Missing top-level key '{k}' in proof bundle")

if bundle["schema"] != "northstar_master_proof_bundle.v13":
    sys.exit(f"FAIL: Unexpected bundle schema: {bundle['schema']}")
if bundle["suite_version"] != "13.0.0":
    sys.exit(f"FAIL: Expected suite_version 13.0.0, got {bundle['suite_version']}")
if bundle["overall_status"] != "PASS":
    sys.exit(f"FAIL: Proof bundle overall_status is {bundle['overall_status']}")
if (
    not isinstance(bundle["cross_domain_runtime"], dict)
    or not isinstance(bundle["campus_codesign"], dict)
    or not isinstance(bundle["campus_pareto"], dict)
    or not isinstance(bundle["campus_autotune"], dict)
    or not isinstance(bundle["campus_resilience"], dict)
    or not isinstance(bundle["campus_twin"], dict)
    or not isinstance(bundle["campus_certificate"], dict)
    or not isinstance(bundle["campus_roadmap"], dict)
    or not isinstance(bundle["campus_envelope"], dict)
):
    sys.exit("FAIL: One or more live telemetry receipts missing from master proof bundle")

s = bundle["summary"]
if s["total_repos"] != 8 or s["repos_failed"] != 0 or s["repos_passed"] != 8:
    sys.exit(f"FAIL: Expected 8/8 repos PASS with 0 failed, got {s['repos_passed']}/{s['total_repos']} (failed={s['repos_failed']})")
if s["oracles_failed"] != 0 or s["oracles_passed"] != 58 or s["total_frozen_oracles"] != 58:
    sys.exit(f"FAIL: Expected 58/58 oracles PASS, got {s['oracles_passed']}/{s['total_frozen_oracles']} (failed={s['oracles_failed']})")
if (
    s["live_cabi_status"] != "PASS"
    or s["campus_codesign_status"] != "PASS"
    or s["campus_pareto_status"] != "PASS"
    or s["campus_autotune_status"] != "PASS"
    or s["campus_resilience_status"] != "PASS"
    or s["campus_twin_status"] != "PASS"
    or s["campus_certificate_status"] != "PASS"
    or s["campus_roadmap_status"] != "PASS"
    or s["campus_envelope_status"] != "PASS"
):
    sys.exit(
        f"FAIL: Live C ABI, Co-Design, Pareto, Auto-Tuner, Resilience, Digital-Twin, Certificate, Roadmap, or Envelope status not PASS "
        f"({s['live_cabi_status']}, {s['campus_codesign_status']}, {s['campus_pareto_status']}, "
        f"{s['campus_autotune_status']}, {s['campus_resilience_status']}, {s['campus_twin_status']}, "
        f"{s['campus_certificate_status']}, {s['campus_roadmap_status']}, {s['campus_envelope_status']})"
    )
if not re.fullmatch(r"[0-9a-f]{64}", s["merkle_root"]):
    sys.exit(f"FAIL: Invalid Merkle root: {s['merkle_root']}")

# Verify every single audited oracle has a valid O(log N) Merkle inclusion proof
leaf_hashes = [lf["leaf_hash"] for lf in bundle["merkle"]["leaves"]]
for o in bundle["oracle_registry"]:
    lidx = o.get("leaf_index")
    if not isinstance(lidx, int):
        sys.exit(f"FAIL: Oracle {o['repo']}/{o['oracle_file']} missing leaf_index")
    proof = generate_inclusion_proof_from_hashes(leaf_hashes, lidx)
    if not verify_inclusion_proof(proof["leaf_hash"], proof["proof_path"], s["merkle_root"]):
        sys.exit(f"FAIL: Merkle inclusion proof failed for {o['repo']}/{o['oracle_file']}")

html_text = html_path.read_text(encoding="utf-8")
cdn_hits = re.findall(r"https?://[^\s\"'<>]+", html_text, flags=re.IGNORECASE)
if cdn_hits:
    sys.exit(f"FAIL: Zero-CDN violation! Found external URLs in site/index.html: {cdn_hits[:5]}")

for marker in (
    s["merkle_root"],
    cd_root,
    par_root,
    at_root,
    rs_root,
    tw_root,
    cert_root,
    road_root,
    env_root,
    "NorthStar-Suite v13.0.0",
    "NorthStar-EDA",
    "NorthStar-OR",
    "100 MW AI Campus End-to-End Co-Design Pipeline",
    "Multi-Scenario Pareto Frontier",
    "pareto-frontier-svg",
    "Closed-Loop SLA Auto-Tuner",
    "autotune-run-btn",
    "Campus Resilience &amp; 6-Shock Failure-Mode Stress Matrix",
    "resilience-run-btn",
    "24-Hour Digital-Twin Telemetry &amp; Drift-Monitor Engine",
    "twin-timeline-svg",
    "twin-run-btn",
    "Auditable Engineering Compliance Certificate (v11.0.0)",
    "cert-run-btn",
    "Next-Gen AI + Solid-State + Quantum Hardware Roadmap (v12.0.0)",
    "roadmap-run-btn",
    "Extreme Stress &amp; Reliability Envelope (v13.0.0)",
    "envelope-run-btn",
    "Live C-ABI Co-Design",
    "Live C-ABI Engine Latency Breakdown",
    "NorthStar-Quantum",
    "Merkle Inclusion Verifier",
    "docs/sota_deep_dives/README.md",
    "all_suite_keynotes_interactive_hub.html",
    "domain8_verifiable_ai_swarms_deck.html",
):
    if marker not in html_text:
        sys.exit(f"FAIL: Required marker '{marker}' missing from site/index.html")

win = autotune.get("winning_config") or {}
tsum = twin.get("summary") or {}
print(
    f"PASS: Proof bundle v{bundle['suite_version']} valid "
    f"({s['repos_passed']}/{s['total_repos']} repos PASS [{s['repos_pending']} pending], "
    f"{s['oracles_passed']}/{s['total_frozen_oracles']} oracles PASS + O(log N) Merkle-proven, "
    f"{s['live_cabi_engines_passed']}/{s['live_cabi_engines_loaded']} live C-ABI engines PASS, "
    f"{s['campus_codesign_stages_passed']}/{s['campus_codesign_stages_total']} Co-Design stages PASS, "
    f"{s['campus_pareto_frontier_count']}/{s['campus_pareto_points_total']} Pareto-optimal PASS, "
    f"Auto-Tuner winner={win.get('config_id')} @ ${win.get('daily_cost_usd', 0.0):,.2f}/d, "
    f"Resilience {s['campus_resilience_shocks_passed']}/{s['campus_resilience_shocks_total']} shocks PASS, "
    f"Digital-Twin {tsum.get('drift_hours', 0)}/24 drift / TE {tsum.get('total_te_recovered_kwh', 0.0):,.1f} kWh, "
    f"Compliance Cert {s['campus_certificate_checks_passed']}/{s['campus_certificate_checks_total']} PASS, "
    f"Frontier Roadmap {s['campus_roadmap_checks_passed']}/{s['campus_roadmap_checks_total']} PASS, "
    f"Stress Envelope {s['campus_envelope_checks_passed']}/{s['campus_envelope_checks_total']} PASS, "
    f"{s['total_verified_checks']} checks)"
)
print(f"PASS: Zero-CDN verified on site/index.html (0 external URLs, {len(html_text):,} bytes)")
print(f"PASS: Master Merkle Root       ({s['merkle_algorithm']}) = {s['merkle_root']}")
print(f"PASS: Co-Design Merkle Root    ({cd_receipt['algorithm']}) = {cd_root}")
print(f"PASS: Pareto Merkle Root       ({par_receipt['algorithm']}) = {par_root}")
print(f"PASS: Auto-Tuner Merkle Root   ({at_receipt['algorithm']}) = {at_root}")
print(f"PASS: Resilience Merkle Root   ({rs_receipt['algorithm']}) = {rs_root}")
print(f"PASS: Digital-Twin Merkle Root ({tw_receipt['algorithm']}) = {tw_root}")
print(f"PASS: Certificate Merkle Root  ({cert_receipt['algorithm']}) = {cert_root}")
print(f"PASS: Roadmap Merkle Root      ({road_receipt['algorithm']}) = {road_root}")
print(f"PASS: Envelope Merkle Root     ({env_receipt['algorithm']}) = {env_root}")
EOF

echo "========================================================================"
echo " ALL NORTHSTAR-SUITE v13.0.0 VERIFICATION GATES PASSED (EXIT 0)"
echo "========================================================================"
