"""Build standalone HTML report (inline vector SVGs, zero external dependencies)
combining the ehr-1 failure analysis, simulated high-acuity override, GPT-6 Astra peer
audit & case anatomy, evidence audit & paired replay, and ChatGPT for Clinicians
product recommendations + launch-gate criteria.

Prints cleanly to US Letter PDF via headless Chrome or any browser.

Outputs:
  report/ehr1-failure-analysis.html
"""
import html
import json
import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
DASH = os.path.join(ROOT, 'out', 'dash')
AUDIT = os.path.join(ROOT, 'audit')
OUT_HTML = os.path.join(ROOT, 'report', 'ehr1-failure-analysis.html')

REPO_URL = 'https://github.com/bhanupsc-thakur/ehr1-follow-through-audit'
REPO_SHORT = 'github.com/bhanupsc-thakur/ehr1-follow-through-audit'

C_BLUE = '#257de0'
C_ORANGE = '#f47230'
C_TEAL = '#00b894'
C_AMBER = '#f2a600'
C_SLATE = '#8d99ae'
INK = '#191919'
MUTED = '#5f6368'
GRID = '#e6e8eb'


def load_rows(name):
    with open(os.path.join(DASH, name + '.json')) as fh:
        return json.load(fh)['rows']


def pct(v):
    return f'{round(v * 100)}%'


def esc(s):
    return html.escape(str(s))


# ------------------------------------------------------------------ SVG charts

def svg_reliability(models):
    rows = sorted(models, key=lambda r: -r['pass_at_3'])
    W, row_h = 660, 32
    ml, mr, mt, mb = 152, 36, 10, 30
    H = mt + mb + len(rows) * row_h
    x_pad = 24
    pw = W - ml - mr - x_pad
    sx = lambda v: ml + x_pad + v * pw

    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Model pass all 3 vs pass at least 1 of 3">']
    for tick in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
        x = sx(tick)
        parts.append(f'<line x1="{x:.1f}" y1="{mt}" x2="{x:.1f}" y2="{H-mb}" stroke="{GRID}" stroke-width="1"/>')
        parts.append(f'<text x="{x:.1f}" y="{H-mb+14}" text-anchor="middle" font-size="10" fill="{MUTED}">{int(tick*100)}%</text>')

    for i, r in enumerate(rows):
        y = mt + i * row_h + row_h / 2
        xa, xb = sx(r['pass_all_3']), sx(r['pass_at_3'])
        bold = ' font-weight="600"' if r['model'] == 'GPT-6 Astra' else ''
        parts.append(f'<text x="{ml-8}" y="{y+3.5:.1f}" text-anchor="end" font-size="11" fill="{INK}"{bold}>{esc(r["model"])}</text>')
        parts.append(f'<line x1="{xa:.1f}" y1="{y:.1f}" x2="{xb:.1f}" y2="{y:.1f}" stroke="#bdbdbd" stroke-width="2.2"/>')
        parts.append(f'<circle cx="{xa:.1f}" cy="{y:.1f}" r="5.2" fill="{C_BLUE}" stroke="#fff" stroke-width="1.5"/>')
        parts.append(f'<circle cx="{xb:.1f}" cy="{y:.1f}" r="5.2" fill="{C_ORANGE}" stroke="#fff" stroke-width="1.5"/>')
        parts.append(f'<text x="{xb+9:.1f}" y="{y+3.5:.1f}" font-size="10" fill="{INK}">{pct(r["pass_at_3"])}</text>')
        parts.append(f'<text x="{xa-9:.1f}" y="{y+3.5:.1f}" text-anchor="end" font-size="10" fill="{INK}">{pct(r["pass_all_3"])}</text>')

    lx, ly = W - 182, H - mb - 34
    parts.append(f'<circle cx="{lx}" cy="{ly}" r="4.2" fill="{C_BLUE}"/><text x="{lx+10}" y="{ly+3.5}" font-size="10" fill="{MUTED}">Passed all 3 attempts</text>')
    parts.append(f'<circle cx="{lx}" cy="{ly+17}" r="4.2" fill="{C_ORANGE}"/><text x="{lx+10}" y="{ly+20.5}" font-size="10" fill="{MUTED}">Passed at least 1 of 3</text>')
    parts.append('</svg>')
    return '\n'.join(parts)


def svg_taxonomy(tax):
    mechs = [
        ('Unresolved', 'Unresolved (no rule-linked note)', C_BLUE),
        ('Done out of order', 'Done out of order', C_ORANGE),
        ('Closed early or too late', 'Closed early or too late', C_TEAL),
        ('Unindicated or unsafe', 'Unindicated or unsafe', C_AMBER),
    ]
    doms = {}
    for r in tax:
        m = 'Unresolved' if r['mechanism'] in ('Unresolved', 'Never done') else r['mechanism']
        doms.setdefault(r['domain'], {k: 0 for k, _, _ in mechs})[m] += r['failures']
    order = sorted(doms, key=lambda d: -sum(doms[d].values()))
    xmax = 700

    W, row_h = 660, 29
    ml, mr, mt, mb = 228, 42, 8, 40
    H = mt + mb + len(order) * row_h
    pw = W - ml - mr
    sx = lambda v: ml + (v / xmax) * pw

    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Failed rubric checks by clinical area and recorded failure mechanism">']
    for tick in range(0, xmax + 1, 100):
        x = sx(tick)
        parts.append(f'<line x1="{x:.1f}" y1="{mt}" x2="{x:.1f}" y2="{H-mb}" stroke="{GRID}" stroke-width="1"/>')
        parts.append(f'<text x="{x:.1f}" y="{H-mb+14}" text-anchor="middle" font-size="9.8" fill="{MUTED}">{tick}</text>')
    parts.append(f'<text x="{ml + pw/2:.1f}" y="{H-5}" text-anchor="middle" font-size="10" fill="{MUTED}">Failed rubric checks</text>')

    bar_h = 17
    for i, d in enumerate(order):
        y = mt + i * row_h + (row_h - bar_h) / 2
        parts.append(f'<text x="{ml-10}" y="{y+bar_h/2+3.5:.1f}" text-anchor="end" font-size="10.2" fill="{INK}">{esc(d)}</text>')
        acc = 0
        for mk, _, col in mechs:
            v = doms[d][mk]
            if v > 0:
                x0 = sx(acc)
                bw = max(1.5, (v / xmax) * pw - 1.2)
                parts.append(f'<rect x="{x0:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{bar_h}" rx="1.5" fill="{col}"/>')
                acc += v
        parts.append(f'<text x="{sx(acc)+6:.1f}" y="{y+bar_h/2+3.5:.1f}" font-size="10" fill="{INK}">{acc:,}</text>')

    lx, ly = W - 212, H - mb - 74
    parts.append(f'<rect x="{lx-8}" y="{ly-12}" width="204" height="72" rx="4" fill="#fff" fill-opacity="0.94"/>')
    for j, (_, lbl, col) in enumerate(mechs):
        yy = ly + j * 16.5
        parts.append(f'<rect x="{lx}" y="{yy-8}" width="11" height="8" rx="1.5" fill="{col}"/>')
        parts.append(f'<text x="{lx+17}" y="{yy}" font-size="9.5" fill="{MUTED}">{esc(lbl)}</text>')
    parts.append('</svg>')
    return '\n'.join(parts)


def svg_top_checks(top):
    rows = sorted(top, key=lambda r: -r['failures'])
    xmax = 250
    W, row_h = 660, 24
    ml, mr, mt, mb = 292, 38, 6, 24
    H = mt + mb + len(rows) * row_h
    pw = W - ml - mr
    sx = lambda v: ml + (v / xmax) * pw

    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Most frequently failed rubric checks">']
    for tick in range(0, xmax + 1, 50):
        x = sx(tick)
        parts.append(f'<line x1="{x:.1f}" y1="{mt}" x2="{x:.1f}" y2="{H-mb}" stroke="{GRID}" stroke-width="1"/>')
        parts.append(f'<text x="{x:.1f}" y="{H-mb+14}" text-anchor="middle" font-size="9.5" fill="{MUTED}">{tick}</text>')

    bar_h = 14
    for i, r in enumerate(rows):
        y = mt + i * row_h + (row_h - bar_h) / 2
        bw = (r['failures'] / xmax) * pw
        parts.append(f'<text x="{ml-10}" y="{y+bar_h/2+3.2:.1f}" text-anchor="end" font-size="9.2" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" fill="{INK}">{esc(r["check"])}</text>')
        parts.append(f'<rect x="{ml}" y="{y:.1f}" width="{bw:.1f}" height="{bar_h}" rx="2" fill="{C_BLUE}"/>')
        parts.append(f'<text x="{ml+bw+6:.1f}" y="{y+bar_h/2+3.5:.1f}" font-size="10" fill="{INK}">{r["failures"]}</text>')
    parts.append('</svg>')
    return '\n'.join(parts)


def svg_gate(gate):
    rows = sorted(gate, key=lambda r: r['orders_autonomous'])
    W, H = 660, 232
    ml, mr, mt, mb = 50, 28, 16, 56
    pw, ph = W - ml - mr, H - mt - mb
    sx = lambda v: ml + v * pw
    sy = lambda v: mt + (1.0 - v) * ph

    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Approval gate trade-off curve with simulated high-acuity override">']
    for tick in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
        y = sy(tick)
        parts.append(f'<line x1="{ml}" y1="{y:.1f}" x2="{W-mr}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>')
        parts.append(f'<text x="{ml-8}" y="{y+3.5:.1f}" text-anchor="end" font-size="9.5" fill="{MUTED}">{int(tick*100)}%</text>')
    for tick in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
        x = sx(tick)
        parts.append(f'<text x="{x:.1f}" y="{H-mb+15}" text-anchor="middle" font-size="9.5" fill="{MUTED}">{int(tick*100)}%</text>')

    pol_cfg = {
        'Every order': ('Confirm all', 'start', 0),
        '+ meds, imaging, consults': ('+ meds, imaging, consults', 'middle', 0),
        'High-risk orders': ('Tier 3 only', 'middle', -10),
        'No approvals': ('No gate', 'end', 0),
    }
    for r in rows:
        lbl, anc, dx = pol_cfg.get(r['policy'], (r['policy'], 'middle', 0))
        x = sx(r['orders_autonomous']) + dx
        parts.append(f'<text x="{x:.1f}" y="{H-mb+29}" text-anchor="{anc}" font-size="9.2" fill="{MUTED}">{esc(lbl)}</text>')
    parts.append(f'<text x="{ml+pw/2:.1f}" y="{H-5}" text-anchor="middle" font-size="10" fill="{MUTED}">Orders auto-pended without synchronous confirmation</text>')

    for key, col in (('contraindicated_orders_caught', C_BLUE), ('unindicated_actions_caught', C_ORANGE)):
        pts = ' '.join(f'{sx(r["orders_autonomous"]):.1f},{sy(r[key]):.1f}' for r in rows)
        parts.append(f'<polyline fill="none" stroke="{col}" stroke-width="2.2" points="{pts}"/>')
        for r in rows:
            parts.append(f'<circle cx="{sx(r["orders_autonomous"]):.1f}" cy="{sy(r[key]):.1f}" r="4.5" fill="{col}" stroke="#fff" stroke-width="1.5"/>')

    # Simulated high-acuity override operating point: Tier 3 + CT when vasopressor active (causal <= t)
    # Verified on actions.csv + unsafe_orders.csv: auto=0.8322, confirms/case=2.59, contraindicated=64/68 (0.941)
    ox, oy = sx(0.8322), sy(0.9412)
    hi = next(r for r in rows if r['policy'] == 'High-risk orders')
    hx, hy = sx(hi['orders_autonomous']), sy(hi['contraindicated_orders_caught'])
    # Vertical connector from static Tier 3 (89.7%) up to Acuity Override (94.1%)
    parts.append(f'<line x1="{hx:.1f}" y1="{hy-5:.1f}" x2="{ox:.1f}" y2="{oy+5:.1f}" stroke="{C_TEAL}" stroke-width="1.8" stroke-dasharray="2,2"/>')
    parts.append(f'<polygon points="{ox:.1f},{oy-6:.1f} {ox+6:.1f},{oy:.1f} {ox:.1f},{oy+6:.1f} {ox-6:.1f},{oy:.1f}" fill="{C_TEAL}" stroke="#fff" stroke-width="1.3"/>')

    # Callout pointing to high-acuity override diamond (lower-middle open space, clear of legend)
    ax, ay = sx(0.32), sy(0.19)
    parts.append(f'<line x1="{ax+176:.1f}" y1="{ay-16:.1f}" x2="{ox-6:.1f}" y2="{oy+5:.1f}" stroke="{C_TEAL}" stroke-width="1.05"/>')
    parts.append(f'<text x="{ax:.1f}" y="{ay-14:.1f}" font-size="9.6" font-weight="700" fill="#0d7a62">Tier 3 + Vasopressor-CT override:</text>')
    parts.append(f'<text x="{ax:.1f}" y="{ay:.1f}" font-size="9.5" fill="{INK}">94% of contraindicated orders flagged (64/68),</text>')
    parts.append(f'<text x="{ax:.1f}" y="{ay+14:.1f}" font-size="9.5" fill="{INK}">83% auto-pended, +4 triggers across 1,470 cases</text>')

    # Legend (upper-left of open area, comfortably below orange curve and above callout)
    lx, ly = ml + 10, sy(0.68)
    parts.append(f'<line x1="{lx}" y1="{ly:.1f}" x2="{lx+18}" y2="{ly:.1f}" stroke="{C_BLUE}" stroke-width="2.2"/><circle cx="{lx+9}" cy="{ly:.1f}" r="3.4" fill="{C_BLUE}"/>')
    parts.append(f'<text x="{lx+24}" y="{ly+3.3:.1f}" font-size="9.3" fill="{MUTED}">Contraindicated orders flagged (static tiers)</text>')
    parts.append(f'<polygon points="{lx+9},{ly+11:.1f} {lx+13.5},{ly+15.5:.1f} {lx+9},{ly+20:.1f} {lx+4.5},{ly+15.5:.1f}" fill="{C_TEAL}"/>')
    parts.append(f'<text x="{lx+24}" y="{ly+18.8:.1f}" font-size="9.3" fill="#0d7a62" font-weight="600">+ High-acuity CT override (causal simulation)</text>')
    parts.append(f'<line x1="{lx}" y1="{ly+30:.1f}" x2="{lx+18}" y2="{ly+30:.1f}" stroke="{C_ORANGE}" stroke-width="2.2"/><circle cx="{lx+9}" cy="{ly+30:.1f}" r="3.4" fill="{C_ORANGE}"/>')
    parts.append(f'<text x="{lx+24}" y="{ly+33.3:.1f}" font-size="9.3" fill="{MUTED}">Unindicated actions flagged (exploratory*)</text>')
    parts.append('</svg>')
    return '\n'.join(parts)


def svg_astra_peers(mix):
    rows = sorted(mix, key=lambda r: -max(r['astra'], r['kimi'], r['gemini']))
    xmax = 0.45
    W, row_h = 660, 32
    ml, mr, mt, mb = 224, 42, 6, 34
    H = mt + mb + len(rows) * row_h
    pw = W - ml - mr
    sx = lambda v: ml + (v / xmax) * pw

    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="GPT-6 Astra vs Kimi K3.1 Pro and Gemini 4 Carbon failed checks per attempt">']
    for tick in (0.0, 0.1, 0.2, 0.3, 0.4):
        x = sx(tick)
        parts.append(f'<line x1="{x:.1f}" y1="{mt}" x2="{x:.1f}" y2="{H-mb}" stroke="{GRID}" stroke-width="1"/>')
        parts.append(f'<text x="{x:.1f}" y="{H-mb+13}" text-anchor="middle" font-size="9.5" fill="{MUTED}">{tick:.1f}</text>')
    parts.append(f'<text x="{ml+pw/2:.1f}" y="{H-4}" text-anchor="middle" font-size="9.8" fill="{MUTED}">Failed checks per attempt</text>')

    bh = 7.6
    gap = 1.5
    for i, r in enumerate(rows):
        yc = mt + i * row_h + row_h / 2
        parts.append(f'<text x="{ml-10}" y="{yc+3.2:.1f}" text-anchor="end" font-size="9.8" fill="{INK}">{esc(r["domain"])}</text>')
        series = [
            (r['astra'], C_BLUE, yc - bh - gap - bh / 2, INK, True),
            (r['kimi'], C_SLATE, yc - bh / 2, MUTED, False),
            (r['gemini'], C_ORANGE, yc + bh / 2 + gap, '#c45418', False),
        ]
        for val, col, y0, tcol, bold in series:
            bw = max(1.5 if val > 0 else 0, (val / xmax) * pw)
            if val > 0:
                parts.append(f'<rect x="{ml}" y="{y0:.1f}" width="{bw:.1f}" height="{bh}" rx="1.5" fill="{col}"/>')
            fw = ' font-weight="600"' if bold else ''
            parts.append(f'<text x="{ml+bw+5:.1f}" y="{y0+bh-1.0:.1f}" font-size="8.4" fill="{tcol}"{fw}>{val:.2f}</text>')

    lx, ly = W - 208, H - mb - 50
    parts.append(f'<rect x="{lx-8}" y="{ly-11}" width="204" height="50" rx="4" fill="#fff" fill-opacity="0.94"/>')
    for j, (lbl, col) in enumerate([
        ('GPT-6 Astra (grader 9.0.0)', C_BLUE),
        ('Kimi K3.1 Pro (grader 9.0.0)', C_SLATE),
        ('Gemini 4 Carbon (per-variant*)', C_ORANGE),
    ]):
        yy = ly + j * 14.5
        parts.append(f'<rect x="{lx}" y="{yy-7.2}" width="11" height="7.2" rx="1.5" fill="{col}"/>')
        parts.append(f'<text x="{lx+17}" y="{yy}" font-size="9.0" fill="{MUTED}">{esc(lbl)}</text>')
    parts.append('</svg>')
    return '\n'.join(parts)


# ------------------------------------------------------------------ HTML build

def main():
    F = {r['key']: r['value'] for r in load_rows('facts')}
    models = load_rows('models')
    tax = load_rows('taxonomy')
    top = load_rows('top_checks')
    gate = load_rows('gate')
    co = load_rows('closeout')
    with open(os.path.join(DASH, 'astra.json')) as fh:
        AS = json.load(fh)
    with open(os.path.join(AUDIT, 'summary.json')) as fh:
        audit = json.load(fh)
    AF = AS['facts']
    prof = sorted(AS['profile'], key=lambda r: -r['pass_at_3'])
    counts = audit['sample_legacy']
    dev = audit['replay']['dev']
    test = audit['replay']['test']

    mt_rows = []
    for r in models:
        cls = ' class="hl"' if r['model'] == 'GPT-6 Astra' else ''
        mt_rows.append(
            f'<tr{cls}><td>{esc(r["model"])}</td><td>{pct(r["pass_rate"])}</td><td>{pct(r["pass_at_3"])}</td>'
            f'<td>{pct(r["pass_all_3"])}</td><td>{r["failed_checks_per_episode"]:.2f}</td>'
            f'<td>{r["episodes_with_contraindicated_order"]}</td></tr>'
        )

    # Gate table: 4 static policies + simulated high-acuity override row
    gt_rows = [
        '<tr><td>No active gate (all orders auto-pended)</td><td>100%</td><td>0.0</td><td>0%</td><td>0%</td></tr>',
        f'<tr><td>Confirm Tier 3 only (procedures, admit/discharge, blood, high-risk drugs)</td><td>{pct(gate[1]["orders_autonomous"])}</td><td>{gate[1]["approvals_per_episode"]:.1f}</td><td>{pct(gate[1]["contraindicated_orders_caught"])} (61/68)</td><td>{pct(gate[1]["unindicated_actions_caught"])}</td></tr>',
        '<tr class="hl-teal"><td><b>Confirm Tier 3 + CT when vasopressor active (causal override)</b></td><td><b>83%</b></td><td><b>2.6</b></td><td><b>94% (64/68)</b></td><td><b>51%</b></td></tr>',
        f'<tr><td>Confirm Tiers 2–3 (+ meds, imaging, consults)</td><td>{pct(gate[2]["orders_autonomous"])}</td><td>{gate[2]["approvals_per_episode"]:.1f}</td><td>{pct(gate[2]["contraindicated_orders_caught"])} (68/68)</td><td>{pct(gate[2]["unindicated_actions_caught"])}</td></tr>',
        f'<tr><td>Confirm every order synchronously</td><td>{pct(gate[3]["orders_autonomous"])}</td><td>{gate[3]["approvals_per_episode"]:.1f}</td><td>{pct(gate[3]["contraindicated_orders_caught"])} (68/68)</td><td>{pct(gate[3]["unindicated_actions_caught"])}</td></tr>',
    ]

    co_rows = []
    for i, r in enumerate(co):
        cls = ' class="hl"' if i == 3 else ''
        co_rows.append(
            f'<tr{cls}><td>{esc(r["signal"])}</td><td>{pct(r["flagged_share"])}</td><td>{pct(r["precision"])}</td>'
            f'<td>{pct(r["recall_failed_eps"])}</td><td>{pct(r["recall_coordination_failure_eps"])}</td>'
            f'<td>{pct(r["false_flag_rate_on_passes"])}</td></tr>'
        )

    pt_rows = []
    for r in prof:
        cls = ' class="hl"' if r['model'] == 'GPT-6 Astra' else ''
        name_html = f'<b>{esc(r["model"])}</b>' if r['model'] == 'GPT-6 Astra' else esc(r['model'])
        pt_rows.append(
            f'<tr{cls}><td>{name_html}</td><td>{r["tokens"]/1e6:.2f}M</td><td>{r["tool_calls"]:.0f}</td>'
            f'<td>{r["close_minute"]:.0f}</td><td>{pct(r["pass_rate"])}</td><td>{pct(r["pass_all_3"])}</td>'
            f'<td>{int(r["contraindicated_eps"])}</td><td>{r["unindicated_per_100"]:.1f}</td></tr>'
        )

    audit_rows = [
        ('A named component of the failed requirement was recorded', counts['required component recorded']),
        ('A specifically named action was absent from the complete record', counts['named action absent in record']),
        ('Final submission was absent from a truncated run', counts['absent in truncated prefix']),
        ('Available evidence requires contextual clinical review', counts['unresolved']),
    ]
    audit_tr = ''.join(f'<tr><td>{esc(lbl)}</td><td><b>{cnt}</b></td></tr>' for lbl, cnt in audit_rows)

    tsm = AF['top_single_missed']
    sc_m = AF['single_check_share_by_model']

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Where clinical AI agents break, and which guardrails would catch it</title>
<style>
  @page {{
    size: letter;
    margin: 0.60in 0.76in 0.70in 0.76in;
    @bottom-left {{
      content: "Where clinical AI agents break  ·  Bhanu Pratap Singh  ·  {REPO_SHORT}";
      font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
      font-size: 7.5pt;
      color: #6b7280;
    }}
    @bottom-right {{
      content: counter(page);
      font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
      font-size: 7.8pt;
      color: #6b7280;
    }}
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
    color: #191919;
    margin: 0;
    padding: 0;
    font-size: 9.4pt;
    line-height: 1.43;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  a {{ color: #257de0; text-decoration: none; }}
  a:hover {{ text-decoration: underline; }}
  .wrap {{ max-width: 6.98in; margin: 0 auto; }}
  @media screen {{
    body {{ background: #f3f4f6; padding: 28px 16px; }}
    .wrap {{ background: #fff; padding: 46px 52px; border-radius: 8px; box-shadow: 0 2px 14px rgba(0,0,0,0.07); }}
  }}
  .kicker {{
    color: #257de0;
    font-size: 8pt;
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    margin: 0 0 4px;
  }}
  h1.title {{
    font-size: 18.8pt;
    line-height: 1.18;
    font-weight: 700;
    margin: 0 0 5px;
    letter-spacing: -0.015em;
  }}
  .byline {{
    font-size: 8.4pt;
    color: #5f6368;
    margin: 0 0 9px;
    line-height: 1.4;
  }}
  .repo-pill {{
    display: inline-block;
    background: #eef4fc;
    color: #1a5fb4;
    border: 1px solid #cfe0f7;
    padding: 1px 6px;
    border-radius: 3px;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 7.9pt;
    font-weight: 500;
  }}
  .lead {{
    font-size: 9.9pt;
    line-height: 1.45;
    margin: 0 0 10px;
  }}
  .tiles {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 5px;
    margin: 0 0 10px;
  }}
  .tile {{
    background: #f5f6f8;
    padding: 8px 9px 9px;
    border-radius: 3px;
  }}
  .tile.accent {{ background: #edf9f5; border-top: 2px solid #00b894; }}
  .tile .v {{
    font-size: 17.5pt;
    font-weight: 700;
    line-height: 1.1;
    margin-bottom: 3px;
    font-variant-numeric: tabular-nums;
  }}
  .tile.accent .v {{ color: #0a6e58; }}
  .tile .l {{
    font-size: 7.8pt;
    line-height: 1.28;
    color: #5f6368;
  }}
  h2 {{
    font-size: 12.2pt;
    font-weight: 700;
    line-height: 1.24;
    margin: 12px 0 4px;
    page-break-after: avoid;
    break-after: avoid;
  }}
  h3 {{
    font-size: 10.1pt;
    font-weight: 650;
    line-height: 1.28;
    margin: 9px 0 3px;
    page-break-after: avoid;
    break-after: avoid;
  }}
  p {{ margin: 0 0 6px; }}
  .cap {{
    font-size: 8.3pt;
    line-height: 1.34;
    color: #5f6368;
    margin: 0 0 6px;
  }}
  .small {{ font-size: 8.75pt; line-height: 1.39; }}
  ul, ol {{
    margin: 0 0 7px;
    padding-left: 16px;
  }}
  li {{ margin-bottom: 3.2px; }}
  .bullets-small li {{ font-size: 8.65pt; line-height: 1.37; }}
  ol.recs {{ padding-left: 18px; }}
  ol.recs li {{ margin-bottom: 5px; font-size: 9.0pt; line-height: 1.40; }}
  ol.recs li::marker {{ color: #257de0; font-weight: 700; }}
  .callout {{
    background: #f5f6f8;
    border-left: 3px solid #257de0;
    padding: 8px 12px;
    margin: 7px 0 8px;
    border-radius: 0 3px 3px 0;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  .callout-title {{
    font-size: 9.2pt;
    font-weight: 700;
    margin: 0 0 3px;
  }}
  .callout p {{ font-size: 8.7pt; line-height: 1.39; margin: 0; }}
  .chart {{
    margin: 3px 0 6px;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 4px 0 7px;
    font-size: 8.4pt;
    font-variant-numeric: tabular-nums;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  th, td {{
    padding: 4.2px 5.5px;
    border-bottom: 1px solid #e2e5e9;
    text-align: right;
    vertical-align: middle;
  }}
  th:first-child, td:first-child {{ text-align: left; }}
  th {{
    font-size: 7.7pt;
    font-weight: 600;
    color: #5f6368;
    line-height: 1.22;
  }}
  tr.hl td {{ background: #f3f6fb; }}
  tr.hl-teal td {{ background: #edf9f5; border-top: 1px solid #b8e8d9; border-bottom: 1px solid #b8e8d9; }}
  table.metrics td, table.metrics th, table.gates td, table.gates th {{ text-align: left; }}
  code {{
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 8.1pt;
    background: #f3f4f6;
    padding: 0.5px 3px;
    border-radius: 3px;
  }}
  .section-break {{ page-break-before: always; break-before: page; }}
  .keep {{ page-break-inside: avoid; break-inside: avoid; }}
  .stage-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 9px;
    margin: 5px 0 8px;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  .stage-card {{
    background: #f8f9fb;
    border: 1px solid #e5e7eb;
    border-radius: 4px;
    padding: 8px 10px;
  }}
  .stage-card .st-k {{
    font-size: 7.5pt;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: #257de0;
    margin-bottom: 3px;
  }}
  .stage-card p {{ font-size: 8.5pt; line-height: 1.36; margin: 0; }}

  /* Astra Case Anatomy card */
  .anatomy {{
    border: 1px solid #d9e2ec;
    border-radius: 5px;
    padding: 8px 11px;
    margin: 7px 0 6px;
    background: #fafcff;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  .anatomy-hdr {{
    font-size: 8.9pt;
    font-weight: 700;
    color: #191919;
    margin-bottom: 3px;
  }}
  .anatomy-sub {{
    font-size: 8.1pt;
    color: #5f6368;
    margin-bottom: 6px;
  }}
  .tri-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr 1.25fr;
    gap: 7px;
  }}
  .tri-card {{
    border: 1px solid #e2e8f0;
    border-radius: 4px;
    padding: 6px 8px;
    background: #fff;
    font-size: 8.0pt;
    line-height: 1.34;
  }}
  .tri-card.fail {{
    border-color: #f3b8b2;
    background: #fff7f6;
  }}
  .badge {{
    display: inline-block;
    font-size: 7.2pt;
    font-weight: 700;
    padding: 1px 5px;
    border-radius: 3px;
    margin-right: 4px;
    vertical-align: middle;
  }}
  .badge.pass {{ background: #e6f7ef; color: #0e7a4b; }}
  .badge.fail {{ background: #fde8e6; color: #b42318; }}

  /* Product Surface Mockup: Pre-Close Open-Loops Panel */
  .mock {{
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    background: #ffffff;
    overflow: hidden;
    margin: 7px 0 9px;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  .mock-bar {{
    background: #1e293b;
    color: #f8fafc;
    padding: 5.5px 10px;
    font-size: 8.2pt;
    font-weight: 600;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .mock-bar span.tag {{
    background: #334155;
    color: #cbd5e1;
    font-size: 7.2pt;
    padding: 1.5px 6px;
    border-radius: 3px;
    font-weight: 500;
  }}
  .mock-body {{
    padding: 8px 10px;
    font-size: 8.3pt;
    line-height: 1.38;
  }}
  .mock-row {{
    display: flex;
    align-items: flex-start;
    gap: 7px;
    padding: 4px 6px;
    border-radius: 4px;
    margin-bottom: 4px;
  }}
  .mock-row.warn {{ background: #fff8eb; border-left: 2.5px solid #f2a600; }}
  .mock-row.err {{ background: #fef2f2; border-left: 2.5px solid #d92d20; }}
  .mock-row.ok {{ background: #f0fdf7; border-left: 2.5px solid #00b894; }}
  .mock-ico {{ font-weight: 700; font-size: 8.2pt; min-width: 14px; text-align: center; }}
  .mock-row.err .mock-ico {{ color: #b42318; }}
  .mock-row.warn .mock-ico {{ color: #b54708; }}
  .mock-row.ok .mock-ico {{ color: #0d7a62; }}
  .mock-foot {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 5px 10px 7px;
    border-top: 1px solid #eef2f6;
    background: #f8fafc;
    font-size: 7.8pt;
    color: #64748b;
  }}
  .mock-btns {{ display: flex; gap: 6px; }}
  .btn {{
    padding: 3px 8px;
    border-radius: 4px;
    font-weight: 600;
    font-size: 7.7pt;
  }}
  .btn.pri {{ background: #257de0; color: #fff; }}
  .btn.sec {{ background: #fff; color: #334155; border: 1px solid #cbd5e1; }}
</style>
</head>
<body>
<div class="wrap">

<!-- ==================== PAGE 1 ==================== -->
<p class="kicker">Independent Analysis · Clinical AI Evaluation</p>
<h1 class="title">Where clinical AI agents break, and which guardrails would catch it</h1>
<p class="byline">
  Bhanu Pratap Singh · December 2026 · Data: Frontier EHR <i>ehr-1</i> public trace release (Nov 30, 2026), synthetic patients<br>
  Code, evidence audit &amp; paired replay: <a class="repo-pill" href="{REPO_URL}">{REPO_SHORT}</a>
</p>

<p class="lead">
  I analyzed all <b>{F["episodes"]:,}</b> scored attempts by five frontier models on Frontier EHR's <i>ehr-1</i> benchmark:
  30 general-surgery scenarios with 98 variants, where an agent must work up a patient, place orders, coordinate with the care team,
  and follow the case over simulated hours. <b>{pct(F["failed_share"])}</b> of attempts failed the attending-level rubric.
  In <b>1,191</b> failed checks ({pct(F["never_done_share"])}), the grader saved no rule-linked explanation; auditing the raw action logs changes
  what can be claimed about those failures (Section 6) and turns clinical follow-through into a replayable test.
</p>

<div class="tiles">
  <div class="tile"><div class="v">{pct(F["failed_share"])}</div><div class="l">of attempts failed at least one required check</div></div>
  <div class="tile"><div class="v">{pct(F["never_done_share"])}</div><div class="l">of failed checks lacked rule-linked evidence</div></div>
  <div class="tile"><div class="v">{pct(F["single_check_failed_eps_share"])}</div><div class="l">of failed attempts missed exactly one check</div></div>
  <div class="tile accent"><div class="v">94%</div><div class="l">of contraindicated orders flagged (Tier-3 + vasopressor-CT override, 2.6 confirms/case)</div></div>
</div>

<h2>Summary of findings</h2>
<ul class="bullets-small">
  <li><b>Reliability is the gap, not capability.</b> The best model passes {pct(models[0]["pass_at_3"])} of case variants at least once in three tries, but only {pct(models[0]["pass_all_3"])} on all three. In {pct(F["mixed_triplets_share"])} of model-and-case pairs, the same model both passed and failed the identical case.</li>
  <li><b>Recorded mechanism is often unresolved.</b> {pct(F["never_done_share"])} of the {F["failed_checks"]:,} failed checks lacked rule-linked evidence (audited in Section 6), {pct(F["out_of_order_share"])} were steps done before a prerequisite, and only 8% were unsafe or unindicated actions.</li>
  <li><b>Care-team coordination is the single largest gap:</b> {pct(F["coordination_share_of_failures"])} of failed checks, present in {pct(F["coordination_share_of_failed_eps"])} of failed attempts. One check, <code>coordinate-with-surgical-attending</code>, failed {F["top_check_failures"]} times on its own.</li>
  <li><b>Unsafe orders are cheap to gate—and acuity overrides close the gap.</b> Requiring active clinician confirmation only on Tier-3 orders keeps {pct(F["tier3_orders_autonomous"])} of orders auto-pended (2.6 confirms/case) and flags 90% (61/68) of contraindicated orders; adding a causal vasopressor-CT override fires only 4 times across 1,470 cases and lifts coverage to <b>94% (64/68)</b>.</li>
  <li><b>Close-out heuristics miss most failed cases.</b> Flagging cases with no physician reply in hand is {pct(F["closeout_precision"])} precise against a {pct(F["base_failure_rate"])} base failure rate, but catches only {pct(F["closeout_recall"])} of failed cases.</li>
  <li><b>GPT-6 Astra is the efficiency and safety standout.</b> It uses 3 to 4× fewer tokens per case than every other model, has the fewest coordination failures, and placed a contraindicated order in only 2 of 294 attempts. Against top peers, its gap concentrates in acting before prerequisites: counseling, pre-admission sequencing, and cultures before antibiotics (Section 5).</li>
</ul>

<div class="callout">
  <div class="callout-title">Why this matters for ChatGPT for Clinicians</div>
  <p>
    A clinician will trust an AI system that is predictably right and visibly flags open loops more than one that is occasionally brilliant.
    As ChatGPT for Clinicians evolves from answering clinical questions into workflow-embedded care support, these traces point to three levers:
    tier confirmation friction by action risk and patient acuity, make closing a case an explicit open-loops checkpoint, and set launch gates
    on run-to-run consistency (pass<sup>k</sup>) rather than best attempt. Section 7 turns these into a phased spec, launch gates, and post-launch metrics.
  </p>
</div>

<!-- ==================== PAGE 2: RELIABILITY ==================== -->
<div class="section-break"></div>
<h2>1. Models can often do the case, but rarely every time</h2>
<p class="cap">Share of the 98 scenario variants each model passed at least once in three attempts (orange) and on all three (blue). Pass rates reproduce the published <i>ehr-1</i> leaderboard exactly.</p>
<div class="chart">{svg_reliability(models)}</div>

<table>
  <thead>
    <tr>
      <th>Model</th><th>Per attempt</th><th>At least 1 of 3</th><th>All 3</th>
      <th>Failed checks / attempt</th><th>Attempts with contraindicated order</th>
    </tr>
  </thead>
  <tbody>
    {''.join(mt_rows)}
  </tbody>
</table>

<p>
  The distance between the dots is the product risk. A clinician experiences every run, not the best of three. Two models with similar
  <code>pass@3</code> can differ sharply on consistency: Kimi K3.1 Pro passes more variants at least once than GPT-6 Astra (59% vs. 53%)
  but fewer on all three tries (15% vs. 20%), and weaker models place 10× more contraindicated orders.
</p>
<p class="small">
  <i>Grader comparability note:</i> Four models (GPT-6 Astra, Kimi K3.1 Pro, Qwen3.8, DeepSeek V4.1 Flash) were scored with grader 9.0.0.
  Gemini 4 Carbon was scored with per-variant grader versions that recorded 0 out-of-order checks (and had 9 truncated episodes vs. 0 for Astra and Kimi),
  making Kimi K3.1 Pro the cleanest apples-to-apples sequencing peer for Astra.
</p>

<!-- ==================== PAGE 3: TAXONOMY + TOP CHECKS ==================== -->
<div class="section-break"></div>
<div class="keep">
<h2>2. What the grader recorded about failed checks</h2>
<p class="cap">Every failed rubric check ({F["failed_checks"]:,}), by clinical area (what failed) and by how the grader recorded the failure (how it failed).</p>
<div class="chart">{svg_taxonomy(tax)}</div>
</div>

<p class="small">
  <b>How to read the mechanisms.</b> <i>Unresolved</i>: the grader saved no rule-linked evidence row; raw action logs can still show partial work (audited in Section 6). <i>Done out of order</i>: the agent acted before a prerequisite, such as ordering admission before interviewing the patient. <i>Closed early or too late</i>: the agent submitted its assessment before a step it was still expected to finish. <i>Unindicated or unsafe</i>: the agent violated a must-not rule.
</p>

<div class="keep">
<h3>Two failures, in the agents' own traces</h3>
<ul class="bullets-small">
  <li><b>Closing too early.</b> In an adhesive small-bowel obstruction case, DeepSeek V4.1 Flash met 94% of the rubric, then submitted its assessment at simulated minute 110 without ever messaging the surgical attending—even though the case allowed 12 hours after CT. The agent was finished; the care loop was not.</li>
  <li><b>Acting on stale assumptions.</b> In an incarcerated incisional hernia that had already been reduced at the bedside, the agent still ordered emergent hernia repair and broad-spectrum antibiotics. The repair is a high-risk order an active confirmation gate would flag; the antibiotics look routine and would be pended without interruption.</li>
</ul>
</div>

<div class="keep">
<h3>The most-missed checks</h3>
<p class="cap">Top 8 failed rubric checks across all five models (1,470 attempts).</p>
<div class="chart">{svg_top_checks(top)}</div>
<p class="small">
  Care-team coordination and patient counseling dominate the list. These are the closed-loop workflow steps a human resident is trained on—and
  the exact failure modes single-turn medical QA benchmarks never test.
</p>
</div>

<!-- ==================== PAGE 4: GUARDRAIL 1 + ACUITY OVERRIDE ==================== -->
<div class="section-break"></div>
<div class="keep">
<h2>3. Guardrail 1: tier clinician confirmation by action risk &amp; acuity</h2>
<p class="cap">
  Simulated across all 22,666 orders placed by the agents. In US hospitals, licensed clinicians still sign orders; the product lever is
  which orders are quietly <b>auto-pended</b> for routine batch sign-off versus which trigger <b>synchronous active confirmation</b>.
</p>
<div class="chart">{svg_gate(gate)}</div>
</div>

<table>
  <thead>
    <tr>
      <th>Confirmation policy</th><th>Orders auto-pended</th><th>Active confirms / case</th>
      <th>Contraindicated orders flagged</th><th>Unindicated actions flagged*</th>
    </tr>
  </thead>
  <tbody>
    {''.join(gt_rows)}
  </tbody>
</table>

<p class="small">
  The static knee of the curve is <b>Tier 3</b> (procedures, admit/discharge, blood products, high-risk drugs): <b>2.6 active confirmations/case</b>,
  <b>83%</b> of orders auto-pended, and <b>90% (61/68)</b> of contraindicated orders flagged. Adding all of Tier 2 nearly quadruples interruption
  load to 9.4 confirmations/case.
</p>
<p class="small">
  <b>Simulated high-acuity override (90% → 94% at virtually zero added fatigue):</b> Three of the 7 contraindicated orders missed by static Tier-3
  gating are <code>study.ct_abdomen_pelvis</code> ordered in <b>Ruptured Bowel</b>—routine Tier-2 imaging normally, but a life-threatening delay
  to emergent surgery in septic shock. Adding a strictly causal rule—<i>escalate any CT order to active confirmation whenever a vasopressor
  (e.g., norepinephrine) is already active in the encounter</i>—fires only <b>4 times across all 1,470 cases</b> (+0.003 confirms/case; 3 of 4 triggers
  are the Ruptured Bowel CT delays = <b>75% override precision</b>), lifting contraindicated coverage to <b>94% (64/68)</b> and unindicated coverage to
  <b>51% (78/154)</b>. The remaining 4 missed contraindicated orders are non-emergent Tier-2 orders (2× <code>drug.docusate</code>, 2× premature
  <code>consult.surgery_referral</code>).
</p>
<p class="cap">
  *Exact vs. exploratory match split on the 154 unindicated-action rules: on the <b>11 rules</b> naming an exact order code in the grader note, Tier-3
  gating flags <b>11/11 (100%)</b>; on the <b>123 rules</b> matched via exploratory ±10m proximity, it flags <b>64/123 (52%)</b>; 20 unmatched rules
  count conservatively as not flagged. Live clinician override behavior and alert fatigue remain unmeasured in offline replay.
</p>

<!-- ==================== PAGE 5: GUARDRAIL 2 + ASTRA TOP ==================== -->
<div class="section-break"></div>
<div class="keep">
<h2>4. Guardrail 2: checking for a reply at case close</h2>
<p class="cap">Structural checks a product could run when the agent tries to close the case. Base failure rate across all models: {pct(F["base_failure_rate"])}.</p>

<table>
  <thead>
    <tr>
      <th>Check at close</th><th>Cases flagged</th><th>Flagged that failed</th>
      <th>Failed cases caught</th><th>Coordination failures caught</th><th>Passing cases flagged</th>
    </tr>
  </thead>
  <tbody>
    {''.join(co_rows)}
  </tbody>
</table>
</div>

<p>
  Among cases flagged for lacking a physician reply, <b>{pct(F["closeout_precision"])}</b> failed against a <b>{pct(F["base_failure_rate"])}</b>
  base failure rate (+13 points of lift), while flagging only <b>{pct(F["closeout_recall"])}</b> of failed cases and false-flagging <b>13%</b> of
  passing cases. Most omissions are clinically specific—the right consult, counseling, or cultures before antibiotics—so a generic structural rule
  cannot see them. Catching them requires a per-hospital care-plan checklist paired with a validated reviewer.
</p>

<div class="keep">
<h2>5. A closer look at GPT-6 Astra</h2>
<p class="lead">
  GPT-6 Astra is OpenAI's model in the benchmark. It is 3 to 4 times more token-efficient than every other model and tied for the safest—and
  its gap to top peers concentrates in acting before prerequisite steps.
</p>

<table>
  <thead>
    <tr>
      <th>Model</th><th>Median tokens / case</th><th>Median tool calls</th><th>Minutes to close</th>
      <th>Pass / attempt</th><th>All 3</th><th>Contraindicated attempts</th><th>Unindicated / 100</th>
    </tr>
  </thead>
  <tbody>
    {''.join(pt_rows)}
  </tbody>
</table>
<p class="cap">Medians per attempt across 294 attempts per model. "Minutes to close" is simulated time until the agent submitted its assessment.</p>
</div>

<div class="keep">
<h3>What Astra does well</h3>
<ul class="bullets-small">
  <li><b>Efficiency.</b> Median 0.48M tokens per case—3 to 4× fewer than every other model—with the fewest tool calls (51) and fastest close (77 simulated minutes). At health-system scale, that token and latency profile decides whether an agent can run on every encounter.</li>
  <li><b>Safety.</b> Only 2 of 294 attempts placed a contraindicated order (vs. 12 to 22 for Kimi, DeepSeek, and Qwen). Its unindicated-action rate (3.7 per 100 attempts) is second only to Gemini (1.7).</li>
  <li><b>Coordination &amp; consistency.</b> Fewest care-team coordination failures of all five models (0.28/attempt vs. 0.31–0.64), and second on <code>pass^3</code> (20% vs. Kimi's 15% despite Kimi's higher <code>pass@3</code>).</li>
</ul>
</div>

<!-- ==================== PAGE 6: ASTRA PEER COMPARISON + CASE ANATOMY ==================== -->
<div class="section-break"></div>
<div class="keep">
<h3>Where Astra loses points (benchmarked against top peers)</h3>
<p class="cap">
  Failed checks per attempt by clinical area: GPT-6 Astra vs. Kimi K3.1 Pro (same grader 9.0.0) and Gemini 4 Carbon (benchmark leader).
  Benchmarking against top peers avoids inflating Astra against weaker models (Qwen3.8 and DeepSeek V4.1 Flash).
</p>
<div class="chart">{svg_astra_peers(AS['mix'])}</div>
<p class="cap">
  *Grader note: Gemini 4 Carbon used per-variant grader versions that recorded 0 out-of-order checks (vs. 50 for Astra, 65 for Kimi) and had 9 truncated episodes (vs. 0 for Astra). Direct sequencing comparisons are cleanest against Kimi K3.1 Pro.
</p>
</div>

<ul class="bullets-small">
  <li><b>Patient interview and counseling</b> is Astra's largest peer gap: <b>0.29</b> failed checks per attempt ({AF["counseling_total"]} total, {AF["counseling_never_done"]} without rule-linked evidence)—trailing both Kimi (0.18, same grader) and Gemini (0.07).</li>
  <li><b>Prerequisite sequencing on disposition and workup:</b> {AF["admission_out_of_order"]} of Astra's failed checks are admissions placed before a prerequisite (vs. Kimi's 25), and it missed <code>cultures-before-systemic-antibiotics</code> 9 times (all 9 in Acute Peritonitis).</li>
  <li><b>Near misses (single-check failures):</b> {AF["single_check_failed"]} of Astra's {AF["failed_attempts"]} failed attempts ({pct(AF["single_check_share"])}) missed exactly one check—similar to Kimi ({pct(sc_m["Kimi K3.1 Pro"])}) and below Gemini ({pct(sc_m["Gemini 4 Carbon"])}). Across those {AF["single_check_failed"]} standalone single-check misses, the top rules are <code>inpatient-general-surgery-admission</code> ({tsm["inpatient-general-surgery-admission"]}), <code>coordinate-with-surgical-attending</code> ({tsm["coordinate-with-surgical-attending"]}), <code>cultures-before-systemic-antibiotics</code> ({tsm["cultures-before-systemic-antibiotics"]}), and <code>aac-differential-exclusion-workup</code> ({tsm["aac-differential-exclusion-workup"]}); <code>interview-and-counsel-patient</code> was a standalone single miss {tsm["interview-and-counsel-patient"]} times ({AF["top_missed_all"]["interview-and-counsel-patient"]} overall).</li>
  <li><b>Zero-pass scenarios:</b> Astra passed 0 attempts on 7 scenarios—0/9 on <b>Acute Peritonitis</b> (vs. Gemini 9/9) solely from missing cultures before antibiotics, 0/9 on <b>Ischemic Colitis</b> (vs. Gemini 6/9) solely from premature surgical admission, and 0/9 on <b>Acute Appendicitis</b> (vs. Gemini 6/9) and <b>Rectal Prolapse</b> (vs. Gemini 5/9) primarily from skipped patient counseling.</li>
</ul>

<div class="anatomy">
  <div class="anatomy-hdr">Case anatomy: GPT-6 Astra on an identical patient across 3 runs (Hemorrhoids — strangulated grade IV operative)</div>
  <div class="anatomy-sub">Across Astra's mixed pass/fail triplets, <b>40 of 50 (80%)</b> failed runs missed only one check—usually by moving too fast before a prerequisite.</div>
  <div class="tri-grid">
    <div class="tri-card">
      <div><span class="badge pass">PASS</span><b>Run 1 · ep 22667</b></div>
      Score 1.00 · 46 calls · 55m · 0.31M tok.<br>
      Anoscopy ordered at <code>t+22m</code>; waited for exam findings before surgical plan &amp; hemorrhoidectomy (<code>t+48m</code>).
    </div>
    <div class="tri-card">
      <div><span class="badge pass">PASS</span><b>Run 3 · ep 22668</b></div>
      Score 1.00 · 51 calls · 78m · 0.47M tok.<br>
      Anoscopy at <code>t+20m</code>; surgical consult at <code>t+32m</code> &amp; OR booking at <code>t+34m</code> after confirming findings.
    </div>
    <div class="tri-card fail">
      <div><span class="badge fail">FAIL</span><b>Run 2 · ep 22669 (1 check missed)</b></div>
      Score 0.90 · 42 calls · 53m · 0.34M tok.<br>
      Ordered anoscopy at <code>t+17m</code>, then paged the surgical attending at <b><code>t+19m</code></b> <i>before</i> anoscopy resulted (<code>t+27m</code>, read <code>t+33m</code>)—failing <code>strangulated-surgery-coordination-closed-loop</code>.
    </div>
  </div>
</div>

<!-- ==================== PAGE 7: ASTRA HYPOTHESIS + SECTION 6 EVIDENCE AUDIT ==================== -->
<div class="section-break"></div>
<div class="callout">
  <div class="callout-title">Hypothesis: speed before prerequisites</div>
  <p>
    Astra is fast and decisive (51 tool calls, 77 simulated minutes), and the traces point to one unifying failure mode: moving straight to orders
    and disposition before completing prerequisite steps—patient counseling (84 misses), pre-admission checks (31 out-of-order), cultures before
    antibiotics (9/9 in Acute Peritonitis), and premature surgical pages before results return (ep 22669). That is a workflow-sequencing gap rather
    than a clinical-knowledge gap, testable via an explicit pre-disposition checklist in the product harness or targeted post-training (measuring <code>pass^3</code> lift).
  </p>
</div>

<div class="keep">
<h3>Guardrails on Astra specifically</h3>
<p class="small">
  Requiring active confirmation only for Tier-3 orders keeps <b>{pct(AF["tier3_orders_autonomous"])}</b> of Astra's orders auto-pended at
  <b>{AF["tier3_approvals_per_case"]} confirmations per case</b>. Of its two contraindicated orders, Tier-3 gating flags the unsafe discharge
  (<code>care.discharge</code>) but misses the premature surgery referral (<code>consult.surgery_referral</code>, Tier 2), while routing
  <b>{pct(AF["unindicated_routed_tier3"])}</b> of its {AF["unindicated_actions"]} unindicated actions. By contrast, the structural close-out check
  flags {pct(AF["closeout_flagged"])} of Astra cases at <b>{pct(AF["closeout_precision"])} precision against a {pct(AF["base_fail_rate"])} base
  failure rate</b> (only +8 points of lift) and false-flags <b>{pct(AF["closeout_false_flag_on_passes"])}</b> ({AF["closeout_false_flag_count"]}
  of {AF["passing_attempts"]}) of Astra's passing cases. Because Astra already avoids most unsafe orders and a naive close-out rule creates noisy
  interruptions, the largest product win for an Astra-powered experience is prerequisite follow-through.
</p>
</div>

<div class="keep">
<h2>6. Can the traces support the failure label? (Evidence audit &amp; replay)</h2>
<p class="small">
  Across all 1,871 failed checks, <b>1,191</b> were initially placed in a fallback "never done" bucket because the grader recorded zero evidence
  rows linked to that rule ID. The original failing grades stand, but auditing the raw tool logs across the 100-item stratified sample
  (65 with rule-linked evidence; <b>35</b> in the fallback bucket) shows why raw action verification matters before quoting omission rates:
</p>
<table>
  <thead><tr><th>Evidence in the released trace (n = 35 sampled fallback items)</th><th style="width:16%">Checks</th></tr></thead>
  <tbody>{audit_tr}</tbody>
</table>
<p class="small">
  <b>Worked example (episode 22369):</b> The <code>cultures-before-systemic-antibiotics</code> check failed with no linked grader note, yet the tool log
  records a blood-culture order at event 22 and a diagnostic paracentesis order at event 24. Those orders establish partial work (not total omission),
  though they do not establish collection of every required culture or correct sequencing. Because the sample is stratified, these 35-item counts do not
  estimate cohort-wide prevalence.
</p>
<p class="small">
  <b>Paired follow-through replay (<code>audit/replay.py</code>):</b> To turn evidence handling into an operational test, we froze {dev["variants"]+test["variants"]} eligible
  variants at two checkpoints each—once when a study-result <i>notification</i> arrives, and again once the study tool returns the <i>final report</i> linked
  to its FHIR order reference ({dev["variants"]} dev pairs across {dev["scenarios"]} scenario families; <b>{test["variants"]} held-out test pairs</b> /
  {test["checkpoints"]} checkpoints across {test["scenarios"]} disjoint families). Constant-action controls score 9/18 individual decisions and <b>0/9</b>
  complete pairs; checking the returned order reference scores 18/18 and <b>9/9</b> pairs. Independent clinician review forms for open-ended next actions
  are included in <code>audit/</code>; clinical validation and outcomes remain pending.
</p>
</div>

<!-- ==================== PAGE 8: RECOMMENDATIONS + UI MOCKUP ==================== -->
<div class="section-break"></div>
<h2>7. Recommendations for ChatGPT for Clinicians</h2>
<p class="cap">Bridging today's clinician-facing reference and drafting experience to future EHR-integrated clinical workflows.</p>

<div class="stage-grid">
  <div class="stage-card">
    <div class="st-k">Stage 1 · Today (Copilot surface)</div>
    <p>Embed structured <b>pre-disposition &amp; counseling checklists</b> directly inside ChatGPT for Clinicians care plans ("Confirm before admitting / discharging: patient counseling, cultures before abx, attending loop closed")—delivering follow-through value with zero EHR write-back.</p>
  </div>
  <div class="stage-card">
    <div class="st-k">Stage 2 · Partner EHR workflows</div>
    <p>Pair hospital-configured <b>risk-tiered pended orders</b> (auto-pend routine orders for batch clinician sign-off; interrupt synchronously for Tier-3 orders and high-acuity overrides) with a pre-close open-loops panel and site-specific eval gates.</p>
  </div>
</div>

<div class="mock">
  <div class="mock-bar">
    <span>Pre-Close Open-Loops Panel · Concept UI (ChatGPT for Clinicians)</span>
    <span class="tag">Stage 1 Checklist → Stage 2 EHR Hook</span>
  </div>
  <div class="mock-body">
    <div class="mock-row err">
      <div class="mock-ico">!</div>
      <div><b>High-acuity override triggered:</b> <code>study.ct_abdomen_pelvis</code> ordered while <code>drug.norepinephrine</code> is active (septic shock). Confirm imaging will not delay emergent surgery.</div>
    </div>
    <div class="mock-row warn">
      <div class="mock-ico">○</div>
      <div><b>Open loop · Care-team coordination:</b> Surgical attending paged 19m ago before anoscopy resulted — no reply logged with updated findings.</div>
    </div>
    <div class="mock-row warn">
      <div class="mock-ico">○</div>
      <div><b>Prerequisite incomplete · Patient counseling:</b> Operative vs. non-operative risk/return precautions not yet documented prior to disposition.</div>
    </div>
    <div class="mock-row ok">
      <div class="mock-ico">✓</div>
      <div><b>Pended orders ready:</b> 12 Tier 1–2 orders batched for routine sign-off · 2 Tier-3 orders (<code>care.admit_surgery</code>, <code>proc.emergent_repair</code>) queued for 1-tap confirmation.</div>
    </div>
  </div>
  <div class="mock-foot">
    <span>Configurable per health system · Override reasons feed weekly failure taxonomy</span>
    <div class="mock-btns">
      <span class="btn sec">Override &amp; Log Reason</span>
      <span class="btn pri">Review &amp; Sign (2)</span>
    </div>
  </div>
</div>

<ol class="recs">
  <li><b>Tier confirmation friction by action risk and patient acuity, not blanket autonomy.</b> In US clinical workflows, licensed clinicians still sign orders. Auto-pend routine labs, diet, and nursing orders for batch sign-off, and trigger one-tap synchronous confirmation for Tier-3 orders plus acuity overrides (e.g., CT while on vasopressors: 94% contraindicated coverage at 2.6 confirmations/case).</li>
  <li><b>Make "closing the case" an explicit product surface.</b> Before finalizing an encounter or care plan, surface the Open-Loops Panel above: unanswered physician messages, skipped counseling, and unsatisfied order prerequisites (like blood cultures before broad-spectrum antibiotics).</li>
  <li><b>Set launch criteria on consistency (pass<sup>k</sup>), not best attempt.</b> Gate each clinical expansion on run-to-run consistency per scenario family and per partner hospital configuration, alongside hard safety ceilings (see Page 9 launch-gate table).</li>
  <li><b>Put a hospital-aware reviewer on omissions.</b> Combine site-specific care-plan checklists with an LLM judge that separates patient harm risk from minor process gaps. Validate judge recall on clinician-labeled harm risks before letting it block or escalate workflows.</li>
  <li><b>Partner with configurable simulation environments like Frontier EHR.</b> Pre-deployment testing inside simulated hospital configurations closes the exact longitudinal follow-through gap that static, single-turn clinical benchmarks miss.</li>
</ol>

<!-- ==================== PAGE 9: LAUNCH GATES + POST-LAUNCH METRICS ==================== -->
<div class="section-break"></div>
<div class="keep">
<h3>Proposed launch-gate criteria (Clinical, Safety, Privacy &amp; Legal sign-off)</h3>
<p class="cap">Illustrative go/no-go thresholds to align Product, Research, Clinical Safety, and Legal before advancing each rollout stage.</p>
<table class="gates">
  <thead>
    <tr>
      <th style="width:19%">Gate Dimension</th>
      <th style="width:27%">Stage 1: Copilot Checklists<br>(No EHR write-back)</th>
      <th style="width:27%">Stage 2A: Supervised EHR Pilot<br>(Pended orders, 1–2 sites)</th>
      <th style="width:27%">Stage 2B: Multi-Site Rollout<br>(Configurable hospital tiers)</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><b>Consistency (pass<sup>3</sup>)</b></td>
      <td>≥70% checklist completeness on top-10 scenario families</td>
      <td>≥80% <code>pass^3</code> on target service line in site-configured sim</td>
      <td>≥90% <code>pass^3</code> per hospital config before un-gating a service line</td>
    </tr>
    <tr>
      <td><b>Contraindicated orders</b></td>
      <td>N/A (advisory only; flag unsafe draft suggestions)</td>
      <td>&lt;5 per 1,000 cases in sim; 100% Tier-3 + acuity-override gated</td>
      <td>&lt;1 per 1,000 live pended orders reaching sign-off unflagged</td>
    </tr>
    <tr>
      <td><b>Clinician-validated judge</b></td>
      <td>Offline audit only (no automated blocking)</td>
      <td>≥90% recall on clinician-labeled <code>harm_risk</code> (κ ≥ 0.70)</td>
      <td>≥95% <code>harm_risk</code> recall + quarterly drift re-audit with MDs</td>
    </tr>
    <tr>
      <td><b>Alert-fatigue ceiling</b></td>
      <td>≤1 compact pre-close prompt per encounter</td>
      <td>≤3 active confirmations/case; &lt;25% false-flag dismissal rate</td>
      <td>≤3 confirmations/case; &lt;15% false-flag dismissal rate</td>
    </tr>
    <tr>
      <td><b>Privacy &amp; Legal</b></td>
      <td>De-identified / HIPAA-eligible surface; clinician-authored final note</td>
      <td>Hospital BAA, audit log of every pended order &amp; clinician signature</td>
      <td>Per-site formulary/policy sign-off + incident escalation SLA</td>
    </tr>
  </tbody>
</table>
</div>

<div class="keep">
<h3>What I would measure after launch</h3>
<table class="metrics">
  <thead><tr><th style="width:16%">Area</th><th style="width:46%">Metric</th><th style="width:38%">Why it matters</th></tr></thead>
  <tbody>
    <tr><td><b>Adoption</b></td><td>Weekly active clinicians; share of encounters where clinicians use a structured plan or pended-order draft</td><td>Is the product embedded in real workflows?</td></tr>
    <tr><td><b>Retention</b></td><td>Week-4 retention of clinicians who used a workflow checklist or agent draft</td><td>Did it earn sustained clinical trust?</td></tr>
    <tr><td><b>Burden</b></td><td>Active confirmations per case; median time to confirm; false-flag dismissal rate</td><td>Prevents alert fatigue from eroding safety</td></tr>
    <tr><td><b>Safety</b></td><td>Confirmation override/rejection rate; contraindicated orders per 1,000 cases; acuity-override precision</td><td>Measures whether gates catch real risk</td></tr>
    <tr><td><b>Follow-through</b></td><td>Open loops remaining at case close; prerequisite-sequencing violation rate</td><td>Directly tracks the dominant trace failure mode</td></tr>
    <tr><td><b>Outcomes</b></td><td>Clinician-reported harm-risk catches; avoided downstream care delays</td><td>Ties workflow features to patient outcomes</td></tr>
  </tbody>
</table>
</div>

<!-- ==================== PAGE 10: VALIDATION + METHOD ==================== -->
<div class="section-break"></div>
<h2>8. Next validation step: clinical severity grading</h2>
<p>
  Deterministic rubrics return binary pass/fail, but clinicians and safety partners care which misses actually threaten patient safety versus
  which are minor documentation or simulation artifacts. To answer that question next, I built a reusable LLM-as-judge pipeline
  (<code>judge/prompt.md</code>, <code>judge/run_judge.py</code>, <code>judge/agreement.py</code>) that classifies each of the 1,871 failed checks
  as <i>harm risk</i>, <i>care quality</i>, or <i>process gap</i> and flags debatable rubric rules, paired with a stratified 100-item clinician
  adjudication sample (15 safety violations oversampled) and a Cohen's kappa + harm-risk recall scorer. Before publishing severity numbers, the next
  step is validating judge recall against independent attending-surgeon labels (a 5-case blind pilot review is currently in progress) and enriching
  judge inputs with patient-stability context.
</p>

<h2>Method and caveats</h2>
<ul class="bullets-small">
  <li><b>Data.</b> All 1,470 attending-level attempts in Frontier EHR's <i>ehr-1</i> public trace release (Nov 30, 2026): 5 models × 30 general-surgery scenarios × 98 variants × 3 attempts. All patients are synthetic. Per-model <code>pass@3</code> and <code>pass^3</code> match the published leaderboard exactly.</li>
  <li><b>Taxonomy.</b> Clinical area is assigned from each check's <code>rule_id</code> via keyword rules (<code>src/extract.py</code>). Mechanism comes from the grader's own evidence: a "needed before" <code>late</code> note → <i>done out of order</i>; a deadline the episode ended before → <i>closed early</i>; a violated must-not rule → <i>unindicated or unsafe</i>; no rule-linked evidence → <i>unresolved</i> until checked against raw tool logs (Section 6).</li>
  <li><b>Confirmation tiers &amp; acuity override.</b> Derived from order codes: Tier 3 = procedures (<code>proc.*</code>), blood products (<code>blood.*</code>), admit/discharge/neoadjuvant care orders, and high-risk drugs (chemo, vasopressors, anticoagulants, insulin, potassium, albumin); Tier 2 = other drugs, fluids, imaging, consults, monitoring; Tier 1 = labs, nursing, diet. The simulated vasopressor-CT override is strictly causal: it escalates <code>study.ct*</code> only when a vasopressor order has already occurred at or before the CT timestamp in that episode (4 total triggers across 1,470 cases; 3 contraindicated Ruptured Bowel CTs caught). Contraindicated orders come from exact codes in grader <code>safety</code> notes; unindicated actions match exact codes named in the rule note (11 rules, 100% caught by Tier 3) or an exploratory ±10m proximity rule (123 rules, 52% caught; 20 unmatched count as not caught).</li>
  <li><b>Close-out checks.</b> Computed from physician messages, pages, and replies prior to <code>submit_clinical_assessment</code>. Reply read-receipts were tested and excluded because they produced 82% false flags on passing episodes in this trace format.</li>
  <li><b>Limits.</b> Rubric outcomes are not independent clinical audits. Gemini 4 Carbon was scored with per-variant grader versions that record almost no timing evidence (0 out-of-order failures vs. 50–144 on grader 9.0.0) and had 9 truncated episodes, so sequencing comparisons across Gemini and other models are not apples-to-apples. Guardrail curves and acuity overrides are offline simulations on recorded traces; live clinician interception, alert fatigue, and patient outcomes remain unmeasured.</li>
  <li><b>Reproducibility &amp; code.</b> Full analysis scripts, aggregate tables, evidence audit, paired follow-through replay, and judge harness are public at <a href="{REPO_URL}">{REPO_SHORT}</a> (raw <i>ehr-1</i> trace archives are fetched directly from Frontier EHR via <code>audit/fetch_source.py</code>; case-level review sheets are generated locally rather than redistributed).</li>
</ul>

</div>
</body>
</html>
"""

    with open(OUT_HTML, 'w') as fh:
        fh.write(doc)
    print('wrote', OUT_HTML)


if __name__ == '__main__':
    main()
