"""Self-contained HTML + Markdown report rendering (no dependencies)."""
from __future__ import annotations

import html
import json
from pathlib import Path


def _bar(label: str, value: float, colour: str) -> str:
    return (f'<div class="row"><span>{html.escape(label)}</span>'
            f'<div class="track"><div class="fill" style="width:{value}%;'
            f'background:{colour}"></div></div><b>{value}</b></div>')


def render_html(baseline: dict, candidate: dict, gate: dict, calib: dict) -> str:
    verdict = "RELEASE GATE: PASS" if gate["passed"] else "RELEASE GATE: FAIL"
    vcolour = "#16a34a" if gate["passed"] else "#dc2626"
    dims = "".join(
        _bar(d, candidate["dimensions"][d], "#f5c518") +
        _bar(d + " (baseline)", baseline["dimensions"][d], "#64748b")
        for d in candidate["dimensions"])
    cats = "".join(
        f"<tr><td>{html.escape(c)}</td><td>{baseline['by_category'][c]}</td>"
        f"<td>{candidate['by_category'][c]}</td></tr>"
        for c in candidate["by_category"])
    failures = "".join(
        f"<tr><td>{html.escape(k)}</td><td>{v}</td></tr>"
        for k, v in candidate["failure_taxonomy"].items()) or \
        '<tr><td colspan="2">No failures recorded</td></tr>'
    worst = "".join(
        f"<tr><td>{html.escape(r['case_id'])}</td><td>{r['score']}</td>"
        f"<td>{html.escape(', '.join(r['failures']) or 'none')}</td></tr>"
        for r in candidate["worst_cases"])
    checks = "".join(
        f"<li>{'PASS' if ok else 'FAIL'} - {html.escape(name.replace('_', ' '))}</li>"
        for name, ok in gate["checks"].items())
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>LLM Evaluation Report</title><style>
body{{font-family:system-ui,sans-serif;background:#0b0b0f;color:#f4f4f5;margin:0;padding:24px}}
main{{max-width:980px;margin:auto}} .card{{background:#17171f;border:1px solid #2a2a35;
border-radius:14px;padding:18px;margin:14px 0}} .kpis{{display:grid;
grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}}
.kpi b{{font-size:30px;display:block}} .row{{display:grid;grid-template-columns:190px 1fr 48px;
gap:10px;align-items:center;margin:7px 0}} .track{{background:#2a2a35;height:12px;border-radius:6px}}
.fill{{height:12px;border-radius:6px}} table{{width:100%;border-collapse:collapse}}
td,th{{padding:8px;border-bottom:1px solid #2a2a35;text-align:left}}
.verdict{{background:{vcolour};color:white;font-weight:800;padding:14px;border-radius:12px}}
small{{color:#a1a1aa}}</style></head><body><main>
<h1>LLM Evaluation and Regression Report</h1>
<p><small>Labelled sample dataset. Reference candidates run offline at zero API cost;
import any real model outputs with --outputs to evaluate them the same way.</small></p>
<div class="verdict">{verdict}</div>
<section class="kpis">
<div class="card kpi"><small>Baseline overall</small><b>{baseline['overall']}</b></div>
<div class="card kpi"><small>Candidate overall</small><b>{candidate['overall']}</b></div>
<div class="card kpi"><small>Critical failures</small><b>{candidate['critical_failures']}</b></div>
<div class="card kpi"><small>Cases</small><b>{candidate['cases']}</b></div>
<div class="card kpi"><small>Judge vs human r</small><b>{calib['pearson_correlation']}</b></div>
<div class="card kpi"><small>Judge MAE</small><b>{calib['mean_absolute_error']}</b></div>
</section>
<section class="card"><h2>Dimension scores</h2>{dims}</section>
<section class="card"><h2>Category scores</h2><table>
<tr><th>Category</th><th>Baseline</th><th>Candidate</th></tr>{cats}</table></section>
<section class="card"><h2>Candidate failure taxonomy</h2><table>{failures}</table></section>
<section class="card"><h2>Worst candidate cases</h2><table>
<tr><th>Case</th><th>Score</th><th>Failures</th></tr>{worst}</table></section>
<section class="card"><h2>Release gate checks</h2><ul>{checks}</ul></section>
</main></body></html>"""


def write_reports(out_dir: str | Path, baseline: dict, candidate: dict,
                  gate: dict, calib: dict) -> dict:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    payload = {"baseline": {k: v for k, v in baseline.items() if k != "results"},
               "candidate": {k: v for k, v in candidate.items() if k != "results"},
               "gate": gate, "calibration": calib,
               "candidate_results": candidate["results"],
               "baseline_results": baseline["results"]}
    (out / "report.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    (out / "report.html").write_text(render_html(baseline, candidate, gate, calib))
    md = f"""# LLM Evaluation Report

- Baseline ({baseline['candidate']}): **{baseline['overall']}/100**, {baseline['critical_failures']} critical failures
- Candidate ({candidate['candidate']}): **{candidate['overall']}/100**, {candidate['critical_failures']} critical failures
- Release gate: **{'PASS' if gate['passed'] else 'FAIL'}**
- Judge calibration: r={calib['pearson_correlation']}, MAE={calib['mean_absolute_error']} on {calib['labelled_outputs']} author-labelled outputs

Sample dataset, offline reference candidates. Not a claim about any real model.
"""
    (out / "report.md").write_text(md)
    return {"html": str(out / "report.html"), "json": str(out / "report.json"),
            "md": str(out / "report.md")}
