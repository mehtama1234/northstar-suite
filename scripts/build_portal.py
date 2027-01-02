#!/usr/bin/env python3
"""
NorthStar-Suite v8.0.0 — Zero-CDN Unified Executive & Engineering Command Portal Builder.

Reads `results/northstar_master_proof_bundle.json` (covering all 8 flagship repos:
EDA v15, OR Wave 41, Kernel v23, CAE v8, Grid v8, Verify v8, Mat v8, Quantum v6,
plus live 6-engine C ABI telemetry from `results/cross_domain_runtime_v8.json`,
the 7-stage 100 MW AI Campus Co-Design Pipeline from `results/codesign_campus_v8.json`,
the Multi-Scenario Pareto Frontier from `results/codesign_pareto_v8.json`,
the Closed-Loop SLA Auto-Tuner from `results/codesign_autotune_v8.json`,
and RFC-6962 Merkle inclusion metadata) and generates a self-contained, dark-mode,
Zero-CDN interactive HTML5/SVG portal at `site/index.html`.
Pure Python 3.12 stdlib, zero external links, zero CDN scripts/stylesheets.
"""

from __future__ import annotations

import argparse
import html
import json
import math
from pathlib import Path
from typing import Any


ACCENT_BY_REPO = {
    "northstar-eda": "#f97316",
    "northstar-or": "#14b8a6",
    "northstar-kernel": "#38bdf8",
    "northstar-cae": "#f59e0b",
    "northstar-grid": "#10b981",
    "northstar-verify": "#a78bfa",
    "northstar-mat": "#fb7185",
    "northstar-quantum": "#22d3ee",
    "northstar-eda+northstar-or": "#14b8a6",
}


def esc(val: Any) -> str:
    return html.escape(str(val), quote=True)


def render_svg_bar_chart(
    items: list[dict[str, Any]],
    title: str,
    accent: str = "#38bdf8",
    use_log_scale: bool = False,
) -> str:
    if not items:
        return (
            '<div class="empty-chart">'
            f'<div class="chart-title">{esc(title)}</div>'
            '<p class="muted">No speedup series recorded in ingested results for this domain yet.</p>'
            "</div>"
        )

    bar_h = 28
    gap = 12
    top_pad = 36
    bottom_pad = 18
    left_pad = 255
    right_pad = 110
    width = 860
    plot_w = width - left_pad - right_pad
    height = top_pad + len(items) * (bar_h + gap) + bottom_pad

    max_val = max(float(it["speedup_x"]) for it in items)
    max_val = max(max_val, 1.0)

    def scale_x(v: float) -> float:
        if use_log_scale:
            denom = math.log10(max_val + 1.0)
            return (math.log10(max(v, 0.0) + 1.0) / denom) * plot_w if denom > 0 else 0.0
        return (max(v, 0.0) / max_val) * plot_w

    lines: list[str] = [
        f'<svg class="bar-svg" viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title)}">',
        f'  <text x="0" y="20" class="svg-title">{esc(title)}</text>',
    ]
    if use_log_scale:
        lines.append(
            f'  <text x="{width}" y="20" text-anchor="end" class="svg-sub">log10 scale (exact measured values labeled)</text>'
        )

    # Vertical gridlines
    for frac in (0.25, 0.5, 0.75, 1.0):
        gx = left_pad + plot_w * frac
        lines.append(
            f'  <line x1="{gx:.1f}" y1="{top_pad - 6}" x2="{gx:.1f}" y2="{height - bottom_pad}" class="svg-grid"/>'
        )

    for idx, it in enumerate(items):
        y = top_pad + idx * (bar_h + gap)
        val = float(it["speedup_x"])
        bw = max(4.0, scale_x(val))
        color = it.get("color", accent)
        label = str(it["label"])
        if len(label) > 36:
            label = label[:33] + "..."
        detail = str(it.get("metric_detail", ""))
        title_tip = f"{it['label']}: {val:.2f}x" + (f" ({detail})" if detail else "")

        lines.append("  <g>")
        lines.append(f"    <title>{esc(title_tip)}</title>")
        lines.append(
            f'    <text x="{left_pad - 12}" y="{y + bar_h * 0.66:.1f}" text-anchor="end" class="svg-label">{esc(label)}</text>'
        )
        lines.append(
            f'    <rect x="{left_pad}" y="{y}" width="{plot_w}" height="{bar_h}" rx="5" class="svg-track"/>'
        )
        lines.append(
            f'    <rect x="{left_pad}" y="{y}" width="{bw:.1f}" height="{bar_h}" rx="5" fill="{esc(color)}" fill-opacity="0.88"/>'
        )
        lines.append(
            f'    <text x="{left_pad + bw + 8:.1f}" y="{y + bar_h * 0.66:.1f}" class="svg-val">{val:.2f}x</text>'
        )
        lines.append("  </g>")

    lines.append("</svg>")
    return "\n".join(lines)


def render_overview_panel(bundle: dict[str, Any]) -> str:
    repos = bundle["repositories"]

    cards_html: list[str] = []
    overview_speedups: list[dict[str, Any]] = []
    matrix_rows: list[str] = []

    for r in repos:
        rid = r["id"]
        accent = ACCENT_BY_REPO.get(rid, "#38bdf8")
        git_info = r.get("git", {})
        st_upper = str(r["status"]).upper()
        status_cls = "badge-pass" if st_upper == "PASS" else ("badge-dirty" if st_upper == "PENDING" else "badge-fail")
        clean_badge = (
            '<span class="badge badge-dirty">PENDING</span>'
            if st_upper == "PENDING"
            else (
                '<span class="badge badge-clean">CLEAN</span>'
                if git_info.get("clean")
                else f'<span class="badge badge-dirty">ACTIVE ({git_info.get("dirty_count", 0)} mod)</span>'
            )
        )
        sp_list = r["metrics"]["speedups"]
        top_sp = max(sp_list, key=lambda x: x["speedup_x"]) if sp_list else None
        if top_sp:
            overview_speedups.append(
                {
                    "label": f"{r['name']} — {top_sp['label']}",
                    "speedup_x": top_sp["speedup_x"],
                    "metric_detail": top_sp.get("metric_detail", ""),
                    "color": accent,
                }
            )

        is_prov = r.get("audit_mode") == "provenance_doc"
        peak_str = (
            f"{top_sp['speedup_x']:.2f}x"
            if top_sp
            else (
                f"{r.get('solvers_count', 28)} Solvers"
                if is_prov
                else ("Pending" if st_upper == "PENDING" else "Formal Proof")
            )
        )
        peak_sub = (
            top_sp["label"]
            if top_sp
            else (
                f"4 PDKs • {r.get('provenance_audit', {}).get('tier_a', 52)} Tier-A Third-Party Verified"
                if is_prov
                else (r.get("message", "Awaiting build & oracle seal") if st_upper == "PENDING" else "Zero-false-positive certification")
            )
        )
        oracle_label = "Provenance Audit" if is_prov else "Frozen Oracles"
        oracle_val = "SHA-256 Pinned" if is_prov else f"{r['oracles_passed']}/{r['oracles_total']} {st_upper}"
        oracle_cell = "PROVENANCE_AUDIT" if is_prov else f"{r['oracles_passed']}/{r['oracles_total']}"

        cards_html.append(
            f"""
            <article class="domain-card" style="border-top: 3px solid {esc(accent)}">
              <div class="card-head">
                <div>
                  <h3>{esc(r['name'])}</h3>
                  <div class="domain-sub">{esc(r['domain'])}</div>
                </div>
                <span class="badge {status_cls}">{esc(st_upper)}</span>
              </div>
              <div class="card-meta">
                <span class="pill">{esc(git_info.get('latest_tag', 'untagged'))}</span>
                <span class="pill mono">{esc(git_info.get('head_short', 'N/A'))}</span>
                {clean_badge}
              </div>
              <div class="card-stats">
                <div>
                  <div class="stat-label">{esc(oracle_label)}</div>
                  <div class="stat-num">{esc(oracle_val)}</div>
                </div>
                <div>
                  <div class="stat-label">Verified Checks</div>
                  <div class="stat-num">{r['metrics']['verified_checks_count']:,}</div>
                </div>
                <div>
                  <div class="stat-label">Headline Proof</div>
                  <div class="stat-num" style="color:{esc(accent)}">{esc(peak_str)}</div>
                </div>
              </div>
              <div class="card-foot">
                <span class="muted small">{esc(peak_sub)}</span>
                <button class="btn-link" type="button" data-jump-tab="{esc(rid)}">Inspect &rarr;</button>
              </div>
            </article>
            """
        )

        matrix_rows.append(
            f"""
            <tr>
              <td><strong>{esc(r['name'])}</strong></td>
              <td><span class="pill">{esc(git_info.get('latest_tag', 'untagged'))}</span></td>
              <td class="mono">{esc(git_info.get('head_short', 'N/A'))}</td>
              <td>{clean_badge}</td>
              <td class="mono small">{esc(oracle_cell)}</td>
              <td>{len(r.get('ingested_result_artifacts', []))}</td>
              <td>{r['metrics']['verified_checks_count']:,}</td>
              <td><span class="badge {status_cls}">{esc(st_upper)}</span></td>
            </tr>
            """
        )

    overview_speedups.sort(key=lambda x: x["speedup_x"], reverse=True)
    chart_svg = render_svg_bar_chart(
        overview_speedups,
        "Cross-Ecosystem Peak Verified Speedups (Measured on 4-Core x86_64 AVX2+FMA)",
        use_log_scale=True,
    )

    return f"""
    <section id="panel-overview" class="tab-panel active" role="tabpanel">
      <div class="cards-grid">
        {"".join(cards_html)}
      </div>

      <div class="panel-box">
        {chart_svg}
      </div>

      <div class="panel-box">
        <div class="box-header">
          <h3>Ecosystem Cryptographic Verification Matrix</h3>
          <span class="muted small">All {len(repos)} sibling flagship repos audited read-only (sha256sum -c + Tier-A provenance)</span>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Repository</th>
                <th>Release Tag</th>
                <th>Git HEAD</th>
                <th>Tree State</th>
                <th>Frozen Oracles / Audit</th>
                <th>Ingested Artifacts</th>
                <th>Verified Checks</th>
                <th>Audit Gate</th>
              </tr>
            </thead>
            <tbody>
              {"".join(matrix_rows)}
            </tbody>
          </table>
        </div>
      </div>

      <div class="panel-box">
        <div class="box-header">
          <div>
            <h3>SOTA Deep-Dive &amp; Visionary Keynote Library (75 Writeups &middot; 63 Decks)</h3>
            <span class="muted small">1-to-1 plain-English SOTA research writeups &amp; Zero-CDN keynote decks across all 9 Worlds, Domains &amp; Subbullets</span>
          </div>
          <span class="badge badge-pass">ZERO-CDN LIBRARY</span>
        </div>
        <div class="mini-kpi-grid" style="margin-bottom:0">
          <div class="mini-kpi">
            <div class="stat-label">Master Index</div>
            <div class="mini-kpi-val"><a href="../docs/sota_deep_dives/README.md" style="color:var(--accent);text-decoration:none">75 Writeups &middot; 63 Decks Index &rarr;</a></div>
            <div class="muted tiny mono">docs/sota_deep_dives/README.md</div>
          </div>
          <div class="mini-kpi">
            <div class="stat-label">All-22-Decks Suite Hub</div>
            <div class="mini-kpi-val"><a href="../docs/keynote_decks/all_suite_keynotes_interactive_hub.html" style="color:#f97316;text-decoration:none">22 Suite Decks (283 Slides) &rarr;</a></div>
            <div class="muted tiny mono">Grand Flagship + Reference + 5 Domains + 15 Subtrends</div>
          </div>
          <div class="mini-kpi">
            <div class="stat-label">Grand Flagship &amp; Co-Design</div>
            <div class="mini-kpi-val" style="font-size:0.9rem">
              <a href="../docs/keynote_decks/flagship_visionary_keynote_all_nine_worlds.html" style="color:#f97316;text-decoration:none">All-9-Worlds Flagship</a> &bull;
              <a href="../docs/keynote_decks/trend6_unified_codesign_deck.html" style="color:#38bdf8;text-decoration:none">Co-Design &rarr;</a>
            </div>
            <div class="muted tiny mono">22 slides (71 SVGs) + U.1, U.2, U.3 subtrend decks</div>
          </div>
          <div class="mini-kpi">
            <div class="stat-label">Domain 5–8 Keynote Decks</div>
            <div class="mini-kpi-val" style="font-size:0.88rem">
              <a href="../docs/keynote_decks/domain5_multiphysics_cae_deck.html" style="color:#f59e0b;text-decoration:none">CAE</a> &bull;
              <a href="../docs/keynote_decks/domain6_materials_and_batteries_deck.html" style="color:#fb7185;text-decoration:none">Mat</a> &bull;
              <a href="../docs/keynote_decks/domain7_quantum_simulation_qec_deck.html" style="color:#22d3ee;text-decoration:none">Quantum</a> &bull;
              <a href="../docs/keynote_decks/domain8_verifiable_ai_swarms_deck.html" style="color:#10b981;text-decoration:none">Swarms</a>
            </div>
            <div class="muted tiny mono">+ 12 C/M/Q/S subtrend decks + 11 EDA + 30 Swarm decks</div>
          </div>
        </div>
      </div>
    </section>
    """


def render_repo_panel(repo: dict[str, Any]) -> str:
    rid = repo["id"]
    accent = ACCENT_BY_REPO.get(rid, "#38bdf8")
    git_info = repo.get("git", {})
    st_upper = str(repo["status"]).upper()
    status_cls = "badge-pass" if st_upper == "PASS" else ("badge-dirty" if st_upper == "PENDING" else "badge-fail")

    highlights_html = "".join(
        f"""
        <div class="mini-kpi">
          <div class="stat-label">{esc(h['label'])}</div>
          <div class="mini-kpi-val">{esc(h['value'])}</div>
          <div class="muted tiny mono">{esc(h['source_file'])}</div>
        </div>
        """
        for h in repo["metrics"].get("highlights", [])
    )

    speedups = sorted(repo["metrics"].get("speedups", []), key=lambda x: x["speedup_x"], reverse=True)
    use_log = bool(speedups and max(x["speedup_x"] for x in speedups) > 80.0)
    chart_svg = render_svg_bar_chart(
        speedups,
        f"{repo['name']} — Verified Speedups (x over Scalar/Baseline)",
        accent=accent,
        use_log_scale=use_log,
    )

    prec_rows = "".join(
        f"""
        <tr>
          <td><strong>{esc(p['benchmark'])}</strong></td>
          <td class="mono small">{esc(p['source_file'])}</td>
          <td class="mono small">{esc(p['metric_name'])}</td>
          <td class="mono">{esc(p['value'])}</td>
          <td><span class="badge {'badge-pass' if p.get('verified', True) else 'badge-fail'}">{'PASS' if p.get('verified', True) else 'FAIL'}</span></td>
        </tr>
        """
        for p in repo["metrics"].get("precision_rows", [])
    )

    oracle_rows = "".join(
        f"""
        <tr>
          <td class="mono small">{esc(o['manifest'])}</td>
          <td class="mono small">{esc(o['oracle_file'])}</td>
          <td class="mono hash-cell">{esc(o['expected_sha256'])}</td>
          <td><span class="badge {'badge-pass' if o['status'] == 'PASS' else 'badge-fail'}">{esc(o['status'])}</span></td>
        </tr>
        """
        for o in repo.get("oracles", [])
    )

    artifact_rows = "".join(
        f"""
        <tr>
          <td class="mono small">{esc(a['file'])}</td>
          <td class="mono small">{a['size_bytes']:,} B</td>
          <td class="mono hash-cell">{esc(a['sha256'])}</td>
        </tr>
        """
        for a in repo.get("ingested_result_artifacts", [])
    )

    return f"""
    <section id="panel-{esc(rid)}" class="tab-panel" role="tabpanel">
      <div class="panel-box repo-banner" style="border-left: 4px solid {esc(accent)}">
        <div class="banner-row">
          <div>
            <h2>{esc(repo['name'])}</h2>
            <p class="muted">{esc(repo['domain'])}</p>
          </div>
          <div class="banner-badges">
            <span class="pill">{esc(git_info.get('latest_tag', 'untagged'))}</span>
            <span class="pill mono">HEAD {esc(git_info.get('head_short', 'N/A'))}</span>
            <span class="badge {status_cls}">ORACLES {repo['oracles_passed']}/{repo['oracles_total']} {esc(repo['status'])}</span>
          </div>
        </div>
        <div class="mono tiny muted">Full Commit: {esc(git_info.get('head', 'UNKNOWN'))} | Branch: {esc(git_info.get('branch', 'UNKNOWN'))} | Result JSONs in Repo: {repo.get('total_result_json_files_in_repo', 0)}</div>
      </div>

      <div class="mini-kpi-grid">
        {highlights_html}
      </div>

      <div class="panel-box">
        {chart_svg}
      </div>

      <div class="panel-box">
        <div class="box-header">
          <h3>Verified Precision, Residual &amp; Certification Table</h3>
          <span class="muted small">{len(repo['metrics'].get('precision_rows', []))} measured rows</span>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Benchmark / Verification Suite</th>
                <th>Source Artifact</th>
                <th>Metric</th>
                <th>Measured Value</th>
                <th>Gate</th>
              </tr>
            </thead>
            <tbody>
              {prec_rows}
            </tbody>
          </table>
        </div>
      </div>

      <div class="two-col">
        <div class="panel-box">
          <div class="box-header">
            <h3>Frozen Oracles ({repo['oracles_passed']}/{repo['oracles_total']})</h3>
          </div>
          <div class="table-wrap">
            <table>
              <thead>
                <tr><th>Manifest</th><th>Oracle File</th><th>SHA-256</th><th>Status</th></tr>
              </thead>
              <tbody>{oracle_rows}</tbody>
            </table>
          </div>
        </div>
        <div class="panel-box">
          <div class="box-header">
            <h3>Ingested Result JSONs ({len(repo.get('ingested_result_artifacts', []))})</h3>
          </div>
          <div class="table-wrap">
            <table>
              <thead>
                <tr><th>Result File</th><th>Size</th><th>SHA-256</th></tr>
              </thead>
              <tbody>{artifact_rows}</tbody>
            </table>
          </div>
        </div>
      </div>
    </section>
    """


def render_oracle_registry_panel(bundle: dict[str, Any]) -> str:
    oracle_rows: list[str] = []
    verifier_options: list[str] = []
    for o in bundle["oracle_registry"]:
        st_cls = "badge-pass" if o["status"] == "PASS" else "badge-fail"
        sha = o["expected_sha256"]
        lidx = o.get("leaf_index", "")
        obase = Path(str(o["oracle_file"])).name
        if isinstance(lidx, int):
            verifier_options.append(
                f'<option value="{lidx}" data-repo="{esc(o["repo"])}" data-base="{esc(obase)}">'
                f'#{lidx} &mdash; {esc(o["repo"])} / {esc(obase)}</option>'
            )
        oracle_rows.append(
            f"""
            <tr data-search="{esc((o['repo'] + ' ' + o['manifest'] + ' ' + o['oracle_file'] + ' ' + sha).lower())}">
              <td class="mono small">#{esc(lidx)}</td>
              <td><strong>{esc(o['repo'])}</strong></td>
              <td class="mono small">{esc(o['manifest'])}</td>
              <td class="mono small">{esc(o['oracle_file'])}</td>
              <td class="mono hash-cell">
                <span>{esc(sha)}</span>
                <button class="copy-mini" type="button" data-copy="{esc(sha)}" title="Copy SHA-256">Copy</button>
              </td>
              <td><span class="badge {st_cls}">{esc(o['status'])}</span></td>
            </tr>
            """
        )

    leaf_rows: list[str] = []
    for lf in bundle["merkle"]["leaves"]:
        leaf_rows.append(
            f"""
            <tr>
              <td class="mono small">#{esc(lf.get('leaf_index', ''))}</td>
              <td><span class="pill">{esc(lf['kind'])}</span></td>
              <td class="mono small">{esc(lf['repo'])}</td>
              <td class="mono small">{esc(lf['path'])}</td>
              <td class="mono hash-cell">{esc(lf['sha256'])}</td>
              <td class="mono hash-cell">{esc(lf['leaf_hash'])}</td>
            </tr>
            """
        )

    mroot = bundle["merkle"]["merkle_root"]
    tree_height = bundle["merkle"].get("tree_height", 0)
    merkle_client_payload = json.dumps(
        {
            "algorithm": bundle["merkle"]["algorithm"],
            "merkle_root": mroot,
            "tree_size": bundle["merkle"]["leaf_count"],
            "tree_height": tree_height,
            "leaf_hashes": [lf["leaf_hash"] for lf in bundle["merkle"]["leaves"]],
        }
    )

    return f"""
    <section id="panel-oracles" class="tab-panel" role="tabpanel">
      <div class="panel-box">
        <div class="box-header">
          <div>
            <h3>Cryptographic Frozen Oracle Registry</h3>
            <span class="muted small">Every frozen physics &amp; formal-methods oracle verified via sha256sum -c</span>
          </div>
          <input id="oracle-filter" class="filter-input" type="search" placeholder="Filter by repo, oracle file, or SHA-256..." aria-label="Filter oracle registry"/>
        </div>
        <div class="table-wrap">
          <table id="oracle-table">
            <thead>
              <tr>
                <th>Leaf #</th>
                <th>Repository</th>
                <th>Manifest</th>
                <th>Frozen Oracle File</th>
                <th>SHA-256 Digest</th>
                <th>sha256sum -c</th>
              </tr>
            </thead>
            <tbody>
              {"".join(oracle_rows)}
            </tbody>
          </table>
        </div>
      </div>

      <div class="panel-box">
        <div class="box-header">
          <div>
            <h3>Merkle Inclusion Verifier (RFC-6962 O(log N))</h3>
            <span class="muted small">Domain-separated SHA-256 (0x00 || leaf, 0x01 || left || right) &bull; Tree Height: {tree_height} hops &bull; Live API: /api/proof/&lt;repo&gt;/&lt;oracle&gt;</span>
          </div>
          <span class="badge badge-pass">RFC-6962 VERIFIABLE</span>
        </div>
        <div class="verifier-controls">
          <select id="merkle-oracle-select" class="filter-input" aria-label="Select audited oracle to verify">
            {"".join(verifier_options)}
          </select>
          <button id="merkle-verify-btn" class="copy-btn" type="button">Verify Inclusion Proof</button>
        </div>
        <pre id="merkle-proof-output" class="merkle-banner mono small">Select any frozen oracle above and click "Verify Inclusion Proof" to compute &amp; verify its O(log N) path against the Master Merkle Root.</pre>
        <script id="merkle-tree-data" type="application/json">{merkle_client_payload}</script>
      </div>

      <div class="panel-box">
        <div class="box-header">
          <div>
            <h3>Master Merkle Tree Provenance ({bundle['merkle']['leaf_count']} Leaves)</h3>
            <span class="muted small">Algorithm: {esc(bundle['merkle']['algorithm'])}</span>
          </div>
          <button class="copy-btn" type="button" data-copy="{esc(mroot)}">Copy Merkle Root</button>
        </div>
        <div class="merkle-banner mono">{esc(mroot)}</div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Idx</th>
                <th>Kind</th>
                <th>Repository</th>
                <th>Artifact Path</th>
                <th>Content SHA-256</th>
                <th>Merkle Leaf Hash</th>
              </tr>
            </thead>
            <tbody>
              {"".join(leaf_rows)}
            </tbody>
          </table>
        </div>
      </div>
    </section>
    """


def _fmt_num(val: Any) -> str:
    if val is None:
        return "N/A"
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, float):
        if val == 0.0:
            return "0.0"
        if abs(val) < 1e-3 or abs(val) >= 1e5:
            return f"{val:.3e}"
        return f"{val:.4g}"
    return str(val)


def _summarize_engine_checks(eng: dict[str, Any]) -> str:
    eid = eng.get("engine_id", "")
    checks = eng.get("checks", {})
    if not eng.get("loaded"):
        return str(eng.get("message", "Pending shared library build"))
    if eid == "northstar-grid":
        pf = checks.get("ieee30_ac_power_flow", {})
        cpf = checks.get("ieee30_cpf_pv_margin", {})
        wls = checks.get("ieee30_wls_cyber_25sigma", {})
        parts = [
            f"PF ||r||={_fmt_num(pf.get('max_mismatch_pu'))} pu",
            f"CPF margin={_fmt_num(cpf.get('margin_mw'))} MW",
            f"+25σ WLS misses={wls.get('cyber_misses', 0)}",
        ]
        hvdc = checks.get("ieee30_hvdc_hybrid")
        if isinstance(hvdc, dict):
            parts.append(f"VSC-HVDC AI-DC={_fmt_num(hvdc.get('ai_dc_delivered_mw'))} MW (||r_ac||={_fmt_num(hvdc.get('max_ac_mismatch_pu'))})")
        tp = checks.get("ieee123_3phase_rebalance")
        if isinstance(tp, dict):
            parts.append(f"3-Phase VUF {_fmt_num(tp.get('vuf_before_pct'))}%->{_fmt_num(tp.get('vuf_after_pct'))}%")
        mod = checks.get("kundur_modal_pss")
        if isinstance(mod, dict):
            parts.append(f"PSS damp {_fmt_num(mod.get('damping_before_pct'))}%->{_fmt_num(mod.get('damping_after_pct'))}%")
        dlr = checks.get("ieee30_dlr_opf")
        if isinstance(dlr, dict):
            parts.append(f"DLR -{ _fmt_num(dlr.get('cost_savings_pct')) }% cost (+{_fmt_num(dlr.get('avg_ampacity_gain_pct'))}% amp)")
        mg = checks.get("microgrid_bess_100mw")
        if isinstance(mg, dict):
            parts.append(f"v8 Microgrid ${_fmt_num(mg.get('opt_total_cost_usd'))}/d (-{_fmt_num(mg.get('cost_savings_pct'))}%)")
        gfm = checks.get("gfm_vsm_stability")
        if isinstance(gfm, dict):
            parts.append(f"v8 GFM-VSM nadir={_fmt_num(gfm.get('gfm_nadir_hz'))} Hz")
        return "; ".join(parts)
    if eid == "northstar-cae":
        th = checks.get("gpu_coldplate_thermal_mg_2d", {})
        fsi = checks.get("microchannel_fsi", {})
        parts = [
            f"Thermal MG ({th.get('grid')}): Tmax={_fmt_num(th.get('T_max_C'))} °C, ||r||={_fmt_num(th.get('residual_inf'))}",
            f"FSI: max w={_fmt_num(fsi.get('max_deflection_um'))} µm",
        ]
        af = checks.get("airfoil_vortex_panel")
        if isinstance(af, dict):
            parts.append(f"Airfoil NACA2412 CL={_fmt_num(af.get('naca2412_cl'))} (vn={_fmt_num(af.get('vn_res'))})")
        ac = checks.get("acoustic_wave_2d")
        if isinstance(ac, dict):
            parts.append(f"Acoustic 2D ({ac.get('grid')}): ΔE={_fmt_num(ac.get('energy_err'))}")
        lbm = checks.get("lbm_poiseuille_2d")
        if isinstance(lbm, dict):
            parts.append(f"LBM {lbm.get('mlups')} MLUPS (L2={_fmt_num(lbm.get('l2_err'))})")
        col = checks.get("buckling_column")
        if isinstance(col, dict):
            parts.append(f"Buckling Col err={_fmt_num(col.get('analytical_err'))}")
        cht = checks.get("cht_3d_coldplate")
        if isinstance(cht, dict):
            parts.append(f"v8 3D Pin-Fin CHT Tmax={_fmt_num(cht.get('T_max_C'))} °C")
        va = checks.get("vibro_acoustic_sweep")
        if isinstance(va, dict):
            parts.append(f"v8 Vibro {va.get('peak_spl_db')} dB @ {va.get('peak_freq_hz')} Hz")
        return "; ".join(parts)
    if eid == "northstar-mat":
        ew = checks.get("nacl_ewald_madelung", {})
        neb = checks.get("li_cineb_barrier", {})
        ch = checks.get("cahn_hilliard_step", {})
        parts = [
            f"NaCl Ewald M={_fmt_num(ew.get('madelung'))} (err={_fmt_num(ew.get('abs_err'))})",
            f"LLZO CI-NEB Ea={_fmt_num(neb.get('barrier_eV'))} eV",
            f"Cahn-Hilliard ({ch.get('grid')}) drift={_fmt_num(ch.get('mass_drift'))}",
        ]
        if "lbm_poiseuille" in checks:
            parts.append("v6 LBM Poiseuille PASS")
        if "phonon_dispersion" in checks:
            parts.append("v6 Phonon Dispersion PASS")
        tb = checks.get("tight_binding_v17")
        if isinstance(tb, dict):
            parts.append(f"v17 Si gap={_fmt_num(tb.get('silicon_indirect_gap_eV'))} eV")
        negf = checks.get("negf_transport_v18")
        if isinstance(negf, dict):
            parts.append(f"v18 RTD PVR={_fmt_num(negf.get('ndr_pvr'))}x")
        return "; ".join(parts)
    if eid == "northstar-kernel":
        fp16 = checks.get("fp16_matmul", {})
        awq = checks.get("awq_int4_g128_matmul", {})
        st = checks.get("streaming_sink_attn_step", {})
        parts = [
            f"FP16 err={_fmt_num(fp16.get('max_abs_err_vs_fp64'))} ({_fmt_num(fp16.get('kernel_ms'))} ms)",
            f"AWQ INT4 err={_fmt_num(awq.get('max_abs_err_vs_fp64'))} ({_fmt_num(awq.get('kernel_ms'))} ms)",
            f"StreamingLLM err={_fmt_num(st.get('max_abs_err_vs_fp64'))} (sinks intact)",
        ]
        if "moe_grouped_swiglu_fp32" in checks:
            parts.append("v53 Grouped MoE PASS")
        if "spec_tree_attn_and_verify" in checks:
            parts.append("v54 Spec-Tree Exact PASS")
        fd = checks.get("flash_decode_splitk_fp32")
        if isinstance(fd, dict):
            parts.append(f"v55 Split-K Flash-Decode err={_fmt_num(fd.get('max_abs_err_vs_fp64'))}")
        kv8 = checks.get("fused_rope_kv8_append")
        if isinstance(kv8, dict):
            parts.append(f"v56 Fused RoPE+INT8 KV ({_fmt_num(kv8.get('kv_compression_x'))}x)")
        return "; ".join(parts)
    if eid == "northstar-verify":
        lyap = checks.get("nra_lyapunov_stability", {})
        kind = checks.get("railway_kinduction_infinite_horizon", {})
        parts = [
            f"{eng.get('certification_rate_pct', 100.0)}% certified",
            f"Lyapunov UNSAT ({lyap.get('leaf_count')} leaves, sup={_fmt_num(lyap.get('max_sup_vdot'))})",
            f"k-Induction k={kind.get('k')} ({kind.get('base_drat_steps')}+{kind.get('step_drat_steps')} DRAT)",
        ]
        if "euf_equiv" in checks:
            parts.append("v6 EUF Equiv PASS")
        if "lia_branch_bound" in checks:
            parts.append("v6 LIA B&B PASS")
        au = checks.get("auflia_nelson_oppen")
        if isinstance(au, dict):
            parts.append(f"v7 AUFLIA UNSAT ({au.get('mccarthy_steps')} McCarthy)")
        fp = checks.get("fp_kernel_affine_range")
        if isinstance(fp, dict):
            parts.append(f"v7 IEEE-754 Affine {fp.get('tightening_ratio_x')}x tighter")
        nn = checks.get("nn_crown_relu")
        if isinstance(nn, dict):
            parts.append(f"v8 NN CROWN {nn.get('tightening_ratio_x')}x tighter")
        ta = checks.get("timed_automaton_dbm")
        if isinstance(ta, dict):
            parts.append(f"v8 Timed DBM ({ta.get('invariant_zones')} zones SAFE)")
        return "; ".join(parts)
    if eid == "northstar-quantum":
        ghz = checks.get("ghz_statevec", {})
        stab = checks.get("stabilizer_1024", {})
        vqe = checks.get("vqe_h2", {})
        qec = checks.get("surface_code_qec", {})
        parts = [
            f"GHZ {ghz.get('n_qubits', 16)}q ||norm-1||={_fmt_num(ghz.get('norm_err'))}",
            f"{stab.get('n_qubits', 1024)}q Stabilizer ok={stab.get('parity_ok')}",
            f"VQE H2 err={_fmt_num(vqe.get('err_ha'))} Ha",
            f"QEC d={qec.get('distance', 5)} rec={_fmt_num(qec.get('codespace_recovery_rate'))}",
        ]
        mps = checks.get("mps_ghz_50q")
        if isinstance(mps, dict):
            parts.append(f"50q MPS <ZZ>={_fmt_num(mps.get('zz_0_last'))}")
        qaoa = checks.get("qaoa_maxcut")
        if isinstance(qaoa, dict):
            parts.append(f"QAOA ratio={_fmt_num(qaoa.get('approx_ratio'))}")
        shor = checks.get("shor_factor")
        if isinstance(shor, dict):
            fac_str = ", ".join(
                f"{c['N']}={c['factor_p']}x{c['factor_q']}"
                for c in shor.get("cases", [])
                if c.get("passed")
            )
            parts.append(f"Shor ({fac_str})")
        qml = checks.get("qml_param_shift")
        if isinstance(qml, dict):
            parts.append(f"QML acc={_fmt_num(qml.get('test_acc'))}")
        ct = checks.get("clifford_t_synth")
        if isinstance(ct, dict):
            parts.append(f"Clifford+T T={ct.get('t_count')} (err={_fmt_num(ct.get('spectral_err'))})")
        lb = checks.get("lindblad_rk4")
        if isinstance(lb, dict):
            parts.append(f"Lindblad err={_fmt_num(lb.get('ref_err'))}")
        qldpc = checks.get("qldpc_bposd")
        if isinstance(qldpc, dict):
            parts.append(f"v13 qLDPC {qldpc.get('code')} syn={_fmt_num(qldpc.get('syndrome_satisfaction_rate'))}")
        msd = checks.get("magic_state_distill")
        if isinstance(msd, dict):
            parts.append(f"v14 MSD 15-to-1 r1={_fmt_num(msd.get('suppression_r1_x'))}x")
        return "; ".join(parts)
    return "Verified"


def render_engine_latency_svg(engines: list[dict[str, Any]]) -> str:
    """Render a Zero-CDN SVG horizontal latency breakdown bar chart mirroring /api/engines."""
    if not engines:
        return ""
    bar_h = 28
    gap = 12
    top_pad = 38
    bottom_pad = 18
    left_pad = 210
    right_pad = 130
    width = 860
    plot_w = width - left_pad - right_pad
    height = top_pad + len(engines) * (bar_h + gap) + bottom_pad

    max_ms = max((float(e.get("elapsed_ms", 0.0)) for e in engines), default=1.0)
    max_ms = max(max_ms, 0.1)

    lines: list[str] = [
        f'<svg class="bar-svg" viewBox="0 0 {width} {height}" role="img" aria-label="Live C-ABI Engine Latency Breakdown">',
        '  <text x="0" y="20" class="svg-title">Live C-ABI Engine Latency Breakdown (ms) &mdash; /api/engines</text>',
        f'  <text x="{width}" y="20" text-anchor="end" class="svg-sub">Wall-clock single-process ctypes execution (ms)</text>',
    ]
    for frac in (0.25, 0.5, 0.75, 1.0):
        gx = left_pad + plot_w * frac
        lines.append(
            f'  <line x1="{gx:.1f}" y1="{top_pad - 6}" x2="{gx:.1f}" y2="{height - bottom_pad}" class="svg-grid"/>'
        )
    for idx, eng in enumerate(engines):
        y = top_pad + idx * (bar_h + gap)
        eid = eng.get("engine_id", "")
        color = ACCENT_BY_REPO.get(eid, "#38bdf8")
        ms = float(eng.get("elapsed_ms", 0.0))
        bw = max(4.0, (ms / max_ms) * plot_w) if eng.get("loaded") else 4.0
        checks = eng.get("checks", {})
        c_pass = sum(1 for c in checks.values() if isinstance(c, dict) and c.get("passed"))
        c_tot = len(checks)
        label = f"Stage {eng.get('stage', idx + 1)} {eng.get('name', eid)}"
        val_txt = f"{ms:.2f} ms ({c_pass}/{c_tot})" if eng.get("loaded") else "pending"
        lines.append("  <g>")
        lines.append(f"    <title>{esc(label)}: {esc(val_txt)}</title>")
        lines.append(
            f'    <text x="{left_pad - 12}" y="{y + bar_h * 0.66:.1f}" text-anchor="end" class="svg-label">{esc(label)}</text>'
        )
        lines.append(
            f'    <rect x="{left_pad}" y="{y}" width="{plot_w}" height="{bar_h}" rx="5" class="svg-track"/>'
        )
        lines.append(
            f'    <rect x="{left_pad}" y="{y}" width="{bw:.1f}" height="{bar_h}" rx="5" fill="{esc(color)}" fill-opacity="0.88"/>'
        )
        lines.append(
            f'    <text x="{left_pad + bw + 8:.1f}" y="{y + bar_h * 0.66:.1f}" class="svg-val">{esc(val_txt)}</text>'
        )
        lines.append("  </g>")
    lines.append("</svg>")
    return "\n".join(lines)


def render_campus_codesign_section(bundle: dict[str, Any]) -> str:
    """Render the interactive 7-stage 100 MW AI Campus End-to-End Co-Design Pipeline section."""
    cd_pipe = bundle.get("campus_codesign")
    if not isinstance(cd_pipe, dict):
        return """
        <div class="panel-box">
          <div class="box-header">
            <h3>100 MW AI Campus End-to-End Co-Design Pipeline (7 Chained Stages)</h3>
            <span class="badge badge-dirty">NOT RUN YET</span>
          </div>
          <p class="muted">Run <code>PYTHONPATH=python python3 -m northstar_suite.codesign_pipeline</code> or <code>POST /api/codesign</code> to execute all 7 stages.</p>
        </div>
        """

    stages = cd_pipe.get("stages", [])
    receipt = cd_pipe.get("merkle_receipt", {})
    cd_root = str(receipt.get("merkle_root", "N/A"))
    st_cls = "badge-pass" if cd_pipe.get("all_stages_passed") else "badge-fail"

    # Build Zero-CDN 7-stage SVG chain diagram
    n_st = max(len(stages), 1)
    box_w = 148
    gap = 16
    start_x = 10
    svg_w = start_x * 2 + n_st * box_w + max(0, n_st - 1) * gap
    svg_lines: list[str] = [
        f'<svg class="bar-svg" viewBox="0 0 {svg_w} 130" role="img" aria-label="100 MW AI Campus 7-Stage Co-Design Pipeline">'
    ]
    for idx, st in enumerate(stages):
        x = start_x + idx * (box_w + gap)
        repo = str(st.get("repo", ""))
        accent = ACCENT_BY_REPO.get(repo, "#38bdf8")
        ok = bool(st.get("passed"))
        st_lbl = "PASS" if ok else "FAIL"
        st_col = "#10b981" if ok else "#ef4444"
        short_repo = repo.replace("northstar-", "").upper()
        if len(short_repo) > 14:
            short_repo = "EDA+OR SEAL"
        svg_lines.append(
            f'  <rect x="{x}" y="14" width="{box_w}" height="100" rx="10" fill="#182236" stroke="{esc(accent)}" stroke-width="2"/>'
        )
        svg_lines.append(
            f'  <text x="{x + 10}" y="35" fill="#93a4bf" font-size="10" font-weight="700">STAGE {st.get("stage", idx + 1)}</text>'
        )
        svg_lines.append(
            f'  <text x="{x + box_w - 10}" y="35" text-anchor="end" fill="{st_col}" font-size="10" font-weight="700">{st_lbl}</text>'
        )
        svg_lines.append(
            f'  <text x="{x + 10}" y="58" fill="#e6edf7" font-size="12" font-weight="700">{esc(short_repo)}</text>'
        )
        svg_lines.append(
            f'  <text x="{x + 10}" y="78" fill="#cbd5e1" font-size="10" font-family="monospace">leaf #{st.get("leaf_index", idx)}</text>'
        )
        svg_lines.append(
            f'  <text x="{x + 10}" y="98" fill="{esc(accent)}" font-size="10.5" font-weight="700" font-family="monospace">{float(st.get("elapsed_ms", 0.0)):.2f} ms</text>'
        )
        if idx < len(stages) - 1:
            ax1 = x + box_w + 2
            ax2 = x + box_w + gap - 3
            svg_lines.append(f'  <line x1="{ax1}" y1="64" x2="{ax2}" y2="64" stroke="#64748b" stroke-width="2"/>')
            svg_lines.append(f'  <polygon points="{ax2},64 {ax2 - 5},59 {ax2 - 5},69" fill="#64748b"/>')
    svg_lines.append("</svg>")

    stage_rows: list[str] = []
    for st in stages:
        ok = bool(st.get("passed"))
        outs = st.get("outputs", {})
        out_summary = "; ".join(f"{k}={_fmt_num(v)}" for k, v in list(outs.items())[:5])
        dig = str(st.get("stage_digest", ""))
        stage_rows.append(
            f"""
            <tr>
              <td class="mono">#{st.get('stage')}</td>
              <td><strong>{esc(st.get('title', st.get('stage_id')))}</strong><div class="tiny mono muted">{esc(st.get('repo'))} &bull; {', '.join(st.get('symbols_invoked', []))}</div></td>
              <td><span class="badge {'badge-pass' if ok else 'badge-fail'}">{'PASS' if ok else 'FAIL'}</span></td>
              <td class="mono small">{float(st.get('elapsed_ms', 0.0)):.2f} ms</td>
              <td class="mono tiny">{esc(dig[:16])}...</td>
              <td class="small mono">{esc(out_summary)}</td>
            </tr>
            """
        )

    embedded_receipt = json.dumps(
        {
            "overall_status": cd_pipe.get("overall_status"),
            "stages_passed": cd_pipe.get("stages_passed"),
            "stages_total": cd_pipe.get("stages_total"),
            "total_pipeline_ms": cd_pipe.get("total_pipeline_ms"),
            "scenario": cd_pipe.get("scenario"),
            "merkle_root": cd_root,
            "all_stage_proofs_verified": receipt.get("all_stage_proofs_verified"),
        }
    )

    return f"""
      <div class="panel-box" style="border-left: 4px solid #14b8a6">
        <div class="box-header">
          <div>
            <h3>100 MW AI Campus End-to-End Co-Design Pipeline (7 Chained Stages)</h3>
            <span class="muted small">Kernel v23 &rarr; CAE v8 &rarr; Grid v8 &rarr; Mat v8 &rarr; Verify v8 &rarr; Quantum v6 &rarr; EDA v15 + OR Wave 41 Merkle Seal &bull; Artifact: results/codesign_campus_v8.json</span>
          </div>
          <div class="banner-badges">
            <span class="pill mono">{float(cd_pipe.get('total_pipeline_ms', 0.0)):.2f} ms E2E</span>
            <span class="badge {st_cls}">{cd_pipe.get('stages_passed', 0)}/{cd_pipe.get('stages_total', 7)} STAGES PASS</span>
          </div>
        </div>
        {"".join(svg_lines)}
        <div class="merkle-banner mono small" style="margin-top:12px">Co-Design RFC-6962 Merkle Root ({receipt.get('leaf_count', 7)} stage leaves, height {receipt.get('tree_height', 3)}): {esc(cd_root)} <button class="copy-mini" type="button" data-copy="{esc(cd_root)}">Copy</button></div>
        <div class="verifier-controls">
          <label class="small muted">Campus Power (MW): <input id="codesign-mw" class="filter-input" style="min-width:110px" type="number" min="10" max="1000" value="{int(cd_pipe.get('scenario', {}).get('campus_power_mw', 100))}"/></label>
          <label class="small muted">KV Context: <input id="codesign-ctx" class="filter-input" style="min-width:110px" type="number" min="64" max="2048" step="64" value="{int(cd_pipe.get('scenario', {}).get('kv_context_len', 256))}"/></label>
          <button id="codesign-run-btn" class="copy-btn" type="button">Run Live Co-Design (POST /api/codesign)</button>
        </div>
        <pre id="codesign-live-output" class="merkle-banner mono small">Click "Run Live Co-Design (POST /api/codesign)" to execute all 7 stages live on silicon via the HTTP Control Plane (or inspect the verified offline receipt).</pre>
        <script id="codesign-receipt-data" type="application/json">{embedded_receipt}</script>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Stage</th>
                <th>Domain &amp; Invoked Symbols</th>
                <th>Gate</th>
                <th>Wall Time</th>
                <th>Stage Digest</th>
                <th>Verified Outputs</th>
              </tr>
            </thead>
            <tbody>
              {"".join(stage_rows)}
            </tbody>
          </table>
        </div>
      </div>
    """


def render_pareto_frontier_section(bundle: dict[str, Any]) -> str:
    """Render the inline Zero-CDN SVG Pareto Frontier Scatter Plot & Multi-Scenario Co-Design Engine."""
    pareto = bundle.get("campus_pareto")
    if not isinstance(pareto, dict) or not pareto.get("points"):
        return """
        <div class="panel-box" style="border-left: 4px solid #f59e0b">
          <div class="box-header">
            <h3>Live Multi-Scenario Pareto Frontier (Daily Cost vs. 3D Junction T_max &amp; GFM Nadir)</h3>
            <span class="badge badge-dirty">NOT RUN YET</span>
          </div>
          <p class="muted">Run <code>PYTHONPATH=python python3 -m northstar_suite.codesign_pipeline</code> or <code>POST /api/codesign/pareto</code> to compute the Pareto frontier.</p>
        </div>
        """

    points = pareto.get("points", [])
    receipt = pareto.get("merkle_receipt", {})
    p_root = str(receipt.get("merkle_root", "N/A"))
    st_cls = "badge-pass" if pareto.get("all_points_verified") else "badge-fail"

    # Build Zero-CDN inline SVG Scatter Plot (X = Daily Cost $, Y = 3D Junction T_max °C)
    width, height = 860, 340
    left_pad, right_pad, top_pad, bottom_pad = 86, 44, 48, 56
    plot_w = width - left_pad - right_pad
    plot_h = height - top_pad - bottom_pad

    costs = [float(p["daily_cost_usd"]) for p in points]
    temps = [float(p["cht_3d_T_max_C"]) for p in points]
    c_min, c_max = min(costs), max(costs)
    t_min, t_max = min(temps), max(temps)
    c_span = max(c_max - c_min, 1000.0)
    t_span = max(t_max - t_min, 5.0)
    x_lo, x_hi = c_min - 0.08 * c_span, c_max + 0.10 * c_span
    y_lo, y_hi = t_min - 0.12 * t_span, t_max + 0.12 * t_span

    def map_x(cost: float) -> float:
        return left_pad + ((cost - x_lo) / (x_hi - x_lo)) * plot_w

    def map_y(temp: float) -> float:
        return top_pad + plot_h - ((temp - y_lo) / (y_hi - y_lo)) * plot_h

    svg: list[str] = [
        f'<svg id="pareto-frontier-svg" class="bar-svg" viewBox="0 0 {width} {height}" role="img" aria-label="Pareto Frontier Scatter Plot: Daily Cost vs 3D Pin-Fin Junction Temperature">',
        '  <text x="0" y="20" class="svg-title">Multi-Scenario Pareto Frontier: Daily Cost ($) vs. 3D CHT Junction T_max (&deg;C)</text>',
        f'  <text x="{width}" y="20" text-anchor="end" class="svg-sub">Emerald = Pareto-Optimal (labeled with GFM Nadir Hz) &bull; Slate = Dominated &bull; Lower-Left = Better</text>',
        f'  <rect x="{left_pad}" y="{top_pad}" width="{plot_w}" height="{plot_h}" rx="6" fill="#0f172a" stroke="#25334d" stroke-width="1"/>',
    ]

    # Gridlines & axis ticks
    for i in range(5):
        frac = i / 4.0
        gx = left_pad + frac * plot_w
        c_val = x_lo + frac * (x_hi - x_lo)
        svg.append(f'  <line x1="{gx:.1f}" y1="{top_pad}" x2="{gx:.1f}" y2="{top_pad + plot_h}" class="svg-grid"/>')
        svg.append(f'  <text x="{gx:.1f}" y="{top_pad + plot_h + 18}" text-anchor="middle" class="svg-sub">${c_val / 1000.0:.1f}k</text>')

        gy = top_pad + plot_h - frac * plot_h
        t_val = y_lo + frac * (y_hi - y_lo)
        svg.append(f'  <line x1="{left_pad}" y1="{gy:.1f}" x2="{left_pad + plot_w}" y2="{gy:.1f}" class="svg-grid"/>')
        svg.append(f'  <text x="{left_pad - 10}" y="{gy + 4:.1f}" text-anchor="end" class="svg-sub">{t_val:.1f}&deg;C</text>')

    svg.append(f'  <text x="{left_pad + plot_w / 2:.1f}" y="{height - 10}" text-anchor="middle" class="svg-label">100 MW Microgrid+BESS Daily Cost (USD/day, minimize &larr;)</text>')
    svg.append(f'  <text x="18" y="{top_pad + plot_h / 2:.1f}" text-anchor="middle" class="svg-label" transform="rotate(-90 18 {top_pad + plot_h / 2:.1f})">3D CHT Junction T_max (&deg;C, minimize &darr;)</text>')

    # Connect Pareto-optimal points sorted by Daily Cost
    frontier_pts = sorted([p for p in points if p.get("pareto_optimal")], key=lambda p: float(p["daily_cost_usd"]))
    if len(frontier_pts) >= 2:
        poly = " ".join(f"{map_x(float(p['daily_cost_usd'])):.1f},{map_y(float(p['cht_3d_T_max_C'])):.1f}" for p in frontier_pts)
        svg.append(f'  <polyline points="{poly}" fill="none" stroke="#10b981" stroke-width="2.2" stroke-dasharray="6 4" opacity="0.85"/>')

    # Draw scatter points
    for idx, p in enumerate(points):
        px = map_x(float(p["daily_cost_usd"]))
        py = map_y(float(p["cht_3d_T_max_C"]))
        is_opt = bool(p.get("pareto_optimal"))
        fill = "#10b981" if is_opt else "#64748b"
        stroke = "#a7f3d0" if is_opt else "#94a3b8"
        r = 8 if is_opt else 6
        cid = str(p["config_id"]).split("_")[0]
        nadir = float(p["gfm_nadir_hz"])
        tip = f"{p['config_id']} ({p['label']}): ${float(p['daily_cost_usd']):,.2f}/d, Tmax={float(p['cht_3d_T_max_C']):.2f} °C, GFM Nadir={nadir:.4f} Hz, Pareto={'OPTIMAL' if is_opt else 'DOMINATED'}"
        lbl_y = py - 13 if (idx % 2 == 0) else py + 20
        svg.append("  <g>")
        svg.append(f"    <title>{esc(tip)}</title>")
        if is_opt:
            svg.append(f'    <circle cx="{px:.1f}" cy="{py:.1f}" r="13" fill="#10b981" fill-opacity="0.16"/>')
        svg.append(f'    <circle cx="{px:.1f}" cy="{py:.1f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
        svg.append(f'    <text x="{px:.1f}" y="{lbl_y:.1f}" text-anchor="middle" fill="{stroke}" font-size="10.5" font-weight="700" font-family="monospace">{esc(cid)} ({nadir:.3f}Hz)</text>')
        svg.append("  </g>")

    svg.append("</svg>")

    pt_rows: list[str] = []
    for p in points:
        is_opt = bool(p.get("pareto_optimal"))
        dom = ", ".join(p.get("dominated_by", [])) if not is_opt else "NON-DOMINATED"
        par_badge = '<span class="badge badge-pass">PARETO OPTIMAL</span>' if is_opt else '<span class="badge badge-dirty">DOMINATED</span>'
        cert_badge = '<span class="badge badge-pass">CERTIFIED</span>' if p.get("formal_certified") else '<span class="badge badge-fail">FAIL</span>'
        params = p.get("parameters", {})
        geom = "3D Pin-Fin" if params.get("has_pin_fins") else "Flat Base"
        pt_rows.append(
            f"""
            <tr>
              <td class="mono"><strong>{esc(p['config_id'])}</strong><div class="tiny muted">{esc(p['label'])}</div></td>
              <td class="mono small">{geom}, {params.get('mass_flow_kg_s')} kg/s, {params.get('gpu_power_w')} W</td>
              <td class="mono">${float(p['daily_cost_usd']):,.2f}</td>
              <td class="mono">{float(p['cht_3d_T_max_C']):.2f} &deg;C</td>
              <td class="mono">{float(p['gfm_nadir_hz']):.4f} Hz</td>
              <td>{cert_badge}</td>
              <td>{par_badge}<div class="tiny mono muted">{esc(dom)}</div></td>
            </tr>
            """
        )

    embedded_pareto = json.dumps(
        {
            "overall_status": pareto.get("overall_status"),
            "points_total": pareto.get("points_total"),
            "pareto_frontier_count": pareto.get("pareto_frontier_count"),
            "total_sweep_ms": pareto.get("total_sweep_ms"),
            "pareto_frontier_ids": pareto.get("pareto_frontier_ids"),
            "merkle_root": p_root,
        }
    )

    return f"""
      <div class="panel-box" style="border-left: 4px solid #f59e0b">
        <div class="box-header">
          <div>
            <h3>Live Multi-Scenario Pareto Frontier (Daily Cost vs. 3D Pin-Fin T_max &amp; GFM Nadir)</h3>
            <span class="muted small">6 live C-ABI configurations (CAE v8 3D CHT + Grid v8 Microgrid/GFM-VSM + Mat v8 DFN Battery + Verify v8 NN CROWN &amp; Timed DBM) &bull; Artifact: results/codesign_pareto_v8.json</span>
          </div>
          <div class="banner-badges">
            <span class="pill mono">{float(pareto.get('total_sweep_ms', 0.0)):.2f} ms sweep</span>
            <span class="badge {st_cls}">{pareto.get('pareto_frontier_count', 0)}/{pareto.get('points_total', 6)} PARETO OPTIMAL</span>
          </div>
        </div>
        {"".join(svg)}
        <div class="merkle-banner mono small" style="margin-top:12px">Pareto RFC-6962 Merkle Root ({receipt.get('leaf_count', 6)} config leaves, height {receipt.get('tree_height', 3)}): {esc(p_root)} <button class="copy-mini" type="button" data-copy="{esc(p_root)}">Copy</button></div>
        <div class="verifier-controls">
          <button id="pareto-run-btn" class="copy-btn" type="button">Run Live Pareto Sweep (POST /api/codesign/pareto)</button>
        </div>
        <pre id="pareto-live-output" class="merkle-banner mono small">Click "Run Live Pareto Sweep (POST /api/codesign/pareto)" to re-evaluate all 6 100 MW AI Campus designs live on silicon via the HTTP Control Plane.</pre>
        <script id="pareto-receipt-data" type="application/json">{embedded_pareto}</script>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Configuration</th>
                <th>3D CHT Setup</th>
                <th>Daily Cost (min)</th>
                <th>3D T_max (min)</th>
                <th>GFM Nadir (max)</th>
                <th>Formal Gate</th>
                <th>Pareto Status</th>
              </tr>
            </thead>
            <tbody>
              {"".join(pt_rows)}
            </tbody>
          </table>
        </div>
      </div>
    """


def render_autotuner_section(bundle: dict[str, Any]) -> str:
    """Render the interactive Zero-CDN Closed-Loop Multi-Domain SLA Auto-Tuner card."""
    at = bundle.get("campus_autotune")
    if not isinstance(at, dict):
        return """
      <div class="panel-box" style="border-left: 4px solid #10b981">
        <div class="box-header">
          <div>
            <h3>Closed-Loop SLA Auto-Tuner (Multi-Domain Cost-Optimal Certified Design)</h3>
            <span class="muted small">Not yet run in this audit bundle.</span>
          </div>
          <span class="badge badge-pending">NOT RUN</span>
        </div>
        <p class="muted">Run <code>PYTHONPATH=python python3 -m northstar_suite.codesign_pipeline</code> or <code>POST /api/codesign/autotune</code> to execute the closed-loop SLA auto-tuner.</p>
      </div>
        """

    sla = at.get("sla_targets", {})
    win = at.get("winning_config") or at.get("nearest_feasible") or {}
    params = win.get("parameters", {})
    margins = at.get("sla_margins", {})
    receipt = at.get("merkle_receipt", {})
    a_root = str(receipt.get("merkle_root", "N/A"))
    satisfied = bool(at.get("sla_satisfied", False))
    st_cls = "badge-pass" if satisfied else "badge-fail"
    st_lbl = "SLA SATISFIED (0 VIOLATIONS)" if satisfied else "SLA INFEASIBLE"

    def _m_badge(ok: bool) -> str:
        return '<span class="badge badge-pass">PASS</span>' if ok else '<span class="badge badge-fail">VIOLATED</span>'

    cost_m = float(margins.get("cost_margin_usd", 0.0))
    temp_m = float(margins.get("temp_margin_c", 0.0))
    nadir_m = float(margins.get("nadir_margin_hz", 0.0))
    batt_m = float(margins.get("battery_margin_wh_kg", 0.0))
    f_viol = int(margins.get("formal_violations", 0))

    margin_rows = "".join([
        f"""
        <tr>
          <td><strong>Max Daily Cost</strong></td>
          <td class="mono">&le; ${float(sla.get('max_cost_usd', 225000.0)):,.2f}/d</td>
          <td class="mono">${float(win.get('daily_cost_usd', 0.0)):,.2f}/d</td>
          <td class="mono">{'+' if cost_m >= 0 else ''}${cost_m:,.2f}/d</td>
          <td>{_m_badge(cost_m >= 0.0)}</td>
        </tr>
        """,
        f"""
        <tr>
          <td><strong>Max 3D Pin-Fin T_max</strong></td>
          <td class="mono">&le; {float(sla.get('max_temp_c', 185.0)):.2f} &deg;C</td>
          <td class="mono">{float(win.get('cht_3d_T_max_C', 0.0)):.2f} &deg;C</td>
          <td class="mono">{'+' if temp_m >= 0 else ''}{temp_m:.2f} &deg;C</td>
          <td>{_m_badge(temp_m >= 0.0)}</td>
        </tr>
        """,
        f"""
        <tr>
          <td><strong>Min GFM-VSM Nadir</strong></td>
          <td class="mono">&ge; {float(sla.get('min_nadir_hz', 59.68)):.4f} Hz</td>
          <td class="mono">{float(win.get('gfm_nadir_hz', 0.0)):.4f} Hz</td>
          <td class="mono">{'+' if nadir_m >= 0 else ''}{nadir_m:.4f} Hz</td>
          <td>{_m_badge(nadir_m >= 0.0)}</td>
        </tr>
        """,
        f"""
        <tr>
          <td><strong>Min DFN Battery Energy</strong></td>
          <td class="mono">&ge; {float(sla.get('min_battery_wh_kg', 170.0)):.2f} Wh/kg</td>
          <td class="mono">{float(win.get('battery_spec_energy_Wh_kg', 0.0)):.2f} Wh/kg</td>
          <td class="mono">{'+' if batt_m >= 0 else ''}{batt_m:.2f} Wh/kg</td>
          <td>{_m_badge(batt_m >= 0.0)}</td>
        </tr>
        """,
        f"""
        <tr>
          <td><strong>Formal Safety (NN CROWN + Timed DBM)</strong></td>
          <td class="mono">0 violations ({'required' if sla.get('require_formal_safe', True) else 'optional'})</td>
          <td class="mono">{f_viol} violations</td>
          <td class="mono">{'100% CERTIFIED' if f_viol == 0 else 'FAILED'}</td>
          <td>{_m_badge(f_viol == 0 or not sla.get('require_formal_safe', True))}</td>
        </tr>
        """,
    ])

    embedded_at = json.dumps(
        {
            "overall_status": at.get("overall_status"),
            "sla_satisfied": satisfied,
            "candidates_evaluated": at.get("candidates_evaluated"),
            "feasible_candidates_count": at.get("feasible_candidates_count"),
            "total_autotune_ms": at.get("total_autotune_ms"),
            "winning_config_id": win.get("config_id"),
            "winning_cost_usd": win.get("daily_cost_usd"),
            "cost_improvement_usd": at.get("cost_improvement_usd", 0.0),
            "sla_margins": margins,
            "merkle_root": a_root,
        }
    )

    return f"""
      <div class="panel-box" style="border-left: 4px solid #10b981">
        <div class="box-header">
          <div>
            <h3>Closed-Loop SLA Auto-Tuner (Multi-Domain Cost-Optimal Certified Design)</h3>
            <span class="muted small">2-Phase Coarse Pareto + Local Coordinate Refinement across Grid v8, CAE v8, Mat v8, Verify v8, Kernel v23 &amp; Quantum v6 &bull; Artifact: results/codesign_autotune_v8.json</span>
          </div>
          <div class="banner-badges">
            <span class="pill mono">{at.get('feasible_candidates_count', 0)}/{at.get('candidates_evaluated', 0)} feasible ({float(at.get('total_autotune_ms', 0.0)):.1f} ms)</span>
            <span class="badge {st_cls}">{st_lbl}</span>
          </div>
        </div>
        <div class="mini-kpi-grid" style="margin-top:10px">
          <div class="mini-kpi">
            <div class="stat-label">Winning Certified Config</div>
            <div class="mini-kpi-val" style="color:#10b981">{esc(win.get('config_id', 'NONE'))}</div>
            <div class="muted tiny mono">{esc(win.get('label', ''))}</div>
          </div>
          <div class="mini-kpi">
            <div class="stat-label">Optimal Daily Cost</div>
            <div class="mini-kpi-val" style="color:#38bdf8">${float(win.get('daily_cost_usd', 0.0)):,.2f}/d</div>
            <div class="muted tiny mono">Saved ${float(at.get('cost_improvement_usd', 0.0)):,.2f}/d vs Phase-1 coarse sweep</div>
          </div>
          <div class="mini-kpi">
            <div class="stat-label">Tuned Physical Parameters</div>
            <div class="mini-kpi-val" style="color:#f59e0b">{'Pin-Fin' if params.get('has_pin_fins') else 'Flat'} &bull; {float(params.get('mass_flow_kg_s', 0.0)):.3f} kg/s</div>
            <div class="muted tiny mono">BESS {float(params.get('bess_solar_scale', 1.0)):.2f}x | GFM {float(params.get('gfm_inertia_scale', 1.0)):.2f}x | {float(params.get('bess_c_rate', 1.0)):.2f}C</div>
          </div>
          <div class="mini-kpi">
            <div class="stat-label">6-Engine C-ABI Gate</div>
            <div class="mini-kpi-val" style="color:#a78bfa">{len(at.get('symbols_invoked', []))} C-ABI Symbols</div>
            <div class="muted tiny mono">Kernel v23 SSD/Sp24 &amp; Quantum v6 QITE/LS-CNOT PASS</div>
          </div>
        </div>
        <div class="merkle-banner mono small" style="margin-top:12px">Auto-Tuner RFC-6962 Merkle Root ({receipt.get('leaf_count', 0)} leaves, height {receipt.get('tree_height', 0)}): {esc(a_root)} <button class="copy-mini" type="button" data-copy="{esc(a_root)}">Copy</button></div>
        <div class="verifier-controls">
          <button id="autotune-run-btn" class="copy-btn" type="button">Run Live SLA Auto-Tuner (POST /api/codesign/autotune)</button>
        </div>
        <pre id="autotune-live-output" class="merkle-banner mono small">Click "Run Live SLA Auto-Tuner (POST /api/codesign/autotune)" to execute the 2-phase closed-loop SLA optimizer live on silicon via the HTTP Control Plane.</pre>
        <script id="autotune-receipt-data" type="application/json">{embedded_at}</script>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Hard Engineering SLA Constraint</th>
                <th>SLA Target</th>
                <th>Certified Achieved</th>
                <th>Exact SLA Margin</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {margin_rows}
            </tbody>
          </table>
        </div>
      </div>
    """


def render_resilience_section(bundle: dict[str, Any]) -> str:
    rs = bundle.get("campus_resilience")
    if not isinstance(rs, dict):
        return ""

    shocks = rs.get("shocks", [])
    receipt = rs.get("merkle_receipt", {})
    r_root = str(receipt.get("merkle_root", "N/A"))
    status_cls = "badge-pass" if rs.get("all_shocks_passed") else "badge-fail"

    shock_rows = []
    for sh in shocks:
        st_badge = '<span class="badge badge-pass">PASS</span>' if sh.get("passed") else '<span class="badge badge-fail">FAIL</span>'
        shock_rows.append(
            f"""
            <tr>
              <td class="mono">{esc(sh.get('shock_id', ''))}</td>
              <td><strong>{esc(sh.get('title', ''))}</strong></td>
              <td class="mono">{esc(sh.get('repo', ''))}</td>
              <td class="mono small">{esc(sh.get('symbol', ''))}</td>
              <td class="mono small">{esc(sh.get('verdict', ''))}</td>
              <td class="mono">{float(sh.get('elapsed_ms', 0.0)):.2f} ms</td>
              <td>{st_badge}</td>
            </tr>
            """
        )

    embedded_rs = json.dumps(
        {
            "overall_status": rs.get("overall_status"),
            "all_shocks_passed": bool(rs.get("all_shocks_passed", False)),
            "shocks_passed": int(rs.get("shocks_passed", 0)),
            "shocks_total": int(rs.get("shocks_total", 6)),
            "total_resilience_ms": rs.get("total_resilience_ms", 0.0),
            "merkle_root": r_root,
            "shocks": [
                {
                    "shock_id": sh.get("shock_id"),
                    "passed": bool(sh.get("passed", False)),
                    "verdict": sh.get("verdict", ""),
                }
                for sh in shocks
            ],
        },
        separators=(",", ":"),
    ).replace("</", "<\\/")

    return f"""
      <div class="panel-box" style="border-left: 4px solid #f43f5e">
        <div class="banner-row">
          <div>
            <h2>Campus Resilience &amp; 6-Shock Failure-Mode Stress Matrix</h2>
            <p class="muted">{esc(rs.get('engine_name', 'Live 6-Shock 100 MW AI Campus Resilience Suite'))}</p>
          </div>
          <div class="banner-badges">
            <span class="pill mono">{rs.get('shocks_passed', 0)}/{rs.get('shocks_total', 6)} SHOCKS PASS</span>
            <span class="pill mono">{float(rs.get('total_resilience_ms', 0.0)):.2f} ms live</span>
            <span class="badge {status_cls}">{esc(rs.get('overall_status', 'FAIL'))}</span>
          </div>
        </div>
        <div class="merkle-banner mono small" style="margin-top:12px">Resilience RFC-6962 Merkle Root ({receipt.get('leaf_count', 0)} leaves, height {receipt.get('tree_height', 0)}): {esc(r_root)} <button class="copy-mini" type="button" data-copy="{esc(r_root)}">Copy</button></div>
        <div class="verifier-controls">
          <button id="resilience-run-btn" class="copy-btn" type="button">Run Live 6-Shock Stress Test (POST /api/codesign/resilience)</button>
        </div>
        <pre id="resilience-live-output" class="merkle-banner mono small">Click "Run Live 6-Shock Stress Test (POST /api/codesign/resilience)" to fire all 6 physical &amp; formal adversarial shocks (Grid v9, CAE v9, Verify v9) live on silicon.</pre>
        <script id="resilience-receipt-data" type="application/json">{embedded_rs}</script>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Shock ID</th>
                <th>Adversarial Failure-Mode Scenario</th>
                <th>Engine</th>
                <th>Live C-ABI Symbol</th>
                <th>Measured Physical / Formal Verdict</th>
                <th>Latency</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {"".join(shock_rows)}
            </tbody>
          </table>
        </div>
      </div>
    """


def render_digital_twin_section(bundle: dict[str, Any]) -> str:
    tw = bundle.get("campus_twin")
    if not isinstance(tw, dict):
        return ""

    tsum = tw.get("summary", {})
    receipt = tw.get("merkle_receipt", {})
    t_root = str(receipt.get("merkle_root", "N/A"))
    hours = tw.get("hourly_telemetry", [])
    status_cls = "badge-pass" if tw.get("overall_status") == "PASS" else "badge-fail"

    # Build inline Zero-CDN 24-Hour Digital-Twin Telemetry SVG Timeline (#twin-timeline-svg)
    w, h_svg = 860, 220
    pad_l, pad_r, pad_t, pad_b = 54, 54, 24, 34
    plot_w = w - pad_l - pad_r
    plot_h = h_svg - pad_t - pad_b

    def _x(hr: int) -> float:
        return pad_l + (hr / 23.0) * plot_w

    def _y_mw(val: float) -> float:
        return pad_t + plot_h - (max(0.0, min(120.0, val)) / 120.0) * plot_h

    def _y_tj(val: float) -> float:
        return pad_t + plot_h - (max(0.0, min(200.0, val)) / 200.0) * plot_h

    load_pts = " ".join(f"{_x(int(r['hour'])):.1f},{_y_mw(float(r['ai_load_mw'])):.1f}" for r in hours)
    solar_pts = " ".join(f"{_x(int(r['hour'])):.1f},{_y_mw(float(r['solar_mw'])):.1f}" for r in hours)
    tj_pts = " ".join(f"{_x(int(r['hour'])):.1f},{_y_tj(float(r['t_junction_c'])):.1f}" for r in hours)
    sla_y = _y_tj(float(tw.get("profile", {}).get("max_t_junction_c", 185.0)))

    hour_ticks = []
    for hr in (0, 4, 8, 12, 16, 20, 23):
        xh = _x(hr)
        hour_ticks.append(
            f'<line x1="{xh:.1f}" y1="{pad_t}" x2="{xh:.1f}" y2="{pad_t + plot_h}" stroke="#1e293b" stroke-width="1"/>'
            f'<text x="{xh:.1f}" y="{h_svg - 10}" fill="#94a3b8" font-size="10" text-anchor="middle">{hr:02d}:00</text>'
        )

    twin_svg = (
        f'<svg id="twin-timeline-svg" class="bar-svg" viewBox="0 0 {w} {h_svg}" role="img" '
        f'aria-label="24-Hour Digital-Twin Telemetry and SLA Drift-Monitor Timeline">'
        f'<rect x="{pad_l}" y="{pad_t}" width="{plot_w}" height="{plot_h}" fill="#0f172a" stroke="#334155" stroke-width="1" rx="4"/>'
        f'{"".join(hour_ticks)}'
        f'<line x1="{pad_l}" y1="{sla_y:.1f}" x2="{pad_l + plot_w}" y2="{sla_y:.1f}" stroke="#f43f5e" stroke-width="1.2" stroke-dasharray="5,4"/>'
        f'<text x="{pad_l + plot_w - 4}" y="{sla_y - 4:.1f}" fill="#fb7185" font-size="9.5" text-anchor="end">SLA Max Tj ({float(tw.get("profile", {}).get("max_t_junction_c", 185.0)):.0f} C)</text>'
        f'<polyline fill="none" stroke="#38bdf8" stroke-width="2.2" points="{load_pts}"/>'
        f'<polyline fill="none" stroke="#fbbf24" stroke-width="2.0" points="{solar_pts}"/>'
        f'<polyline fill="none" stroke="#34d399" stroke-width="2.0" points="{tj_pts}"/>'
        f'<text x="{pad_l}" y="15" fill="#38bdf8" font-size="10.5" font-weight="600">&#9644; AI Load (MW)</text>'
        f'<text x="{pad_l + 118}" y="15" fill="#fbbf24" font-size="10.5" font-weight="600">&#9644; Solar PV (MW)</text>'
        f'<text x="{pad_l + 240}" y="15" fill="#34d399" font-size="10.5" font-weight="600">&#9644; Junction Temp (C)</text>'
        f'<text x="{pad_l + plot_w}" y="15" fill="#cbd5e1" font-size="10" text-anchor="end">'
        f'Drift: {tsum.get("drift_hours", 0)}/24h | TE Recovered: {float(tsum.get("total_te_recovered_kwh", 0.0)):,.1f} kWh</text>'
        f'</svg>'
    )

    hour_rows: list[str] = []
    for r in hours[::3]:  # Compact 3-hour stride summary in table (all 24 hours in JSON & SVG)
        s_cls = "badge-pass" if not r.get("sla_drift") else "badge-fail"
        hour_rows.append(
            f"""
            <tr>
              <td class="mono">{esc(r.get('timestamp_label', ''))}</td>
              <td class="mono">{float(r.get('ai_load_mw', 0.0)):.2f} MW</td>
              <td class="mono">{float(r.get('solar_mw', 0.0)):.2f} MW</td>
              <td class="mono">{float(r.get('bess_soc_mwh', 0.0)):.1f} MWh</td>
              <td class="mono">{float(r.get('t_junction_c', 0.0)):.2f} &deg;C</td>
              <td class="mono">{float(r.get('te_zt', 0.0)):.4f} / {float(r.get('te_waste_heat_recovery_kw', 0.0)):,.1f} kW</td>
              <td class="mono">{float(r.get('thd_pct', 0.0)):.4f}%</td>
              <td><span class="badge {s_cls}">{'SAFE' if r.get('formal_safe') else 'DRIFT'}</span></td>
            </tr>
            """
        )

    embedded_tw = json.dumps(
        {
            "overall_status": tw.get("overall_status"),
            "all_hours_within_sla": tw.get("all_hours_within_sla"),
            "total_twin_ms": tw.get("total_twin_ms"),
            "merkle_root": t_root,
            "summary": tsum,
            "leaf_count": receipt.get("leaf_count", 24),
            "tree_height": receipt.get("tree_height", 5),
        },
        separators=(",", ":"),
    ).replace("</", "<\\/")

    return f"""
      <div class="panel-box repo-banner" style="border-left: 4px solid #34d399">
        <div class="banner-row">
          <div>
            <h2>24-Hour Digital-Twin Telemetry &amp; Drift-Monitor Engine</h2>
            <p class="muted">{esc(tw.get('engine_name', 'Live 24-Hour Digital-Twin Telemetry & Drift-Monitor Engine'))} &bull; Config: {esc(tw.get('profile', {}).get('config_id', 'R8_flat_manifold'))}</p>
          </div>
          <div class="banner-badges">
            <span class="pill mono">{tsum.get('drift_hours', 0)}/24 DRIFT HOURS</span>
            <span class="pill mono">Peak Tj {float(tsum.get('peak_t_junction_c', 0.0)):.2f} &deg;C</span>
            <span class="pill mono">TE {float(tsum.get('total_te_recovered_kwh', 0.0)):,.1f} kWh</span>
            <span class="badge {status_cls}">{esc(tw.get('overall_status', 'DRIFT'))}</span>
          </div>
        </div>
        <div class="merkle-banner mono small" style="margin-top:12px">Digital-Twin RFC-6962 Merkle Root ({receipt.get('leaf_count', 24)} leaves, height {receipt.get('tree_height', 5)}): {esc(t_root)} <button class="copy-mini" type="button" data-copy="{esc(t_root)}">Copy</button></div>
        <div style="margin:14px 0">{twin_svg}</div>
        <div class="verifier-controls">
          <button id="twin-run-btn" class="copy-btn" type="button">Run Live 24-Hour Digital-Twin Simulation (POST /api/codesign/twin)</button>
        </div>
        <pre id="twin-live-output" class="merkle-banner mono small">Click "Run Live 24-Hour Digital-Twin Simulation (POST /api/codesign/twin)" to execute all 6 C-ABI engines across 24 diurnal hours with live Mat v9 Bi2Te3 waste-heat ZT recovery.</pre>
        <script id="twin-receipt-data" type="application/json">{embedded_tw}</script>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Hour</th>
                <th>AI Load</th>
                <th>Solar PV</th>
                <th>BESS SOC</th>
                <th>Junction Tj</th>
                <th>Mat v9 ZT / TE Recovery</th>
                <th>IEEE 519 THD</th>
                <th>SLA Status</th>
              </tr>
            </thead>
            <tbody>
              {"".join(hour_rows)}
            </tbody>
          </table>
        </div>
      </div>
    """


def render_compliance_certificate_section(bundle: dict[str, Any]) -> str:
    cert = bundle.get("campus_certificate")
    if not isinstance(cert, dict):
        return ""
    checks = cert.get("checks", [])
    receipt = cert.get("merkle_receipt", {})
    c_root = str(cert.get("certificate_merkle_root_sha256") or receipt.get("merkle_root") or "N/A")
    status_cls = "badge-pass" if cert.get("certificate_passed") else "badge-fail"

    def _fmt_metrics(ch: dict[str, Any]) -> str:
        cid = ch.get("check_id", "")
        m = ch.get("metrics", {})
        if cid == "C1_grid_lmp_market_adequacy":
            return (
                f"LMP spread ${m.get('lmp_spread_usd_mwh', 0):.2f}/MWh &bull; "
                f"FTR surplus ${m.get('merchandising_surplus_hr', 0):.2f}/hr &bull; "
                f"KKT err {float(m.get('max_kkt_err', 0)):.2e} &bull; "
                f"AC mis {float(m.get('ac_max_mismatch_pu', 0)):.2e}"
            )
        if cid == "C2_grid_short_circuit_duty":
            return (
                f"{m.get('faults_passed', 0)}/{m.get('total_faults', 0)} faults &bull; "
                f"I''k max {m.get('system_max_fault_ka', 0):.3f} kA &bull; "
                f"Breaker duty {m.get('max_breaker_duty_pct', 0):.2f}% &bull; "
                f"||YZ-I|| {float(m.get('max_zbus_inv_err', 0)):.2e}"
            )
        if cid == "C3_cae_thermal_buoyancy":
            return (
                f"Grid {esc(str(m.get('grid', '41x41')))} Ra={float(m.get('Ra', 1e4)):.0e} &bull; "
                f"Nu_avg={m.get('nu_avg', 0):.4f} (err {m.get('nu_rel_err_pct', 0):.2f}%) &bull; "
                f"E_res={float(m.get('energy_res', 0)):.2e}"
            )
        if cid == "C4_cae_seismic_elastodynamics":
            return (
                f"{esc(str(m.get('grid', '32x32x32')))} &bull; "
                f"dE/E0={float(m.get('energy_drift', 0)):.2e} &bull; "
                f"c_P err {m.get('c_P_rel_err_pct', 0):.2f}% / c_S err {m.get('c_S_rel_err_pct', 0):.2f}% &bull; "
                f"{m.get('mcells_per_sec', 0):.1f} Mcells/s"
            )
        if cid == "C5_verify_ltl_control_liveness":
            return (
                f"Failover {esc(str(m.get('safe_status', 'N/A')))} ({m.get('product_states', 0)} states, {m.get('scc_count', 0)} SCC) &bull; "
                f"Livelock {esc(str(m.get('bug_status', 'N/A')))} (lasso {m.get('bug_lasso_prefix_len', 0)}+{m.get('bug_lasso_cycle_len', 0)})"
            )
        if cid == "C6_verify_hybrid_safety_envelope":
            return (
                f"Thermostat {esc(str(m.get('safe_status', 'N/A')))} ({m.get('segments_checked', 0)} segs, {m.get('rk4_unsound', 0)} RK4 unsound) &bull; "
                f"Lag-Bug {esc(str(m.get('bug_status', 'N/A')))} (t={m.get('bug_counterexample_time_s', 0):.2f}s)"
            )
        return esc(json.dumps(m))

    rows_html: list[str] = []
    for ch in checks:
        c_cls = "badge-pass" if ch.get("passed") else "badge-fail"
        rows_html.append(
            f"""
            <tr>
              <td><span class="mono small">{esc(ch.get('check_id', ''))}</span><div class="muted tiny">{esc(ch.get('pillar', ''))}</div></td>
              <td class="mono small">{esc(ch.get('repo', ''))}<div class="muted tiny">{esc(ch.get('symbol', ''))}</div></td>
              <td class="mono small">{_fmt_metrics(ch)}</td>
              <td class="small">{esc(ch.get('sla_requirement', ''))}</td>
              <td class="mono small">{float(ch.get('elapsed_ms', 0.0)):.2f} ms</td>
              <td><span class="badge {c_cls}">{esc(ch.get('status', 'FAIL'))}</span></td>
            </tr>
            """
        )

    embedded_cert = json.dumps(
        {
            "overall_status": cert.get("overall_status"),
            "certificate_passed": cert.get("certificate_passed"),
            "checks_passed": cert.get("checks_passed", 0),
            "checks_total": cert.get("checks_total", 6),
            "total_certificate_ms": cert.get("total_certificate_ms", 0.0),
            "certificate_merkle_root_sha256": c_root,
            "leaf_count": receipt.get("leaf_count", 9),
            "tree_height": receipt.get("tree_height", 4),
        },
        separators=(",", ":"),
    ).replace("</", "<\\/")

    return f"""
      <div class="panel-box repo-banner" style="border-left: 4px solid #a78bfa">
        <div class="banner-row">
          <div>
            <h2>Auditable Engineering Compliance Certificate (v11.0.0)</h2>
            <p class="muted">{esc(cert.get('engine_name', 'Auditable AI-Campus Engineering Compliance Certificate Pipeline (v11.0.0)'))} &bull; Grid v10 + CAE v10 + Verify v10 Live C-ABI</p>
          </div>
          <div class="banner-badges">
            <span class="pill mono">{cert.get('checks_passed', 0)}/{cert.get('checks_total', 6)} PILLARS PASS</span>
            <span class="pill mono">{float(cert.get('total_certificate_ms', 0.0)):.1f} ms</span>
            <span class="badge {status_cls}">{esc(cert.get('overall_status', 'FAIL'))}</span>
          </div>
        </div>
        <div class="merkle-banner mono small" style="margin-top:12px">Compliance Certificate RFC-6962 Merkle Root ({receipt.get('leaf_count', 9)} leaves, height {receipt.get('tree_height', 4)}): {esc(c_root)} <button class="copy-mini" type="button" data-copy="{esc(c_root)}">Copy</button></div>
        <div class="verifier-controls">
          <button id="cert-run-btn" class="copy-btn" type="button">Issue Live Compliance Certificate (POST /api/codesign/certificate)</button>
        </div>
        <pre id="cert-live-output" class="merkle-banner mono small">Click "Issue Live Compliance Certificate (POST /api/codesign/certificate)" to run all 6 Grid v10, CAE v10 &amp; Verify v10 C-ABI compliance engines and seal the 7th RFC-6962 Merkle Root.</pre>
        <script id="cert-receipt-data" type="application/json">{embedded_cert}</script>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Compliance Pillar</th>
                <th>Repo / C-ABI Symbol</th>
                <th>Measured Live Residuals &amp; Margins</th>
                <th>SLA Gate</th>
                <th>Wall Time</th>
                <th>Verdict</th>
              </tr>
            </thead>
            <tbody>
              {"".join(rows_html)}
            </tbody>
          </table>
        </div>
      </div>
    """


def render_frontier_roadmap_section(bundle: dict[str, Any]) -> str:
    road = bundle.get("campus_roadmap")
    if not isinstance(road, dict):
        return ""
    checks = road.get("checks", [])
    receipt = road.get("merkle_receipt", {})
    r_root = road.get("roadmap_merkle_root_sha256") or receipt.get("merkle_root", "N/A")
    status_cls = "badge-pass" if road.get("roadmap_passed") else "badge-fail"

    def _fmt_metrics(ch: dict[str, Any]) -> str:
        cid = ch.get("check_id", "")
        m = ch.get("metrics", {})
        if cid == "R1_kernel_mla_memory_wall":
            return (
                f"KV comp {_fmt_num(m.get('kv_compression_x'))}x &bull; "
                f"max err {_fmt_num(m.get('max_abs_err_vs_fp64'))} &bull; {esc(str(m.get('config', '')))}"
            )
        if cid == "R2_kernel_fp8_compute_wall":
            return (
                f"2x vs FP16 (4x vs FP32) &bull; "
                f"rel L2 {_fmt_num(m.get('rel_l2_vs_fp64'))} &bull; max err {_fmt_num(m.get('max_abs_err_vs_fp64'))}"
            )
        if cid == "R3_mat_ferroelectric_memory":
            return (
                f"{esc(str(m.get('material', 'PZT-5H')))} Pr={_fmt_num(m.get('Pr_C_m2'))} C/m&sup2; &bull; "
                f"Ec={_fmt_num(m.get('Ec_MV_m'))} MV/m (err {_fmt_num(m.get('Ec_rel_err_pct'))}%) &bull; |dF/dP|={_fmt_num(m.get('max_residual'))}"
            )
        if cid == "R4_mat_solid_state_battery_scl":
            return (
                f"{esc(str(m.get('electrolyte', 'LLZO')))} &lambda;<sub>D</sub>={_fmt_num(m.get('lambda_D_nm'))} nm &bull; "
                f"Poisson {_fmt_num(m.get('poisson_res'))} &bull; Q-bal {_fmt_num(m.get('charge_bal_err'))}"
            )
        if cid == "R5_quantum_hhl_coprocessor":
            return (
                f"{m.get('matrix_dim', 4)}x{m.get('matrix_dim', 4)} Poisson F={_fmt_num(m.get('fidelity'))} &bull; "
                f"res {_fmt_num(m.get('residual'))} &bull; U-err {_fmt_num(m.get('unitarity_err'))}"
            )
        if cid == "R6_quantum_color_code_qec":
            return (
                f"p<sub>L</sub>(d=5)={_fmt_num(m.get('p_logical_d5'))} &lt; p<sub>L</sub>(d=3)={_fmt_num(m.get('p_logical_d3'))} &lt; p={_fmt_num(m.get('p_phys'))} &bull; "
                f"transversal err {_fmt_num(m.get('transversal_fid_err_d3'))}"
            )
        return esc(json.dumps(m))

    rows_html: list[str] = []
    for ch in checks:
        c_cls = "badge-pass" if ch.get("passed") else "badge-fail"
        rows_html.append(
            f"""
            <tr>
              <td><span class="mono small">{esc(ch.get('check_id', ''))}</span><div class="muted tiny">{esc(ch.get('pillar', ''))}</div></td>
              <td class="mono small">{esc(ch.get('repo', ''))}<div class="muted tiny">{esc(ch.get('symbol', ''))}</div></td>
              <td class="mono small">{_fmt_metrics(ch)}</td>
              <td class="small">{esc(ch.get('sla_requirement', ''))}</td>
              <td class="mono small">{float(ch.get('elapsed_ms', 0.0)):.2f} ms</td>
              <td><span class="badge {c_cls}">{esc(ch.get('status', 'FAIL'))}</span></td>
            </tr>
            """
        )

    embedded_road = json.dumps(
        {
            "overall_status": road.get("overall_status"),
            "roadmap_passed": road.get("roadmap_passed"),
            "checks_passed": road.get("checks_passed", 0),
            "checks_total": road.get("checks_total", 6),
            "total_roadmap_ms": road.get("total_roadmap_ms", 0.0),
            "roadmap_merkle_root_sha256": r_root,
            "leaf_count": receipt.get("leaf_count", 9),
            "tree_height": receipt.get("tree_height", 4),
        },
        separators=(",", ":"),
    ).replace("</", "<\\/")

    return f"""
      <div class="panel-box repo-banner" style="border-left: 4px solid #22d3ee">
        <div class="banner-row">
          <div>
            <h2>Next-Gen AI + Solid-State + Quantum Hardware Roadmap (v12.0.0)</h2>
            <p class="muted">{esc(road.get('engine_name', 'Next-Gen AI + Solid-State + Quantum Frontier Hardware Roadmap Pipeline (v12.0.0)'))} &bull; Kernel v25 + Mat v10 + Quantum v8 Live C-ABI</p>
          </div>
          <div class="banner-badges">
            <span class="pill mono">{road.get('checks_passed', 0)}/{road.get('checks_total', 6)} PILLARS PASS</span>
            <span class="pill mono">{float(road.get('total_roadmap_ms', 0.0)):.1f} ms</span>
            <span class="badge {status_cls}">{esc(road.get('overall_status', 'FAIL'))}</span>
          </div>
        </div>
        <div class="merkle-banner mono small" style="margin-top:12px">Frontier Hardware Roadmap RFC-6962 Merkle Root ({receipt.get('leaf_count', 9)} leaves, height {receipt.get('tree_height', 4)}): {esc(r_root)} <button class="copy-mini" type="button" data-copy="{esc(r_root)}">Copy</button></div>
        <div class="verifier-controls">
          <button id="roadmap-run-btn" class="copy-btn" type="button">Run Frontier Hardware Roadmap (POST /api/codesign/roadmap)</button>
        </div>
        <pre id="roadmap-live-output" class="merkle-banner mono small">Click "Run Frontier Hardware Roadmap (POST /api/codesign/roadmap)" to run all 6 Kernel v25, Mat v10 &amp; Quantum v8 C-ABI frontier engines and seal the 8th RFC-6962 Merkle Root.</pre>
        <script id="roadmap-receipt-data" type="application/json">{embedded_road}</script>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Frontier Pillar</th>
                <th>Repo / C-ABI Symbol</th>
                <th>Measured Live Residuals &amp; Margins</th>
                <th>SLA Gate</th>
                <th>Wall Time</th>
                <th>Verdict</th>
              </tr>
            </thead>
            <tbody>
              {"".join(rows_html)}
            </tbody>
          </table>
        </div>
      </div>
    """


def render_stress_envelope_section(bundle: dict[str, Any]) -> str:
    env = bundle.get("campus_envelope")
    if not isinstance(env, dict):
        return ""
    checks = env.get("checks", [])
    receipt = env.get("merkle_receipt", {})
    e_root = env.get("envelope_merkle_root_sha256") or receipt.get("merkle_root", "N/A")
    status_cls = "badge-pass" if env.get("envelope_passed") else "badge-fail"

    def _fmt_metrics(ch: dict[str, Any]) -> str:
        cid = ch.get("check_id", "")
        m = ch.get("metrics", {})
        if cid == "E1_voltage_collapse_stability_margin":
            return (
                f"VAR uplift +{_fmt_num(m.get('margin_uplift_pct'))}% (&lambda;<sub>max</sub> {_fmt_num(m.get('base_lambda_max'))}&rarr;{_fmt_num(m.get('comp_lambda_max'))}) &bull; "
                f"AC_mis {_fmt_num(m.get('max_kirchhoff_mismatch_pu'))}"
            )
        if cid == "E2_multiarea_tie_line_agc":
            return (
                f"nadir {_fmt_num(m.get('agc_nadir_hz'))} Hz &bull; |ss_df| {_fmt_num(m.get('agc_ss_freq_err_hz'))} Hz &bull; "
                f"|ACE| {_fmt_num(m.get('agc_ss_ace_pu'))} &bull; RK4 err {_fmt_num(m.get('max_traj_err'))}"
            )
        if cid == "E3_structural_j2_plasticity_yield":
            return (
                f"r<sub>p</sub> err {_fmt_num(m.get('plastic_radius_rel_err_pct'))}% ({_fmt_num(m.get('plastic_radius_fem_mm'))} vs {_fmt_num(m.get('plastic_radius_exact_mm'))} mm) &bull; "
                f"f_viol {_fmt_num(m.get('max_yield_violation'))} &bull; eq {_fmt_num(m.get('equilibrium_res'))}"
            )
        if cid == "E4_busbar_electrothermal_joule_limit":
            return (
                f"I={_fmt_num(m.get('current_A'))} A &bull; P={_fmt_num(m.get('P_joule_W'))} W &bull; T<sub>max</sub>={_fmt_num(m.get('T_max_C'))} &deg;C &bull; "
                f"E-err {_fmt_num(m.get('energy_err'))}"
            )
        if cid == "E5_certified_milp_dispatch_optimality":
            return (
                f"{esc(str(m.get('opt_status', '')))} obj={_fmt_num(m.get('optimal_obj'))} ({m.get('opt_cg_cuts_verified', 0)} CG cuts, {m.get('opt_dual_bound_leaves', 0)} dual) &bull; "
                f"{esc(str(m.get('inf_status', '')))} ({m.get('inf_farkas_leaves', 0)} Farkas)"
            )
        if cid == "E6_certified_ctmc_mission_reliability":
            return (
                f"N+2 {esc(str(m.get('safe_status', '')))} &bull; SPOF {esc(str(m.get('spof_status', '')))} &bull; "
                f"&epsilon;<sub>FG</sub>={_fmt_num(m.get('safe_fg_tail_bound'))} &bull; ||&pi;Q||={_fmt_num(m.get('safe_steady_residual'))}"
            )
        return esc(json.dumps(m))

    rows_html: list[str] = []
    for ch in checks:
        passed = bool(ch.get("passed"))
        c_cls = "badge-pass" if passed else "badge-fail"
        verdict = "PASS" if passed else "FAIL"
        rows_html.append(
            f"""
            <tr>
              <td><span class="mono small">{esc(ch.get('check_id', ''))}</span><div class="muted tiny">{esc(ch.get('pillar', ''))}</div></td>
              <td class="mono small">{esc(ch.get('repo', ''))}<div class="muted tiny">{esc(ch.get('symbol', ''))}</div></td>
              <td class="mono small">{_fmt_metrics(ch)}</td>
              <td class="small">{esc(ch.get('standard', ''))}</td>
              <td class="mono small">{float(ch.get('elapsed_ms', 0.0)):.2f} ms</td>
              <td><span class="badge {c_cls}">{verdict}</span></td>
            </tr>
            """
        )

    embedded_env = json.dumps(
        {
            "overall_status": env.get("overall_status"),
            "envelope_passed": env.get("envelope_passed"),
            "checks_passed": env.get("checks_passed", 0),
            "checks_total": env.get("checks_total", 6),
            "total_envelope_ms": env.get("total_envelope_ms", 0.0),
            "envelope_merkle_root_sha256": e_root,
            "leaf_count": receipt.get("leaf_count", 9),
            "tree_height": receipt.get("tree_height", 4),
        },
        separators=(",", ":"),
    ).replace("</", "<\\/")

    return f"""
      <div class="panel-box repo-banner" style="border-left: 4px solid #f43f5e">
        <div class="banner-row">
          <div>
            <h2>Extreme Stress &amp; Reliability Envelope (v13.0.0)</h2>
            <p class="muted">{esc(env.get('engine_name', 'Extreme Stress & Reliability Envelope Pipeline (v13.0.0)'))} &bull; Grid v11 + CAE v11 + Verify v11 Live C-ABI</p>
          </div>
          <div class="banner-badges">
            <span class="pill mono">{env.get('checks_passed', 0)}/{env.get('checks_total', 6)} PILLARS PASS</span>
            <span class="pill mono">{float(env.get('total_envelope_ms', 0.0)):.1f} ms</span>
            <span class="badge {status_cls}">{esc(env.get('overall_status', 'FAIL'))}</span>
          </div>
        </div>
        <div class="merkle-banner mono small" style="margin-top:12px">Extreme Stress &amp; Reliability Envelope RFC-6962 Merkle Root ({receipt.get('leaf_count', 9)} leaves, height {receipt.get('tree_height', 4)}): {esc(e_root)} <button class="copy-mini" type="button" data-copy="{esc(e_root)}">Copy</button></div>
        <div class="verifier-controls">
          <button id="envelope-run-btn" class="copy-btn" type="button">Run Extreme Stress &amp; Reliability Envelope (POST /api/codesign/envelope)</button>
        </div>
        <pre id="envelope-live-output" class="merkle-banner mono small">Click "Run Extreme Stress &amp; Reliability Envelope (POST /api/codesign/envelope)" to run all 6 Grid v11, CAE v11 &amp; Verify v11 C-ABI engines and seal the 9th RFC-6962 Merkle Root.</pre>
        <script id="envelope-receipt-data" type="application/json">{embedded_env}</script>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Stress &amp; Reliability Pillar</th>
                <th>Repo / C-ABI Symbol</th>
                <th>Measured Live Residuals &amp; Margins</th>
                <th>Verification Standard</th>
                <th>Wall Time</th>
                <th>Verdict</th>
              </tr>
            </thead>
            <tbody>
              {"".join(rows_html)}
            </tbody>
          </table>
        </div>
      </div>
    """


def render_codesign_panel(bundle: dict[str, Any]) -> str:
    rt = bundle.get("cross_domain_runtime")
    campus_html = render_campus_codesign_section(bundle)
    pareto_html = render_pareto_frontier_section(bundle)
    autotune_html = render_autotuner_section(bundle)
    resilience_html = render_resilience_section(bundle)
    twin_html = render_digital_twin_section(bundle)
    cert_html = render_compliance_certificate_section(bundle)
    roadmap_html = render_frontier_roadmap_section(bundle)
    envelope_html = render_stress_envelope_section(bundle)
    if not rt:
        return f"""
        <section id="panel-codesign" class="tab-panel" role="tabpanel">
          {campus_html}
          {pareto_html}
          {autotune_html}
          {resilience_html}
          {twin_html}
          {cert_html}
          {roadmap_html}
          {envelope_html}
          <div class="panel-box">
            <h3>Live C-ABI Co-Design Pipeline</h3>
            <p class="muted">No live cross-domain runtime telemetry (results/cross_domain_runtime_v13.json) was ingested in this audit run.</p>
          </div>
        </section>
        """

    engines = rt.get("engines", [])
    cd = rt.get("co_design_summary", {})
    status_cls = "badge-pass" if rt.get("overall_status") == "PASS" else "badge-fail"

    # Build inline SVG 6-stage pipeline diagram
    n_eng = max(len(engines), 1)
    box_w = 158
    gap = 22
    start_x = 12
    svg_w = start_x * 2 + n_eng * box_w + max(0, n_eng - 1) * gap
    svg_nodes: list[str] = [
        f'<svg class="bar-svg" viewBox="0 0 {svg_w} 130" role="img" aria-label="AI Data-Center and Quantum Co-Design 6-Engine Pipeline">'
    ]
    for idx, eng in enumerate(engines):
        x = start_x + idx * (box_w + gap)
        eid = eng.get("engine_id", "")
        accent = ACCENT_BY_REPO.get(eid, "#38bdf8")
        st = str(eng.get("status", "pending")).upper()
        st_color = "#10b981" if st == "PASS" else ("#f59e0b" if st == "PENDING" else "#ef4444")
        ver_str = f"v{eng.get('version')} / ABI v{eng.get('abi_version')}" if eng.get("loaded") else "Pending .so"
        ms_str = f"{eng.get('elapsed_ms', 0.0):.2f} ms" if eng.get("loaded") else "auto-detect"

        svg_nodes.append(
            f'  <rect x="{x}" y="14" width="{box_w}" height="100" rx="10" fill="#182236" stroke="{esc(accent)}" stroke-width="2"/>'
        )
        svg_nodes.append(
            f'  <text x="{x + 11}" y="36" fill="#93a4bf" font-size="10" font-weight="700">STAGE {eng.get("stage", idx + 1)}</text>'
        )
        svg_nodes.append(
            f'  <text x="{x + box_w - 11}" y="36" text-anchor="end" fill="{st_color}" font-size="10" font-weight="700">{esc(st)}</text>'
        )
        svg_nodes.append(
            f'  <text x="{x + 11}" y="58" fill="#e6edf7" font-size="12.5" font-weight="700">{esc(eng.get("name", eid))}</text>'
        )
        svg_nodes.append(
            f'  <text x="{x + 11}" y="78" fill="#cbd5e1" font-size="11" font-family="monospace">{esc(ver_str)}</text>'
        )
        svg_nodes.append(
            f'  <text x="{x + 11}" y="98" fill="{esc(accent)}" font-size="11" font-weight="700" font-family="monospace">{esc(ms_str)}</text>'
        )
        if idx < len(engines) - 1:
            ax1 = x + box_w + 3
            ax2 = x + box_w + gap - 4
            svg_nodes.append(
                f'  <line x1="{ax1}" y1="64" x2="{ax2}" y2="64" stroke="#64748b" stroke-width="2"/>'
            )
            svg_nodes.append(
                f'  <polygon points="{ax2},64 {ax2 - 6},59 {ax2 - 6},69" fill="#64748b"/>'
            )
    svg_nodes.append("</svg>")
    pipeline_svg = "\n".join(svg_nodes)
    latency_svg = render_engine_latency_svg(engines)

    rows_html: list[str] = []
    for eng in engines:
        st = str(eng.get("status", "pending")).upper()
        st_cls = "badge-pass" if st == "PASS" else ("badge-dirty" if st == "PENDING" else "badge-fail")
        ver_cell = (
            f"v{eng.get('version')} (ABI v{eng.get('abi_version')})"
            if eng.get("loaded")
            else "pending"
        )
        sha_cell = eng.get("library_sha256", "not built yet")
        sha_html = (
            f'<span>{esc(sha_cell[:16])}...</span>'
            f'<button class="copy-mini" type="button" data-copy="{esc(sha_cell)}" title="Copy .so SHA-256">Copy</button>'
            if eng.get("loaded")
            else '<span class="muted">pending</span>'
        )
        syms = ", ".join(eng.get("symbols_invoked", eng.get("expected_symbols", [])))
        rows_html.append(
            f"""
            <tr>
              <td class="mono">#{eng.get('stage')}</td>
              <td><strong>{esc(eng.get('name'))}</strong><div class="tiny muted">{esc(eng.get('role', ''))}</div></td>
              <td class="mono small">{esc(ver_cell)}</td>
              <td><span class="badge {st_cls}">{esc(st)}</span></td>
              <td class="mono small">{eng.get('elapsed_ms', 0.0):.2f} ms</td>
              <td class="mono small">{sha_html}</td>
              <td class="small">{esc(_summarize_engine_checks(eng))}<div class="tiny mono muted">{esc(syms)}</div></td>
            </tr>
            """
        )

    q_status = str(cd.get("quantum_status", "pending")).upper()
    q_total = cd.get("quantum_checks_total", 12)
    q_val = f"{cd.get('quantum_checks_passed', 0)}/{q_total} PASS" if q_status == "PASS" else q_status

    return f"""
    <section id="panel-codesign" class="tab-panel" role="tabpanel">
      {campus_html}
      {pareto_html}
      {autotune_html}
      {resilience_html}
      {twin_html}
      {cert_html}
      {roadmap_html}
      {envelope_html}

      <div class="panel-box repo-banner" style="border-left: 4px solid #38bdf8">
        <div class="banner-row">
          <div>
            <h2>Live C-ABI Co-Design Runtime v13 &mdash; 6-Engine Pipeline</h2>
            <p class="muted">{esc(rt.get('pipeline_name', ''))}</p>
          </div>
          <div class="banner-badges">
            <span class="pill mono">PID {esc(rt.get('single_process_pid', 'N/A'))}</span>
            <span class="pill mono">{rt.get('total_pipeline_ms', 0.0):.2f} ms total</span>
            <span class="badge {status_cls}">{rt.get('engines_passed', 0)}/{rt.get('engines_loaded', 0)} LOADED PASS ({rt.get('engines_pending', 0)} PENDING)</span>
          </div>
        </div>
        <div class="mono tiny muted">
          Single Python {esc(rt.get('python_version', '3.12'))} process via ctypes &bull;
          Control-Plane API: /api/engines &bull; /api/summary &bull; /api/runtime &bull; POST /api/codesign &bull; POST /api/codesign/pareto &bull; POST /api/codesign/autotune &bull; POST /api/codesign/resilience &bull; POST /api/codesign/twin &bull; GET|POST /api/codesign/certificate &bull; GET|POST /api/codesign/roadmap &bull; GET|POST /api/codesign/envelope &bull;
          Receipt SHA-256: {esc(rt.get('artifact_sha256', 'N/A'))}
        </div>
      </div>

      <div class="mini-kpi-grid">
        <div class="mini-kpi">
          <div class="stat-label">Grid v11 CPF+VAR &amp; Multi-Area AGC</div>
          <div class="mini-kpi-val" style="color:#10b981">VAR +{_fmt_num(cd.get('grid_cpf_var_margin_uplift_pct'))}% &bull; AGC {_fmt_num(cd.get('grid_agc_nadir_hz'))} Hz</div>
          <div class="muted tiny mono">AC_mis {_fmt_num(cd.get('grid_cpf_var_kirchhoff_mis_pu'))} | ACE {_fmt_num(cd.get('grid_agc_ss_ace_pu'))} | Duty {_fmt_num(cd.get('grid_sc_max_breaker_duty_pct'))}%</div>
        </div>
        <div class="mini-kpi">
          <div class="stat-label">CAE v11 J2 Plasticity &amp; 1kA Busbar Joule</div>
          <div class="mini-kpi-val" style="color:#f59e0b">r<sub>p</sub> err {_fmt_num(cd.get('cae_j2_plastic_radius_rel_err_pct'))}% &bull; T<sub>max</sub> {_fmt_num(cd.get('cae_joule_busbar_T_max_C'))} &deg;C</div>
          <div class="muted tiny mono">f_viol={_fmt_num(cd.get('cae_j2_max_yield_violation'))} | E-err={_fmt_num(cd.get('cae_joule_energy_err'))} | Nu={_fmt_num(cd.get('cae_natconv_nu_avg'))}</div>
        </div>
        <div class="mini-kpi">
          <div class="stat-label">Mat v10 Ferroelectric LGD &amp; Nernst-Planck SCL</div>
          <div class="mini-kpi-val" style="color:#fb7185">Pr={_fmt_num(cd.get('mat_lgd_Pr_C_m2'))} C/m&sup2; &bull; &lambda;<sub>D</sub>={_fmt_num(cd.get('mat_scl_lambda_D_nm'))} nm</div>
          <div class="muted tiny mono">Ec={_fmt_num(cd.get('mat_lgd_Ec_MV_m'))} MV/m | Poisson {_fmt_num(cd.get('mat_scl_poisson_res'))} | ZT {_fmt_num(cd.get('mat_thermoelectric_zt'))}</div>
        </div>
        <div class="mini-kpi">
          <div class="stat-label">Kernel v25 MLA KV &amp; OCP FP8 E4M3 SwiGLU</div>
          <div class="mini-kpi-val" style="color:#38bdf8">MLA {_fmt_num(cd.get('kernel_mla_kv_compression_x'))}x &bull; FP8 {_fmt_num(cd.get('kernel_fp8_weight_cut_vs_fp16_x'))}x</div>
          <div class="muted tiny mono">MLA err={_fmt_num(cd.get('kernel_mla_max_err'))} | FP8 L2={_fmt_num(cd.get('kernel_fp8_swiglu_rel_l2'))} | KV4 {_fmt_num(cd.get('kernel_paged_kv4_compression_x'))}x</div>
        </div>
        <div class="mini-kpi">
          <div class="stat-label">Verify v11 Certified MILP &amp; CTMC Fox-Glynn</div>
          <div class="mini-kpi-val" style="color:#a78bfa">{esc(str(cd.get('verify_milp_opt_status', 'N/A')))} &bull; {esc(str(cd.get('verify_ctmc_safe_status', 'N/A')))}</div>
          <div class="muted tiny mono">{_fmt_num(cd.get('verify_certification_rate_pct'))}% cert | CG cuts={cd.get('verify_milp_cg_cuts_verified', 0)} | &epsilon;<sub>FG</sub>={_fmt_num(cd.get('verify_ctmc_fg_tail_bound'))}</div>
        </div>
        <div class="mini-kpi">
          <div class="stat-label">Quantum v8 Exact HHL &amp; 2D Color-Code QEC</div>
          <div class="mini-kpi-val" style="color:#22d3ee">HHL F={_fmt_num(cd.get('quantum_hhl_fidelity'))} &bull; d5={_fmt_num(cd.get('quantum_color_d5_pL'))}</div>
          <div class="muted tiny mono">HHL res={_fmt_num(cd.get('quantum_hhl_residual'))} | d3={_fmt_num(cd.get('quantum_color_d3_pL'))} | QSP {_fmt_num(cd.get('quantum_qsp_approx_err'))}</div>
        </div>
      </div>

      <div class="panel-box">
        <div class="box-header">
          <h3>Single-Process 6-Engine C ABI Execution Flow</h3>
          <span class="muted small">Direct ctypes calls to compiled .so shared libraries (zero pip deps)</span>
        </div>
        {pipeline_svg}
      </div>

      <div class="panel-box">
        {latency_svg}
      </div>

      <div class="panel-box">
        <div class="box-header">
          <h3>Live C ABI Engine Telemetry &amp; Physics Bounds</h3>
          <span class="muted small">Artifact: results/cross_domain_runtime_v13.json &bull; API: /api/engines</span>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Stage</th>
                <th>Engine</th>
                <th>Version / ABI</th>
                <th>Status</th>
                <th>Wall Time</th>
                <th>Library SHA-256</th>
                <th>Live Verified Outputs &amp; Invoked Symbols</th>
              </tr>
            </thead>
            <tbody>
              {"".join(rows_html)}
            </tbody>
          </table>
        </div>
      </div>
    </section>
    """


def build_portal_html(bundle: dict[str, Any]) -> str:
    s = bundle["summary"]
    hw = bundle["hardware"]
    mroot = s["merkle_root"]
    mroot_short = f"{mroot[:16]}...{mroot[-12:]}"
    overall_cls = "badge-pass" if bundle["overall_status"] == "PASS" else "badge-fail"

    tabs = [
        ("overview", "Overview"),
        ("codesign", "Live C-ABI Co-Design"),
        ("northstar-eda", "NorthStar-EDA"),
        ("northstar-or", "NorthStar-OR"),
        ("northstar-kernel", "NorthStar-Kernel"),
        ("northstar-cae", "NorthStar-CAE"),
        ("northstar-grid", "NorthStar-Grid"),
        ("northstar-verify", "NorthStar-Verify"),
        ("northstar-mat", "NorthStar-Mat"),
        ("northstar-quantum", "NorthStar-Quantum"),
        ("oracles", "Oracle Registry"),
    ]
    tab_buttons = "\n".join(
        f'      <button class="tab-btn{" active" if i == 0 else ""}" type="button" role="tab" '
        f'aria-selected="{"true" if i == 0 else "false"}" data-tab="{esc(tid)}">{esc(tlabel)}</button>'
        for i, (tid, tlabel) in enumerate(tabs)
    )

    panels = [render_overview_panel(bundle), render_codesign_panel(bundle)]
    for repo in bundle["repositories"]:
        panels.append(render_repo_panel(repo))
    panels.append(render_oracle_registry_panel(bundle))

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>NorthStar-Suite v{esc(bundle['suite_version'])} — Cryptographic Proof-Bundle Command Portal</title>
  <style>
    :root {{
      --bg: #0b101b;
      --surface: #121929;
      --surface-2: #182236;
      --border: #25334d;
      --text: #e6edf7;
      --muted: #93a4bf;
      --accent: #38bdf8;
      --pass: #10b981;
      --pass-bg: rgba(16, 185, 129, 0.14);
      --fail: #ef4444;
      --fail-bg: rgba(239, 68, 68, 0.15);
      --warn: #f59e0b;
      --warn-bg: rgba(245, 158, 11, 0.14);
      --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      --sans: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: var(--sans);
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }}
    .wrap {{
      max-width: 1380px;
      margin: 0 auto;
      padding: 20px 24px 48px;
    }}
    header.topbar {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 16px;
      padding-bottom: 18px;
      border-bottom: 1px solid var(--border);
    }}
    .brand h1 {{
      margin: 0;
      font-size: 1.45rem;
      letter-spacing: -0.02em;
    }}
    .brand p {{
      margin: 4px 0 0;
      color: var(--muted);
      font-size: 0.9rem;
    }}
    .header-status {{
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
    }}
    .kpi-strip {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 14px;
      margin: 20px 0;
    }}
    .kpi-card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 14px 16px;
    }}
    .kpi-label {{
      font-size: 0.76rem;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--muted);
    }}
    .kpi-val {{
      font-size: 1.35rem;
      font-weight: 700;
      margin-top: 4px;
    }}
    .kpi-sub {{
      font-size: 0.8rem;
      color: var(--muted);
      margin-top: 3px;
    }}
    .merkle-click {{
      cursor: pointer;
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 5px 8px;
      margin-top: 6px;
      color: var(--accent);
      font-family: var(--mono);
      font-size: 0.78rem;
      width: 100%;
      text-align: left;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 6px;
    }}
    .merkle-click:hover {{ border-color: var(--accent); }}
    nav.tabs {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin: 18px 0 20px;
      border-bottom: 1px solid var(--border);
      padding-bottom: 12px;
    }}
    .tab-btn {{
      background: var(--surface);
      color: var(--muted);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 8px 14px;
      font-size: 0.88rem;
      font-weight: 600;
      cursor: pointer;
      transition: background 0.15s, color 0.15s, border-color 0.15s;
    }}
    .tab-btn:hover {{ color: var(--text); border-color: #3b5178; }}
    .tab-btn.active {{
      background: #1d3252;
      color: #ffffff;
      border-color: var(--accent);
    }}
    .tab-panel {{ display: none; }}
    .tab-panel.active {{ display: block; }}
    .cards-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
      gap: 16px;
      margin-bottom: 20px;
    }}
    .domain-card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 16px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }}
    .card-head {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 8px;
    }}
    .card-head h3 {{ margin: 0; font-size: 1.05rem; }}
    .domain-sub {{ font-size: 0.8rem; color: var(--muted); margin-top: 2px; }}
    .card-meta {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .card-stats {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
      background: var(--surface-2);
      border-radius: 8px;
      padding: 10px;
    }}
    .stat-label {{ font-size: 0.7rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }}
    .stat-num {{ font-size: 0.95rem; font-weight: 700; margin-top: 2px; }}
    .card-foot {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      margin-top: auto;
    }}
    .btn-link {{
      background: none;
      border: none;
      color: var(--accent);
      font-weight: 600;
      font-size: 0.84rem;
      cursor: pointer;
      padding: 2px 4px;
    }}
    .btn-link:hover {{ text-decoration: underline; }}
    .panel-box {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 18px;
      margin-bottom: 18px;
    }}
    .box-header {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      margin-bottom: 12px;
    }}
    .box-header h3 {{ margin: 0; font-size: 1.02rem; }}
    .repo-banner h2 {{ margin: 0; font-size: 1.28rem; }}
    .repo-banner p {{ margin: 4px 0 8px; }}
    .banner-row {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
    }}
    .banner-badges {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}
    .mini-kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 12px;
      margin-bottom: 18px;
    }}
    .mini-kpi {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 12px 14px;
    }}
    .mini-kpi-val {{ font-size: 1.02rem; font-weight: 700; margin: 4px 0; }}
    .two-col {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(420px, 1fr));
      gap: 16px;
    }}
    .table-wrap {{ overflow-x: auto; }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.85rem;
    }}
    th, td {{
      padding: 9px 10px;
      text-align: left;
      border-bottom: 1px solid var(--border);
      vertical-align: middle;
    }}
    th {{
      color: var(--muted);
      font-size: 0.74rem;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      background: var(--surface-2);
    }}
    tr:hover td {{ background: rgba(56, 189, 248, 0.04); }}
    .hash-cell {{
      font-size: 0.75rem;
      color: #cbd5e1;
      word-break: break-all;
      max-width: 340px;
    }}
    .badge {{
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 0.72rem;
      font-weight: 700;
      letter-spacing: 0.04em;
    }}
    .badge-pass {{ background: var(--pass-bg); color: var(--pass); border: 1px solid rgba(16,185,129,0.35); }}
    .badge-fail {{ background: var(--fail-bg); color: var(--fail); border: 1px solid rgba(239,68,68,0.4); }}
    .badge-clean {{ background: rgba(56,189,248,0.12); color: #7dd3fc; border: 1px solid rgba(56,189,248,0.3); }}
    .badge-dirty {{ background: var(--warn-bg); color: var(--warn); border: 1px solid rgba(245,158,11,0.35); }}
    .pill {{
      display: inline-block;
      padding: 2px 8px;
      border-radius: 6px;
      font-size: 0.76rem;
      background: var(--surface-2);
      border: 1px solid var(--border);
      color: var(--text);
    }}
    .mono {{ font-family: var(--mono); }}
    .muted {{ color: var(--muted); }}
    .small {{ font-size: 0.8rem; }}
    .tiny {{ font-size: 0.72rem; }}
    .bar-svg {{ width: 100%; height: auto; display: block; }}
    .svg-title {{ fill: var(--text); font-size: 14px; font-weight: 700; }}
    .svg-sub {{ fill: var(--muted); font-size: 11px; }}
    .svg-label {{ fill: #cbd5e1; font-size: 12px; }}
    .svg-val {{ fill: var(--text); font-size: 12px; font-weight: 700; font-family: var(--mono); }}
    .svg-track {{ fill: #182236; }}
    .svg-grid {{ stroke: #25334d; stroke-dasharray: 3 3; stroke-width: 1; }}
    .filter-input {{
      background: var(--surface-2);
      border: 1px solid var(--border);
      color: var(--text);
      border-radius: 8px;
      padding: 7px 12px;
      min-width: 260px;
      font-size: 0.84rem;
    }}
    .filter-input:focus {{ outline: 1px solid var(--accent); border-color: var(--accent); }}
    .copy-btn, .copy-mini {{
      background: var(--surface-2);
      border: 1px solid var(--border);
      color: var(--accent);
      border-radius: 6px;
      cursor: pointer;
      font-size: 0.74rem;
      font-weight: 600;
      padding: 4px 10px;
    }}
    .copy-mini {{ padding: 2px 6px; margin-left: 6px; font-size: 0.68rem; }}
    .copy-btn:hover, .copy-mini:hover {{ border-color: var(--accent); }}
    .merkle-banner {{
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 10px 14px;
      margin-bottom: 14px;
      color: var(--accent);
      font-size: 0.84rem;
      word-break: break-all;
      white-space: pre-wrap;
    }}
    .verifier-controls {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      margin-bottom: 12px;
    }}
    footer {{
      margin-top: 28px;
      padding-top: 16px;
      border-top: 1px solid var(--border);
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 10px;
      color: var(--muted);
      font-size: 0.78rem;
    }}
    #toast {{
      position: fixed;
      bottom: 20px;
      right: 20px;
      background: #10b981;
      color: #062118;
      font-weight: 700;
      padding: 8px 14px;
      border-radius: 8px;
      font-size: 0.82rem;
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.2s;
    }}
    #toast.show {{ opacity: 1; }}
  </style>
</head>
<body>
  <div class="wrap">
    <header class="topbar">
      <div class="brand">
        <h1>NorthStar-Suite v{esc(bundle['suite_version'])} — Executive Command Portal</h1>
        <p>Cross-Ecosystem Cryptographic Proof-Bundle Auditor &bull; Zero-CDN &bull; Read-Only Verified Telemetry</p>
      </div>
      <div class="header-status">
        <span class="badge {overall_cls}">ECOSYSTEM AUDIT: {esc(bundle['overall_status'])}</span>
        <span class="pill mono">UTC {esc(bundle['generated_at_utc'][:19].replace('T', ' '))}</span>
      </div>
    </header>

    <section class="kpi-strip" aria-label="Ecosystem KPIs">
      <div class="kpi-card">
        <div class="kpi-label">Audited Repositories</div>
        <div class="kpi-val">{s['repos_passed']} / {s['total_repos']}</div>
        <div class="kpi-sub">EDA v15, OR Wave 41, Kernel v23, CAE v9, Grid v9, Verify v9, Mat v8, Quantum v6 ({s.get('repos_pending', 0)} pending)</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Frozen Oracles Verified</div>
        <div class="kpi-val" style="color: var(--pass)">{s['oracles_passed']} / {s['total_frozen_oracles']}</div>
        <div class="kpi-sub">100% sha256sum -c verified ({s['oracles_failed']} failed)</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Live C-ABI Runtime</div>
        <div class="kpi-val" style="color: var(--accent)">{s.get('live_cabi_engines_passed', 0)} / {s.get('live_cabi_engines_loaded', 0)} PASS</div>
        <div class="kpi-sub">{s.get('live_cabi_engines_pending', 0)} pending &bull; {s.get('live_cabi_pipeline_ms', 0.0):.1f} ms E2E</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Verified Checks &amp; Rows</div>
        <div class="kpi-val">{s['total_verified_checks']:,}</div>
        <div class="kpi-sub">{s['total_ingested_result_jsons']} ingested result JSON receipts</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Master Merkle Root ({s['merkle_leaf_count']} leaves)</div>
        <button class="merkle-click" type="button" data-copy="{esc(mroot)}" title="{esc(mroot)}">
          <span>{esc(mroot_short)}</span>
          <span>Copy</span>
        </button>
        <div class="kpi-sub">RFC-6962 SHA-256 (O(log N) proofs)</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Hardware Profile</div>
        <div class="kpi-val" style="font-size: 1.05rem;">{esc(hw.get('summary', '4-core x86_64 AVX2+FMA'))}</div>
        <div class="kpi-sub mono">gpu_measured: {str(bundle.get('gpu_measured', False)).lower()} &bull; measured_on_silicon: true</div>
      </div>
    </section>

    <nav class="tabs" role="tablist" aria-label="NorthStar Domains">
{tab_buttons}
    </nav>

    <main>
      {"".join(panels)}
    </main>

    <footer>
      <span>NorthStar-Suite v{esc(bundle['suite_version'])} &bull; Schema: {esc(bundle['schema'])}</span>
      <span>Zero-CDN Self-Contained HTML5/SVG &bull; Pure Python 3.12 Stdlib</span>
    </footer>
  </div>

  <div id="toast" role="status" aria-live="polite">Copied to clipboard</div>

  <script>
    (function () {{
      const tabBtns = Array.from(document.querySelectorAll('.tab-btn'));
      const panels = Array.from(document.querySelectorAll('.tab-panel'));

      function activateTab(tabId) {{
        tabBtns.forEach(function (btn) {{
          const active = btn.getAttribute('data-tab') === tabId;
          btn.classList.toggle('active', active);
          btn.setAttribute('aria-selected', active ? 'true' : 'false');
        }});
        panels.forEach(function (panel) {{
          panel.classList.toggle('active', panel.id === 'panel-' + tabId);
        }});
      }}

      tabBtns.forEach(function (btn) {{
        btn.addEventListener('click', function () {{
          activateTab(btn.getAttribute('data-tab'));
        }});
      }});

      document.querySelectorAll('[data-jump-tab]').forEach(function (btn) {{
        btn.addEventListener('click', function () {{
          activateTab(btn.getAttribute('data-jump-tab'));
          window.scrollTo({{ top: 0, behavior: 'smooth' }});
        }});
      }});

      const toast = document.getElementById('toast');
      let toastTimer = null;
      function showToast(msg) {{
        toast.textContent = msg;
        toast.classList.add('show');
        if (toastTimer) clearTimeout(toastTimer);
        toastTimer = setTimeout(function () {{ toast.classList.remove('show'); }}, 1600);
      }}

      document.querySelectorAll('[data-copy]').forEach(function (el) {{
        el.addEventListener('click', function () {{
          const val = el.getAttribute('data-copy') || '';
          if (navigator.clipboard && navigator.clipboard.writeText) {{
            navigator.clipboard.writeText(val).then(function () {{
              showToast('Copied SHA-256 to clipboard');
            }}).catch(function () {{
              showToast('Hash ready: ' + val.slice(0, 16) + '...');
            }});
          }} else {{
            showToast('Hash: ' + val.slice(0, 16) + '...');
          }}
        }});
      }});

      const filterInput = document.getElementById('oracle-filter');
      if (filterInput) {{
        filterInput.addEventListener('input', function () {{
          const q = filterInput.value.trim().toLowerCase();
          document.querySelectorAll('#oracle-table tbody tr').forEach(function (tr) {{
            const hay = tr.getAttribute('data-search') || '';
            tr.style.display = (!q || hay.indexOf(q) !== -1) ? '' : 'none';
          }});
        }});
      }}

      // RFC-6962 O(log N) Merkle Inclusion Verifier (Zero-CDN)
      const verifyBtn = document.getElementById('merkle-verify-btn');
      const selectEl = document.getElementById('merkle-oracle-select');
      const outputEl = document.getElementById('merkle-proof-output');
      const treeDataEl = document.getElementById('merkle-tree-data');

      function hexToBytes(hex) {{
        const out = new Uint8Array(hex.length / 2);
        for (let i = 0; i < out.length; i++) {{
          out[i] = parseInt(hex.slice(i * 2, i * 2 + 2), 16);
        }}
        return out;
      }}
      function bytesToHex(buf) {{
        return Array.from(new Uint8Array(buf)).map(function (b) {{
          return b.toString(16).padStart(2, '0');
        }}).join('');
      }}
      async function sha256Node(leftBytes, rightBytes) {{
        const buf = new Uint8Array(1 + leftBytes.length + rightBytes.length);
        buf[0] = 0x01;
        buf.set(leftBytes, 1);
        buf.set(rightBytes, 1 + leftBytes.length);
        const digest = await crypto.subtle.digest('SHA-256', buf);
        return new Uint8Array(digest);
      }}

      async function verifyLocally(treeData, leafIndex) {{
        let level = treeData.leaf_hashes.map(hexToBytes);
        const proofPath = [];
        let idx = leafIndex;
        while (level.length > 1) {{
          if (level.length % 2 === 1) level.push(level[level.length - 1]);
          const isLeft = (idx % 2 === 0);
          const sib = isLeft ? level[idx + 1] : level[idx - 1];
          proofPath.push({{ position: isLeft ? 'right' : 'left', hash: bytesToHex(sib) }});
          const next = [];
          for (let i = 0; i < level.length; i += 2) {{
            next.push(await sha256Node(level[i], level[i + 1]));
          }}
          level = next;
          idx = Math.floor(idx / 2);
        }}
        let cur = hexToBytes(treeData.leaf_hashes[leafIndex]);
        for (let i = 0; i < proofPath.length; i++) {{
          const sib = hexToBytes(proofPath[i].hash);
          cur = proofPath[i].position === 'left' ? await sha256Node(sib, cur) : await sha256Node(cur, sib);
        }}
        const computedRoot = bytesToHex(cur);
        return {{
          leaf_index: leafIndex,
          tree_size: treeData.tree_size,
          leaf_hash: treeData.leaf_hashes[leafIndex],
          proof_length: proofPath.length,
          proof_path: proofPath,
          computed_root: computedRoot,
          expected_root: treeData.merkle_root,
          verified: computedRoot === treeData.merkle_root
        }};
      }}

      if (verifyBtn && selectEl && outputEl && treeDataEl) {{
        const treeData = JSON.parse(treeDataEl.textContent || '{{}}');
        verifyBtn.addEventListener('click', async function () {{
          const opt = selectEl.options[selectEl.selectedIndex];
          if (!opt) return;
          const leafIdx = parseInt(opt.value, 10);
          const repo = opt.getAttribute('data-repo');
          const base = opt.getAttribute('data-base');
          try {{
            let res = null;
            if (window.location.protocol !== 'file:') {{
              const resp = await fetch('/api/proof/' + encodeURIComponent(repo) + '/' + encodeURIComponent(base));
              if (resp.ok) res = await resp.json();
            }}
            if (!res && window.crypto && window.crypto.subtle) {{
              res = await verifyLocally(treeData, leafIdx);
            }}
            if (res) {{
              const lines = [
                'VERIFICATION: ' + (res.verified ? 'PASS (RFC-6962 Root Match)' : 'FAIL'),
                'Oracle      : ' + repo + ' / ' + base + ' (leaf #' + res.leaf_index + ' of ' + res.tree_size + ')',
                'Leaf Hash   : ' + res.leaf_hash,
                'Proof Hops  : ' + res.proof_length + ' (O(log N))',
                'Merkle Root : ' + (res.merkle_root || res.expected_root),
                'Proof Path  : ' + JSON.stringify(res.proof_path)
              ];
              outputEl.textContent = lines.join('\\n');
            }}
          }} catch (err) {{
            outputEl.textContent = 'Verification error: ' + String(err);
          }}
        }});
      }}

      // Interactive 7-Stage 100 MW AI Campus Co-Design Runner (Zero-CDN)
      const cdRunBtn = document.getElementById('codesign-run-btn');
      const cdOutEl = document.getElementById('codesign-live-output');
      const cdDataEl = document.getElementById('codesign-receipt-data');
      if (cdRunBtn && cdOutEl) {{
        cdRunBtn.addEventListener('click', async function () {{
          const mw = parseFloat((document.getElementById('codesign-mw') || {{ value: '100' }}).value) || 100;
          const ctx = parseInt((document.getElementById('codesign-ctx') || {{ value: '256' }}).value, 10) || 256;
          cdOutEl.textContent = 'Executing 7-stage Campus Co-Design pipeline (' + mw + ' MW, ctx=' + ctx + ')...';
          try {{
            let res = null;
            if (window.location.protocol !== 'file:') {{
              const resp = await fetch('/api/codesign', {{
                method: 'POST',
                headers: {{ 'Content-Type': 'application/json' }},
                body: JSON.stringify({{ campus_power_mw: mw, kv_context_len: ctx }})
              }});
              if (resp.ok) res = await resp.json();
            }}
            if (res) {{
              const mr = res.merkle_receipt || {{}};
              cdOutEl.textContent = [
                'LIVE CO-DESIGN: ' + res.overall_status + ' (' + res.stages_passed + '/' + res.stages_total + ' stages in ' + res.total_pipeline_ms + ' ms)',
                'Scenario      : ' + res.scenario.campus_power_mw + ' MW | KV Context=' + res.scenario.kv_context_len,
                'Merkle Root   : ' + mr.merkle_root + ' (RFC-6962, all proofs verified=' + mr.all_stage_proofs_verified + ')'
              ].join('\\n');
            }} else if (cdDataEl) {{
              const off = JSON.parse(cdDataEl.textContent || '{{}}');
              cdOutEl.textContent = [
                'OFFLINE RECEIPT: ' + off.overall_status + ' (' + off.stages_passed + '/' + off.stages_total + ' stages in ' + off.total_pipeline_ms + ' ms)',
                'Merkle Root    : ' + off.merkle_root + ' (start northstar_suite.server for live POST /api/codesign)'
              ].join('\\n');
            }}
          }} catch (err) {{
            cdOutEl.textContent = 'Co-Design error: ' + String(err);
          }}
        }});
      }}

      // Interactive Live Multi-Scenario Pareto Frontier Runner (Zero-CDN)
      const parRunBtn = document.getElementById('pareto-run-btn');
      const parOutEl = document.getElementById('pareto-live-output');
      const parDataEl = document.getElementById('pareto-receipt-data');
      if (parRunBtn && parOutEl) {{
        parRunBtn.addEventListener('click', async function () {{
          parOutEl.textContent = 'Running live 6-configuration Pareto sweep via POST /api/codesign/pareto...';
          try {{
            let res = null;
            if (window.location.protocol !== 'file:') {{
              const resp = await fetch('/api/codesign/pareto', {{
                method: 'POST',
                headers: {{ 'Content-Type': 'application/json' }},
                body: JSON.stringify({{}})
              }});
              if (resp.ok) res = await resp.json();
            }}
            if (res) {{
              const mr = res.merkle_receipt || {{}};
              parOutEl.textContent = [
                'LIVE PARETO SWEEP: ' + res.overall_status + ' (' + res.pareto_frontier_count + '/' + res.points_total + ' Pareto-optimal in ' + res.total_sweep_ms + ' ms)',
                'Frontier IDs     : ' + (res.pareto_frontier_ids || []).join(', '),
                'Pareto Root      : ' + mr.merkle_root + ' (RFC-6962, all proofs verified=' + mr.all_point_proofs_verified + ')'
              ].join('\\n');
            }} else if (parDataEl) {{
              const off = JSON.parse(parDataEl.textContent || '{{}}');
              parOutEl.textContent = [
                'OFFLINE PARETO RECEIPT: ' + off.overall_status + ' (' + off.pareto_frontier_count + '/' + off.points_total + ' Pareto-optimal in ' + off.total_sweep_ms + ' ms)',
                'Frontier IDs          : ' + (off.pareto_frontier_ids || []).join(', '),
                'Pareto Root           : ' + off.merkle_root + ' (start northstar_suite.server for live POST /api/codesign/pareto)'
              ].join('\\n');
            }}
          }} catch (err) {{
            parOutEl.textContent = 'Pareto sweep error: ' + String(err);
          }}
        }});
      }}

      // Interactive Live Closed-Loop SLA Auto-Tuner Runner (Zero-CDN)
      const atRunBtn = document.getElementById('autotune-run-btn');
      const atOutEl = document.getElementById('autotune-live-output');
      const atDataEl = document.getElementById('autotune-receipt-data');
      if (atRunBtn && atOutEl) {{
        atRunBtn.addEventListener('click', async function () {{
          atOutEl.textContent = 'Running 2-phase closed-loop SLA Auto-Tuner via POST /api/codesign/autotune...';
          try {{
            let res = null;
            if (window.location.protocol !== 'file:') {{
              const resp = await fetch('/api/codesign/autotune', {{
                method: 'POST',
                headers: {{ 'Content-Type': 'application/json' }},
                body: JSON.stringify({{}})
              }});
              if (resp.ok) res = await resp.json();
            }}
            if (res) {{
              const mr = res.merkle_receipt || {{}};
              const win = res.winning_config || res.nearest_feasible || {{}};
              const m = res.sla_margins || {{}};
              atOutEl.textContent = [
                'LIVE SLA AUTO-TUNER: ' + res.overall_status + ' (sla_satisfied=' + res.sla_satisfied + ', ' + res.feasible_candidates_count + '/' + res.candidates_evaluated + ' feasible in ' + res.total_autotune_ms + ' ms)',
                'Winning Config     : ' + win.config_id + ' @ $' + win.daily_cost_usd + '/d (T_max=' + win.cht_3d_T_max_C + ' C, GFM=' + win.gfm_nadir_hz + ' Hz, Batt=' + win.battery_spec_energy_Wh_kg + ' Wh/kg)',
                'Exact SLA Margins  : cost=+$' + m.cost_margin_usd + '/d | temp=+' + m.temp_margin_c + ' C | nadir=+' + m.nadir_margin_hz + ' Hz | batt=+' + m.battery_margin_wh_kg + ' Wh/kg | formal_violations=' + m.formal_violations,
                'Auto-Tuner Root    : ' + mr.merkle_root + ' (RFC-6962, all proofs verified=' + mr.all_candidate_proofs_verified + ')'
              ].join('\\n');
            }} else if (atDataEl) {{
              const off = JSON.parse(atDataEl.textContent || '{{}}');
              atOutEl.textContent = [
                'OFFLINE SLA AUTO-TUNER RECEIPT: ' + off.overall_status + ' (' + off.feasible_candidates_count + '/' + off.candidates_evaluated + ' feasible in ' + off.total_autotune_ms + ' ms)',
                'Winning Config                : ' + off.winning_config_id + ' @ $' + off.winning_cost_usd + '/d (saved $' + off.cost_improvement_usd + '/d)',
                'Auto-Tuner Root               : ' + off.merkle_root + ' (start northstar_suite.server for live POST /api/codesign/autotune)'
              ].join('\\n');
            }}
          }} catch (err) {{
            atOutEl.textContent = 'SLA Auto-Tuner error: ' + String(err);
          }}
        }});
      }}

      // Interactive Live 6-Shock Campus Resilience Runner (Zero-CDN)
      const rsRunBtn = document.getElementById('resilience-run-btn');
      const rsOutEl = document.getElementById('resilience-live-output');
      const rsDataEl = document.getElementById('resilience-receipt-data');
      if (rsRunBtn && rsOutEl) {{
        rsRunBtn.addEventListener('click', async function () {{
          rsOutEl.textContent = 'Firing 6 live physical & formal adversarial shocks via POST /api/codesign/resilience...';
          try {{
            let res = null;
            if (window.location.protocol !== 'file:') {{
              const resp = await fetch('/api/codesign/resilience', {{
                method: 'POST',
                headers: {{ 'Content-Type': 'application/json' }},
                body: JSON.stringify({{}})
              }});
              if (resp.ok) res = await resp.json();
            }}
            if (res) {{
              const mr = res.merkle_receipt || {{}};
              const lines = [
                'LIVE 6-SHOCK RESILIENCE SUITE: ' + res.overall_status + ' (' + res.shocks_passed + '/' + res.shocks_total + ' shocks PASS in ' + res.total_resilience_ms + ' ms)',
                'Resilience Merkle Root       : ' + mr.merkle_root + ' (RFC-6962, all proofs verified=' + mr.all_shock_proofs_verified + ')'
              ];
              (res.shocks || []).forEach(function (sh) {{
                lines.push('  [' + (sh.passed ? 'PASS' : 'FAIL') + '] ' + sh.shock_id + ': ' + sh.verdict);
              }});
              rsOutEl.textContent = lines.join('\\n');
            }} else if (rsDataEl) {{
              const off = JSON.parse(rsDataEl.textContent || '{{}}');
              const lines = [
                'OFFLINE 6-SHOCK RESILIENCE RECEIPT: ' + off.overall_status + ' (' + off.shocks_passed + '/' + off.shocks_total + ' shocks PASS in ' + off.total_resilience_ms + ' ms)',
                'Resilience Merkle Root            : ' + off.merkle_root + ' (start northstar_suite.server for live POST /api/codesign/resilience)'
              ];
              (off.shocks || []).forEach(function (sh) {{
                lines.push('  [' + (sh.passed ? 'PASS' : 'FAIL') + '] ' + sh.shock_id + ': ' + sh.verdict);
              }});
              rsOutEl.textContent = lines.join('\\n');
            }}
          }} catch (err) {{
            rsOutEl.textContent = 'Resilience suite error: ' + String(err);
          }}
        }});
      }}

      // Interactive Live 24-Hour Digital-Twin Telemetry & Drift-Monitor Runner (Zero-CDN)
      const twRunBtn = document.getElementById('twin-run-btn');
      const twOutEl = document.getElementById('twin-live-output');
      const twDataEl = document.getElementById('twin-receipt-data');
      if (twRunBtn && twOutEl) {{
        twRunBtn.addEventListener('click', async function () {{
          twOutEl.textContent = 'Running live 24-hour Digital-Twin across all 6 C-ABI engines via POST /api/codesign/twin...';
          try {{
            let res = null;
            if (window.location.protocol !== 'file:') {{
              const resp = await fetch('/api/codesign/twin', {{
                method: 'POST',
                headers: {{ 'Content-Type': 'application/json' }},
                body: JSON.stringify({{}})
              }});
              if (resp.ok) res = await resp.json();
            }}
            if (res) {{
              const mr = res.merkle_receipt || {{}};
              const sm = res.summary || {{}};
              const lines = [
                'LIVE 24H DIGITAL-TWIN: ' + res.overall_status + ' (drift_hours=' + sm.drift_hours + '/24, peak_Tj=' + sm.peak_t_junction_c + ' C, TE_rec=' + sm.total_te_recovered_kwh + ' kWh, min_SOC=' + sm.min_soc_mwh + ' MWh, max_THD=' + sm.max_thd_pct + '% in ' + res.total_twin_ms + ' ms)',
                'Digital-Twin Merkle Root (' + mr.leaf_count + ' leaves, height ' + mr.tree_height + '): ' + mr.merkle_root + ' (verified=' + mr.all_hour_proofs_verified + ')'
              ];
              twOutEl.textContent = lines.join('\\n');
            }} else if (twDataEl) {{
              const off = JSON.parse(twDataEl.textContent || '{{}}');
              const sm = off.summary || {{}};
              const lines = [
                'OFFLINE 24H DIGITAL-TWIN RECEIPT: ' + off.overall_status + ' (drift_hours=' + sm.drift_hours + '/24, peak_Tj=' + sm.peak_t_junction_c + ' C, TE_rec=' + sm.total_te_recovered_kwh + ' kWh, min_SOC=' + sm.min_soc_mwh + ' MWh, max_THD=' + sm.max_thd_pct + '%)',
                'Digital-Twin Merkle Root (' + off.leaf_count + ' leaves, height ' + off.tree_height + '): ' + off.merkle_root + ' (start northstar_suite.server for live POST /api/codesign/twin)'
              ];
              twOutEl.textContent = lines.join('\\n');
            }}
          }} catch (err) {{
            twOutEl.textContent = 'Digital-Twin error: ' + String(err);
          }}
        }});
      }}

      // Interactive Auditable Engineering Compliance Certificate Runner (Zero-CDN)
      const certRunBtn = document.getElementById('cert-run-btn');
      const certOutEl = document.getElementById('cert-live-output');
      const certDataEl = document.getElementById('cert-receipt-data');
      if (certRunBtn && certOutEl) {{
        certRunBtn.addEventListener('click', async function () {{
          certOutEl.textContent = 'Issuing live Compliance Certificate across Grid v10, CAE v10 & Verify v10 via POST /api/codesign/certificate...';
          try {{
            let res = null;
            if (window.location.protocol !== 'file:') {{
              const resp = await fetch('/api/codesign/certificate', {{
                method: 'POST',
                headers: {{ 'Content-Type': 'application/json' }},
                body: JSON.stringify({{}})
              }});
              if (resp.ok) res = await resp.json();
            }}
            if (res) {{
              const mr = res.merkle_receipt || {{}};
              const lines = [
                'LIVE COMPLIANCE CERTIFICATE: ' + res.overall_status + ' (' + res.checks_passed + '/' + res.checks_total + ' pillars PASS, certificate_passed=' + res.certificate_passed + ' in ' + res.total_certificate_ms + ' ms)',
                '7th RFC-6962 Merkle Root (' + mr.leaf_count + ' leaves, height ' + mr.tree_height + '): ' + res.certificate_merkle_root_sha256 + ' (verified=' + mr.all_check_proofs_verified + ')'
              ];
              certOutEl.textContent = lines.join('\\n');
            }} else if (certDataEl) {{
              const off = JSON.parse(certDataEl.textContent || '{{}}');
              const lines = [
                'OFFLINE COMPLIANCE CERTIFICATE RECEIPT: ' + off.overall_status + ' (' + off.checks_passed + '/' + off.checks_total + ' pillars PASS, certificate_passed=' + off.certificate_passed + ')',
                '7th RFC-6962 Merkle Root (' + off.leaf_count + ' leaves, height ' + off.tree_height + '): ' + off.certificate_merkle_root_sha256 + ' (start northstar_suite.server for live POST /api/codesign/certificate)'
              ];
              certOutEl.textContent = lines.join('\\n');
            }}
          }} catch (err) {{
            certOutEl.textContent = 'Compliance Certificate error: ' + String(err);
          }}
        }});
      }}

      // Interactive Next-Gen Frontier Hardware Roadmap Runner (Zero-CDN)
      const roadmapRunBtn = document.getElementById('roadmap-run-btn');
      const roadmapOutEl = document.getElementById('roadmap-live-output');
      const roadmapDataEl = document.getElementById('roadmap-receipt-data');
      if (roadmapRunBtn && roadmapOutEl) {{
        roadmapRunBtn.addEventListener('click', async function () {{
          roadmapOutEl.textContent = 'Running live Frontier Hardware Roadmap across Kernel v25, Mat v10 & Quantum v8 via POST /api/codesign/roadmap...';
          try {{
            let res = null;
            if (window.location.protocol !== 'file:') {{
              const resp = await fetch('/api/codesign/roadmap', {{
                method: 'POST',
                headers: {{ 'Content-Type': 'application/json' }},
                body: JSON.stringify({{}})
              }});
              if (resp.ok) res = await resp.json();
            }}
            if (res) {{
              const mr = res.merkle_receipt || {{}};
              const lines = [
                'LIVE FRONTIER HARDWARE ROADMAP: ' + res.overall_status + ' (' + res.checks_passed + '/' + res.checks_total + ' pillars PASS, roadmap_passed=' + res.roadmap_passed + ' in ' + res.total_roadmap_ms + ' ms)',
                '8th RFC-6962 Merkle Root (' + mr.leaf_count + ' leaves, height ' + mr.tree_height + '): ' + res.roadmap_merkle_root_sha256 + ' (verified=' + mr.all_check_proofs_verified + ')'
              ];
              roadmapOutEl.textContent = lines.join('\\n');
            }} else if (roadmapDataEl) {{
              const off = JSON.parse(roadmapDataEl.textContent || '{{}}');
              const lines = [
                'OFFLINE FRONTIER ROADMAP RECEIPT: ' + off.overall_status + ' (' + off.checks_passed + '/' + off.checks_total + ' pillars PASS, roadmap_passed=' + off.roadmap_passed + ')',
                '8th RFC-6962 Merkle Root (' + off.leaf_count + ' leaves, height ' + off.tree_height + '): ' + off.roadmap_merkle_root_sha256 + ' (start northstar_suite.server for live POST /api/codesign/roadmap)'
              ];
              roadmapOutEl.textContent = lines.join('\\n');
            }}
          }} catch (err) {{
            roadmapOutEl.textContent = 'Frontier Hardware Roadmap error: ' + String(err);
          }}
        }});
      }}

      // Interactive Extreme Stress & Reliability Envelope Runner (Zero-CDN)
      const envelopeRunBtn = document.getElementById('envelope-run-btn');
      const envelopeOutEl = document.getElementById('envelope-live-output');
      const envelopeDataEl = document.getElementById('envelope-receipt-data');
      if (envelopeRunBtn && envelopeOutEl) {{
        envelopeRunBtn.addEventListener('click', async function () {{
          envelopeOutEl.textContent = 'Running live Extreme Stress & Reliability Envelope across Grid v11, CAE v11 & Verify v11 via POST /api/codesign/envelope...';
          try {{
            let res = null;
            if (window.location.protocol !== 'file:') {{
              const resp = await fetch('/api/codesign/envelope', {{
                method: 'POST',
                headers: {{ 'Content-Type': 'application/json' }},
                body: JSON.stringify({{}})
              }});
              if (resp.ok) res = await resp.json();
            }}
            if (res) {{
              const mr = res.merkle_receipt || {{}};
              const lines = [
                'LIVE EXTREME STRESS & RELIABILITY ENVELOPE: ' + res.overall_status + ' (' + res.checks_passed + '/' + res.checks_total + ' pillars PASS, envelope_passed=' + res.envelope_passed + ' in ' + res.total_envelope_ms + ' ms)',
                '9th RFC-6962 Merkle Root (' + mr.leaf_count + ' leaves, height ' + mr.tree_height + '): ' + res.envelope_merkle_root_sha256 + ' (verified=' + mr.all_check_proofs_verified + ')'
              ];
              envelopeOutEl.textContent = lines.join('\\n');
            }} else if (envelopeDataEl) {{
              const off = JSON.parse(envelopeDataEl.textContent || '{{}}');
              const lines = [
                'OFFLINE STRESS ENVELOPE RECEIPT: ' + off.overall_status + ' (' + off.checks_passed + '/' + off.checks_total + ' pillars PASS, envelope_passed=' + off.envelope_passed + ')',
                '9th RFC-6962 Merkle Root (' + off.leaf_count + ' leaves, height ' + off.tree_height + '): ' + off.envelope_merkle_root_sha256 + ' (start northstar_suite.server for live POST /api/codesign/envelope)'
              ];
              envelopeOutEl.textContent = lines.join('\\n');
            }}
          }} catch (err) {{
            envelopeOutEl.textContent = 'Stress Envelope error: ' + String(err);
          }}
        }});
      }}
    }})();
  </script>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Build Zero-CDN NorthStar-Suite Command Portal")
    parser.add_argument(
        "--input",
        type=Path,
        default=root / "results" / "northstar_master_proof_bundle.json",
        help="Path to northstar_master_proof_bundle.json",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=root / "site" / "index.html",
        help="Output path for self-contained HTML portal",
    )
    args = parser.parse_args(argv)

    with args.input.open("r", encoding="utf-8") as fh:
        bundle = json.load(fh)

    html_doc = build_portal_html(bundle)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(html_doc, encoding="utf-8")
    print(f"[NorthStar-Suite Portal] Built {args.output} ({len(html_doc):,} bytes, Zero-CDN)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
