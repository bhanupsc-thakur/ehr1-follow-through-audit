"""Build standalone HTML report (inline vector SVGs, zero external dependencies)
structured for the OpenAI Healthcare team (Product, Research/Post-Training,
Clinical Safety, and Partnerships):

  Page 1: Executive Summary (GPT-6 Astra + ChatGPT for Clinicians lens + GitHub link)
  Page 2: Sec 1 — Where GPT-6 Astra stands today (unified Leaderboard, Efficiency & Safety)
  Page 3: Sec 2 — Inside GPT-6 Astra's failure modes (Peer chart + Case Anatomy)
  Page 4: Sec 3 — Closing Astra's gap (Counterfactual Lift + 7 Zero-Pass Ownership + Compute Headroom)
  Page 5: Sec 4 — Cohort failure taxonomy across all 1,470 attempts
  Page 6: Sec 5 — Guardrail 1: Risk- & acuity-tiered confirmation (+ Vasopressor-CT override + Astra readout)
  Page 7: Sec 6 — Guardrail 2 (Close-out check) & Raw-trace Evidence Audit + Paired Replay
  Page 8: Sec 7 — Product Spec for ChatGPT for Clinicians (Stage 1 -> Stage 2 + Open-Loops Panel UI)
  Page 9: Sec 8 — Astra-Calibrated Launch Gates & Post-Launch Metrics
  Page 10: Sec 9 — Clinical Severity Validation & Methods / Caveats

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
C_BLUE_LT = '#93c5fd'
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
    W, row_h = 660, 30
    ml, mr, mt, mb = 152, 36, 10, 28
    H = mt + mb + len(rows) * row_h
    x_pad = 24
    pw = W - ml - mr - x_pad
    sx = lambda v: ml + x_pad + v * pw

    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Model pass all 3 vs pass at least 1 of 3">']
    for tick in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
        x = sx(tick)
        parts.append(f'<line x1="{x:.1f}" y1="{mt}" x2="{x:.1f}" y2="{H-mb}" stroke="{GRID}" stroke-width="1"/>')
        parts.append(f'<text x="{x:.1f}" y="{H-mb+14}" text-anchor="middle" font-size="9.8" fill="{MUTED}">{int(tick*100)}%</text>')

    for i, r in enumerate(rows):
        y = mt + i * row_h + row_h / 2
        xa, xb = sx(r['pass_all_3']), sx(r['pass_at_3'])
        is_astra = (r['model'] == 'GPT-6 Astra')
        if is_astra:
            parts.append(f'<rect x="4" y="{y-row_h/2+2:.1f}" width="{W-8}" height="{row_h-4:.1f}" rx="3" fill="#f3f6fb"/>')
        bold = ' font-weight="700"' if is_astra else ''
        parts.append(f'<text x="{ml-8}" y="{y+3.5:.1f}" text-anchor="end" font-size="10.8" fill="{INK}"{bold}>{esc(r["model"])}</text>')
        parts.append(f'<line x1="{xa:.1f}" y1="{y:.1f}" x2="{xb:.1f}" y2="{y:.1f}" stroke="#bdbdbd" stroke-width="2.2"/>')
        parts.append(f'<circle cx="{xa:.1f}" cy="{y:.1f}" r="5.2" fill="{C_BLUE}" stroke="#fff" stroke-width="1.5"/>')
        parts.append(f'<circle cx="{xb:.1f}" cy="{y:.1f}" r="5.2" fill="{C_ORANGE}" stroke="#fff" stroke-width="1.5"/>')
        parts.append(f'<text x="{xb+9:.1f}" y="{y+3.5:.1f}" font-size="10" fill="{INK}"{bold}>{pct(r["pass_at_3"])}</text>')
        parts.append(f'<text x="{xa-9:.1f}" y="{y+3.5:.1f}" text-anchor="end" font-size="10" fill="{INK}"{bold}>{pct(r["pass_all_3"])}</text>')

    lx, ly = W - 182, H - mb - 34
    parts.append(f'<circle cx="{lx}" cy="{ly}" r="4.2" fill="{C_BLUE}"/><text x="{lx+10}" y="{ly+3.5}" font-size="9.8" fill="{MUTED}">Passed all 3 (pass^3)</text>')
    parts.append(f'<circle cx="{lx}" cy="{ly+17}" r="4.2" fill="{C_ORANGE}"/><text x="{lx+10}" y="{ly+20.5}" font-size="9.8" fill="{MUTED}">Passed ≥1 of 3 (pass@3)</text>')
    parts.append('</svg>')
    return '\n'.join(parts)


def svg_astra_peers(mix):
    rows = sorted(mix, key=lambda r: -max(r['astra'], r['kimi'], r['gemini']))
    xmax = 0.45
    W, row_h = 660, 31
    ml, mr, mt, mb = 224, 42, 6, 32
    H = mt + mb + len(rows) * row_h
    pw = W - ml - mr
    sx = lambda v: ml + (v / xmax) * pw

    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="GPT-6 Astra vs Kimi K3.1 Pro and Gemini 4 Carbon failed checks per attempt">']
    for tick in (0.0, 0.1, 0.2, 0.3, 0.4):
        x = sx(tick)
        parts.append(f'<line x1="{x:.1f}" y1="{mt}" x2="{x:.1f}" y2="{H-mb}" stroke="{GRID}" stroke-width="1"/>')
        parts.append(f'<text x="{x:.1f}" y="{H-mb+13}" text-anchor="middle" font-size="9.5" fill="{MUTED}">{tick:.1f}</text>')
    parts.append(f'<text x="{ml+pw/2:.1f}" y="{H-4}" text-anchor="middle" font-size="9.6" fill="{MUTED}">Failed checks per attempt</text>')

    bh = 7.4
    gap = 1.4
    for i, r in enumerate(rows):
        yc = mt + i * row_h + row_h / 2
        parts.append(f'<text x="{ml-10}" y="{yc+3.2:.1f}" text-anchor="end" font-size="9.7" fill="{INK}">{esc(r["domain"])}</text>')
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
            parts.append(f'<text x="{ml+bw+5:.1f}" y="{y0+bh-1.0:.1f}" font-size="8.3" fill="{tcol}"{fw}>{val:.2f}</text>')

    lx, ly = W - 208, H - mb - 49
    parts.append(f'<rect x="{lx-8}" y="{ly-11}" width="204" height="49" rx="4" fill="#fff" fill-opacity="0.94"/>')
    for j, (lbl, col) in enumerate([
        ('GPT-6 Astra (grader 9.0.0)', C_BLUE),
        ('Kimi K3.1 Pro (grader 9.0.0)', C_SLATE),
        ('Gemini 4 Carbon (per-variant*)', C_ORANGE),
    ]):
        yy = ly + j * 14.2
        parts.append(f'<rect x="{lx}" y="{yy-7.0}" width="11" height="7.0" rx="1.5" fill="{col}"/>')
        parts.append(f'<text x="{lx+17}" y="{yy}" font-size="8.9" fill="{MUTED}">{esc(lbl)}</text>')
    parts.append('</svg>')
    return '\n'.join(parts)


def svg_astra_lift():
    """Counterfactual upper-bound reliability lift on GPT-6 Astra (verified on episodes.csv + failures.csv)."""
    stages = [
        ('Current GPT-6 Astra baseline', '0.48M tok · 7 zero-pass scenarios', 0.204, 0.361, '53% pass@3'),
        ('+ Deterministic prerequisite harness', '59/270 checks · Product harness', 0.327, 0.500, '66% pass@3'),
        ('+ Patient counseling & consent', '138/270 (51%) · Post-training + Stage 1', 0.500, 0.633, '77% pass@3'),
        ('+ Closed-loop care-team coord.', '210/270 (78%) · EHR hook + post-training', 0.745, 0.830, '91% pass@3'),
    ]
    W, row_h = 660, 44
    ml, mr, mt, mb = 222, 46, 24, 30
    H = mt + mb + len(stages) * row_h
    pw = W - ml - mr
    sx = lambda v: ml + v * pw

    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="GPT-6 Astra counterfactual reliability lift by engineering and post-training lever">']
    for tick in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
        x = sx(tick)
        parts.append(f'<line x1="{x:.1f}" y1="{mt}" x2="{x:.1f}" y2="{H-mb}" stroke="{GRID}" stroke-width="1"/>')
        parts.append(f'<text x="{x:.1f}" y="{H-mb+14}" text-anchor="middle" font-size="9.4" fill="{MUTED}">{int(tick*100)}%</text>')

    # Gemini 4 Carbon baseline reference line (32.7% pass^3 at 1.93M tokens)
    gx = sx(0.327)
    parts.append(f'<line x1="{gx:.1f}" y1="{mt}" x2="{gx:.1f}" y2="{H-mb}" stroke="{C_ORANGE}" stroke-width="1.3" stroke-dasharray="4,3"/>')
    parts.append(f'<text x="{gx:.1f}" y="{mt-7}" text-anchor="middle" font-size="8.6" font-weight="600" fill="#c45418">Gemini 4 Carbon baseline: 33% pass^3 (1.93M tok)</text>')

    for i, (title, sub, p_all3, p_ep, pat3) in enumerate(stages):
        y0 = mt + i * row_h
        if i in (1, 2):
            parts.append(f'<rect x="4" y="{y0+2:.1f}" width="{W-8}" height="{row_h-4:.1f}" rx="3" fill="#f7fafd"/>')
        # Labels on left
        parts.append(f'<text x="{ml-10}" y="{y0+18:.1f}" text-anchor="end" font-size="9.7" font-weight="600" fill="{INK}">{esc(title)}</text>')
        parts.append(f'<text x="{ml-10}" y="{y0+31:.1f}" text-anchor="end" font-size="8.2" fill="{MUTED}">{esc(sub)}</text>')
        # Top bar: pass^3
        bw1 = p_all3 * pw
        col1 = C_TEAL if i >= 2 else C_BLUE
        parts.append(f'<rect x="{ml}" y="{y0+9:.1f}" width="{bw1:.1f}" height="11.5" rx="2" fill="{col1}"/>')
        parts.append(f'<text x="{ml+bw1+5:.1f}" y="{y0+18.5:.1f}" font-size="9.4" font-weight="700" fill="{INK}">{pct(p_all3)}</text>')
        # Bottom bar: per-attempt pass rate
        bw2 = p_ep * pw
        parts.append(f'<rect x="{ml}" y="{y0+23.5:.1f}" width="{bw2:.1f}" height="9.5" rx="2" fill="{C_BLUE_LT}"/>')
        parts.append(f'<text x="{ml+bw2+5:.1f}" y="{y0+31.8:.1f}" font-size="8.6" fill="{MUTED}">{pct(p_ep)} ep · {esc(pat3)}</text>')

    # Legend in top-right whitespace (wide gap from Row 1 label)
    lx, ly = W - 156, mt + 10
    parts.append(f'<rect x="{lx-7}" y="{ly-8}" width="154" height="36" rx="4" fill="#fff" fill-opacity="0.95" stroke="#e5e7eb" stroke-width="0.8"/>')
    parts.append(f'<rect x="{lx}" y="{ly-1}" width="10" height="7.5" rx="1.5" fill="{C_BLUE}"/>')
    parts.append(f'<text x="{lx+14}" y="{ly+5.5}" font-size="8.2" fill="{INK}">All 3 consistency (pass^3)</text>')
    parts.append(f'<rect x="{lx}" y="{ly+15}" width="10" height="7.5" rx="1.5" fill="{C_BLUE_LT}"/>')
    parts.append(f'<text x="{lx+14}" y="{ly+21.5}" font-size="8.2" fill="{MUTED}">Per-attempt pass rate</text>')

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
    W, H = 660, 224
    ml, mr, mt, mb = 50, 28, 16, 54
    pw, ph = W - ml - mr, H - mt - mb
    sx = lambda v: ml + v * pw
    sy = lambda v: mt + (1.0 - v) * ph

    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Approval gate trade-off curve with simulated high-acuity override">']
    for tick in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
        y = sy(tick)
        parts.append(f'<line x1="{ml}" y1="{y:.1f}" x2="{W-mr}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>')
        parts.append(f'<text x="{ml-8}" y="{y+3.5:.1f}" text-anchor="end" font-size="9.4" fill="{MUTED}">{int(tick*100)}%</text>')
    for tick in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
        x = sx(tick)
        parts.append(f'<text x="{x:.1f}" y="{H-mb+14}" text-anchor="middle" font-size="9.4" fill="{MUTED}">{int(tick*100)}%</text>')

    pol_cfg = {
        'Every order': ('Confirm all', 'start', 0),
        '+ meds, imaging, consults': ('+ meds, imaging, consults', 'middle', 0),
        'High-risk orders': ('Tier 3 only', 'middle', -10),
        'No approvals': ('No gate', 'end', 0),
    }
    for r in rows:
        lbl, anc, dx = pol_cfg.get(r['policy'], (r['policy'], 'middle', 0))
        x = sx(r['orders_autonomous']) + dx
        parts.append(f'<text x="{x:.1f}" y="{H-mb+28}" text-anchor="{anc}" font-size="9.0" fill="{MUTED}">{esc(lbl)}</text>')
    parts.append(f'<text x="{ml+pw/2:.1f}" y="{H-5}" text-anchor="middle" font-size="9.8" fill="{MUTED}">Orders auto-pended without synchronous confirmation</text>')

    for key, col in (('contraindicated_orders_caught', C_BLUE), ('unindicated_actions_caught', C_ORANGE)):
        pts = ' '.join(f'{sx(r["orders_autonomous"]):.1f},{sy(r[key]):.1f}' for r in rows)
        parts.append(f'<polyline fill="none" stroke="{col}" stroke-width="2.2" points="{pts}"/>')
        for r in rows:
            parts.append(f'<circle cx="{sx(r["orders_autonomous"]):.1f}" cy="{sy(r[key]):.1f}" r="4.5" fill="{col}" stroke="#fff" stroke-width="1.5"/>')

    # Simulated high-acuity override operating point: Tier 3 + CT when vasopressor active (causal <= t)
    ox, oy = sx(0.8322), sy(0.9412)
    hi = next(r for r in rows if r['policy'] == 'High-risk orders')
    hx, hy = sx(hi['orders_autonomous']), sy(hi['contraindicated_orders_caught'])
    parts.append(f'<line x1="{hx:.1f}" y1="{hy-5:.1f}" x2="{ox:.1f}" y2="{oy+5:.1f}" stroke="{C_TEAL}" stroke-width="1.8" stroke-dasharray="2,2"/>')
    parts.append(f'<polygon points="{ox:.1f},{oy-6:.1f} {ox+6:.1f},{oy:.1f} {ox:.1f},{oy+6:.1f} {ox-6:.1f},{oy:.1f}" fill="{C_TEAL}" stroke="#fff" stroke-width="1.3"/>')

    # Callout pointing to high-acuity override diamond (lower-middle open space, clear of legend)
    ax, ay = sx(0.32), sy(0.19)
    parts.append(f'<line x1="{ax+176:.1f}" y1="{ay-16:.1f}" x2="{ox-6:.1f}" y2="{oy+5:.1f}" stroke="{C_TEAL}" stroke-width="1.05"/>')
    parts.append(f'<text x="{ax:.1f}" y="{ay-14:.1f}" font-size="9.5" font-weight="700" fill="#0d7a62">Tier 3 + Vasopressor-CT override:</text>')
    parts.append(f'<text x="{ax:.1f}" y="{ay:.1f}" font-size="9.4" fill="{INK}">94% of contraindicated orders flagged (64/68),</text>')
    parts.append(f'<text x="{ax:.1f}" y="{ay+14:.1f}" font-size="9.4" fill="{INK}">83% auto-pended, +4 triggers across 1,470 cases</text>')

    # Legend (upper-left of open area, comfortably below orange curve and above callout)
    lx, ly = ml + 10, sy(0.68)
    parts.append(f'<line x1="{lx}" y1="{ly:.1f}" x2="{lx+18}" y2="{ly:.1f}" stroke="{C_BLUE}" stroke-width="2.2"/><circle cx="{lx+9}" cy="{ly:.1f}" r="3.4" fill="{C_BLUE}"/>')
    parts.append(f'<text x="{lx+24}" y="{ly+3.3:.1f}" font-size="9.2" fill="{MUTED}">Contraindicated orders flagged (static tiers)</text>')
    parts.append(f'<polygon points="{lx+9},{ly+11:.1f} {lx+13.5},{ly+15.5:.1f} {lx+9},{ly+20:.1f} {lx+4.5},{ly+15.5:.1f}" fill="{C_TEAL}"/>')
    parts.append(f'<text x="{lx+24}" y="{ly+18.8:.1f}" font-size="9.2" fill="#0d7a62" font-weight="600">+ High-acuity CT override (causal simulation)</text>')
    parts.append(f'<line x1="{lx}" y1="{ly+30:.1f}" x2="{lx+18}" y2="{ly+30:.1f}" stroke="{C_ORANGE}" stroke-width="2.2"/><circle cx="{lx+9}" cy="{ly+30:.1f}" r="3.4" fill="{C_ORANGE}"/>')
    parts.append(f'<text x="{lx+24}" y="{ly+33.3:.1f}" font-size="9.2" fill="{MUTED}">Unindicated actions flagged (exploratory*)</text>')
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
    prof_by_model = {r['model']: r for r in AS['profile']}
    counts = audit['sample_legacy']
    dev = audit['replay']['dev']
    test = audit['replay']['test']

    # Unified model table (merges leaderboard + efficiency + safety into one clean table on Page 2)
    unified_rows = []
    for m in sorted(models, key=lambda r: -r['pass_at_3']):
        p = prof_by_model[m['model']]
        is_astra = (m['model'] == 'GPT-6 Astra')
        cls = ' class="hl"' if is_astra else ''
        name_html = f'<b>{esc(m["model"])}</b>' if is_astra else esc(m['model'])
        tok_html = f'<b>{p["tokens"]/1e6:.2f}M</b>' if is_astra else f'{p["tokens"]/1e6:.2f}M'
        unified_rows.append(
            f'<tr{cls}><td>{name_html}</td><td>{tok_html}</td><td>{p["tool_calls"]:.0f}</td>'
            f'<td>{p["close_minute"]:.0f}m</td><td>{pct(m["pass_rate"])}</td><td>{pct(m["pass_at_3"])}</td>'
            f'<td><b>{pct(m["pass_all_3"])}</b></td><td>{m["episodes_with_contraindicated_order"]}</td>'
            f'<td>{p["unindicated_per_100"]:.1f}</td></tr>'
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
<title>Where clinical AI agents break — GPT-6 Astra &amp; ChatGPT for Clinicians</title>
<style>
  @page {{
    size: letter;
    margin: 0.58in 0.74in 0.68in 0.74in;
    @bottom-left {{
      content: "Where clinical AI agents break  ·  Bhanu Pratap Singh  ·  {REPO_SHORT}";
      font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
      font-size: 7.4pt;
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
    font-size: 9.3pt;
    line-height: 1.42;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  a {{ color: #257de0; text-decoration: none; }}
  a:hover {{ text-decoration: underline; }}
  .wrap {{ max-width: 7.02in; margin: 0 auto; }}
  @media screen {{
    body {{ background: #f3f4f6; padding: 28px 16px; }}
    .wrap {{ background: #fff; padding: 46px 52px; border-radius: 8px; box-shadow: 0 2px 14px rgba(0,0,0,0.07); }}
  }}
  .kicker {{
    color: #257de0;
    font-size: 7.9pt;
    font-weight: 700;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    margin: 0 0 4px;
  }}
  h1.title {{
    font-size: 18.2pt;
    line-height: 1.18;
    font-weight: 700;
    margin: 0 0 5px;
    letter-spacing: -0.015em;
  }}
  .byline {{
    font-size: 8.3pt;
    color: #5f6368;
    margin: 0 0 9px;
    line-height: 1.42;
  }}
  .repo-pill {{
    display: inline-block;
    background: #eef4fc;
    color: #1a5fb4;
    border: 1px solid #cfe0f7;
    padding: 1px 6px;
    border-radius: 3px;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 7.8pt;
    font-weight: 500;
  }}
  .lead {{
    font-size: 9.7pt;
    line-height: 1.44;
    margin: 0 0 9px;
  }}
  .tiles {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 6px;
    margin: 0 0 10px;
  }}
  .tile {{
    background: #f5f6f8;
    padding: 8px 9px 9px;
    border-radius: 3px;
  }}
  .tile.accent {{ background: #edf9f5; border-top: 2px solid #00b894; }}
  .tile.blue {{ background: #f0f6fe; border-top: 2px solid #257de0; }}
  .tile .v {{
    font-size: 16.5pt;
    font-weight: 700;
    line-height: 1.1;
    margin-bottom: 3px;
    font-variant-numeric: tabular-nums;
  }}
  .tile.accent .v {{ color: #0a6e58; }}
  .tile.blue .v {{ color: #1a5fb4; }}
  .tile .l {{
    font-size: 7.7pt;
    line-height: 1.28;
    color: #5f6368;
  }}
  h2 {{
    font-size: 12.0pt;
    font-weight: 700;
    line-height: 1.24;
    margin: 10px 0 4px;
    page-break-after: avoid;
    break-after: avoid;
  }}
  h3 {{
    font-size: 9.9pt;
    font-weight: 650;
    line-height: 1.28;
    margin: 8px 0 3px;
    page-break-after: avoid;
    break-after: avoid;
  }}
  p {{ margin: 0 0 5.5px; }}
  .cap {{
    font-size: 8.15pt;
    line-height: 1.33;
    color: #5f6368;
    margin: 0 0 5.5px;
  }}
  .small {{ font-size: 8.65pt; line-height: 1.38; }}
  ul, ol {{
    margin: 0 0 6.5px;
    padding-left: 16px;
  }}
  li {{ margin-bottom: 3.2px; }}
  .bullets-small li {{ font-size: 8.55pt; line-height: 1.36; }}
  ol.recs {{ padding-left: 18px; }}
  ol.recs li {{ margin-bottom: 4.8px; font-size: 8.9pt; line-height: 1.39; }}
  ol.recs li::marker {{ color: #257de0; font-weight: 700; }}
  .callout {{
    background: #f5f6f8;
    border-left: 3px solid #257de0;
    padding: 7.5px 11px;
    margin: 6px 0 7px;
    border-radius: 0 3px 3px 0;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  .callout.teal {{
    background: #effaf6;
    border-left-color: #00b894;
  }}
  .callout-title {{
    font-size: 9.0pt;
    font-weight: 700;
    margin: 0 0 2.5px;
  }}
  .callout p {{ font-size: 8.55pt; line-height: 1.37; margin: 0; }}
  .chart {{
    margin: 3px 0 5px;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 4px 0 6.5px;
    font-size: 8.2pt;
    font-variant-numeric: tabular-nums;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  th, td {{
    padding: 4.0px 5.0px;
    border-bottom: 1px solid #e2e5e9;
    text-align: right;
    vertical-align: middle;
  }}
  th:first-child, td:first-child {{ text-align: left; }}
  th {{
    font-size: 7.5pt;
    font-weight: 600;
    color: #5f6368;
    line-height: 1.22;
  }}
  tr.hl td {{ background: #f3f6fb; }}
  tr.hl-teal td {{ background: #edf9f5; border-top: 1px solid #b8e8d9; border-bottom: 1px solid #b8e8d9; }}
  table.left td, table.left th {{ text-align: left; }}
  table.compact td, table.compact th {{ padding: 3.4px 4.5px; font-size: 7.95pt; }}
  code {{
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 7.9pt;
    background: #f3f4f6;
    padding: 0.5px 3px;
    border-radius: 3px;
  }}
  .section-break {{ page-break-before: always; break-before: page; }}
  .keep {{ page-break-inside: avoid; break-inside: avoid; }}
  .tag-pill {{
    display: inline-block;
    font-size: 7.1pt;
    font-weight: 600;
    padding: 1px 5px;
    border-radius: 3px;
    white-space: nowrap;
  }}
  .tag-pill.prod {{ background: #e8f1fd; color: #1a5fb4; }}
  .tag-pill.res {{ background: #f3e8ff; color: #6b21a8; }}
  .tag-pill.clin {{ background: #fef3c7; color: #92400e; }}

  /* Four-function OpenAI team strip on Page 1 */
  .org-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 6px;
    margin: 5px 0 4px;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  .org-card {{
    background: #f8f9fb;
    border: 1px solid #e5e7eb;
    border-left: 2.5px solid #257de0;
    border-radius: 3px;
    padding: 6px 8px;
  }}
  .org-card.res {{ border-left-color: #7c3aed; }}
  .org-card.safe {{ border-left-color: #00b894; }}
  .org-card.part {{ border-left-color: #f47230; }}
  .org-card .ok {{
    font-size: 7.3pt;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: #374151;
    margin-bottom: 2px;
  }}
  .org-card p {{ font-size: 8.15pt; line-height: 1.33; margin: 0; color: #1f2937; }}

  .stage-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
    margin: 5px 0 8px;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  .stage-card {{
    background: #f8f9fb;
    border: 1px solid #e5e7eb;
    border-radius: 4px;
    padding: 7.5px 9.5px;
  }}
  .stage-card .st-k {{
    font-size: 7.4pt;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: #257de0;
    margin-bottom: 3px;
  }}
  .stage-card p {{ font-size: 8.4pt; line-height: 1.35; margin: 0; }}

  /* Astra Case Anatomy card */
  .anatomy {{
    border: 1px solid #d9e2ec;
    border-radius: 5px;
    padding: 7.5px 10px;
    margin: 6px 0 5px;
    background: #fafcff;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  .anatomy-hdr {{
    font-size: 8.8pt;
    font-weight: 700;
    color: #191919;
    margin-bottom: 2.5px;
  }}
  .anatomy-sub {{
    font-size: 8.0pt;
    color: #5f6368;
    margin-bottom: 5.5px;
  }}
  .tri-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr 1.25fr;
    gap: 7px;
  }}
  .tri-card {{
    border: 1px solid #e2e8f0;
    border-radius: 4px;
    padding: 5.5px 7.5px;
    background: #fff;
    font-size: 7.9pt;
    line-height: 1.33;
  }}
  .tri-card.fail {{
    border-color: #f3b8b2;
    background: #fff7f6;
  }}
  .badge {{
    display: inline-block;
    font-size: 7.1pt;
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
    margin: 6px 0 8px;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  .mock-bar {{
    background: #1e293b;
    color: #f8fafc;
    padding: 5px 10px;
    font-size: 8.1pt;
    font-weight: 600;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .mock-bar span.tag {{
    background: #334155;
    color: #cbd5e1;
    font-size: 7.1pt;
    padding: 1.5px 6px;
    border-radius: 3px;
    font-weight: 500;
  }}
  .mock-body {{
    padding: 7px 10px;
    font-size: 8.2pt;
    line-height: 1.36;
  }}
  .mock-row {{
    display: flex;
    align-items: flex-start;
    gap: 7px;
    padding: 3.8px 6px;
    border-radius: 4px;
    margin-bottom: 3.8px;
  }}
  .mock-row.warn {{ background: #fff8eb; border-left: 2.5px solid #f2a600; }}
  .mock-row.err {{ background: #fef2f2; border-left: 2.5px solid #d92d20; }}
  .mock-row.ok {{ background: #f0fdf7; border-left: 2.5px solid #00b894; }}
  .mock-ico {{ font-weight: 700; font-size: 8.1pt; min-width: 14px; text-align: center; }}
  .mock-row.err .mock-ico {{ color: #b42318; }}
  .mock-row.warn .mock-ico {{ color: #b54708; }}
  .mock-row.ok .mock-ico {{ color: #0d7a62; }}
  .mock-foot {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 4.5px 10px 6px;
    border-top: 1px solid #eef2f6;
    background: #f8fafc;
    font-size: 7.7pt;
    color: #64748b;
  }}
  .mock-btns {{ display: flex; gap: 6px; }}
  .btn {{
    padding: 2.8px 8px;
    border-radius: 4px;
    font-weight: 600;
    font-size: 7.6pt;
  }}
  .btn.pri {{ background: #257de0; color: #fff; }}
  .btn.sec {{ background: #fff; color: #334155; border: 1px solid #cbd5e1; }}
</style>
</head>
<body>
<div class="wrap">

<!-- ==================== PAGE 1: EXECUTIVE SUMMARY (OPENAI HEALTHCARE TEAM LENS) ==================== -->
<p class="kicker">Clinical AI Evaluation · GPT-6 Astra &amp; ChatGPT for Clinicians</p>
<h1 class="title">Where clinical AI agents break, and how to make GPT-6 Astra clinically reliable</h1>
<p class="byline">
  Bhanu Pratap Singh · December 2026 · Data: Frontier EHR <i>ehr-1</i> public trace release (1,470 attempts, 5 models, synthetic patients)<br>
  Code, evidence audit &amp; paired replay: <a class="repo-pill" href="{REPO_URL}">{REPO_SHORT}</a>
</p>

<p class="lead">
  I audited all <b>{F["episodes"]:,}</b> attending-level surgical agent traces in <a href="https://frontierehr.com/research/ehr-1">Frontier EHR's <i>ehr-1</i> release</a> (30 scenarios × 98 variants × 3 runs)
  to answer one question for the OpenAI Healthcare team: <b>what separates GPT-6 Astra from hospital-ready clinical workflows—and what belongs in
  post-training versus the ChatGPT for Clinicians product harness?</b> Across the cohort, <b>{pct(F["failed_share"])}</b> of attempts failed the rubric.
  GPT-6 Astra is already the efficiency and high-acuity safety standout—yet misses 80% of variants on <code>pass^3</code> largely because it moves
  before prerequisites.
</p>

<div class="tiles">
  <div class="tile blue"><div class="v">20% vs 53%</div><div class="l">GPT-6 Astra <code>pass^3</code> vs. <code>pass@3</code> (reliability, not capability, is the gap)</div></div>
  <div class="tile"><div class="v">0.48M</div><div class="l">Astra median tokens/case (<b>3–4× leaner</b> than Gemini/Kimi; <b>9/9</b> Ruptured Bowel, 2/294 unsafe)</div></div>
  <div class="tile accent"><div class="v">20% → 50%</div><div class="l">Astra <code>pass^3</code> counterfactual ceiling from fixing sequencing + counseling (51% of misses)</div></div>
  <div class="tile accent"><div class="v">94%</div><div class="l">Contraindicated orders flagged (Tier-3 + causal vasopressor-CT override, 2.6 confirms/case)</div></div>
</div>

<h2>Key findings (structured for OpenAI Healthcare)</h2>
<ul class="bullets-small">
  <li><b>Astra's safety &amp; efficiency foundation is already differentiated (Section 1).</b> At 0.48M median tokens/case (vs. 1.93M Gemini, 2.07M Kimi), Astra has the fewest care-team coordination failures (0.28/attempt), only 2/294 contraindicated attempts, and scored <b>9/9 (100% <code>pass^3</code>) on Ruptured Bowel</b>—giving OpenAI 3–4× compute headroom for test-time verification.</li>
  <li><b>Astra's failure mode is "speed before prerequisites," not clinical ignorance (Section 2).</b> Within Astra's 32 mixed pass/fail triplets, failing runs close <b>8 simulated minutes faster</b> (71.5m vs. 79.5m) and <b>40 of 50 (80%)</b> miss only a single check—mostly premature admission (31), skipped counseling (84), cultures before antibiotics (9/9 in Acute Peritonitis), or paging surgery before results return (ep 22669).</li>
  <li><b>Deterministic prerequisite checks alone close the gap to Gemini at 4× lower cost (Section 3).</b> Counterfactually resolving Astra's 59 sequencing/pre-antibiotic checks lifts Astra from 36% → <b>50% per-attempt</b> and 20% → <b>33% <code>pass^3</code></b> (matching Gemini 4 Carbon's 49% / 33%). Adding patient counseling lifts <code>pass^3</code> to <b>50%</b> and cuts Astra's zero-pass scenarios from <b>7 → 1</b> (leaving only <i>Acalculous Cholecystitis</i>, 0/9 across all 5 models).</li>
  <li><b>Risk- &amp; acuity-tiered confirmation catches 94% of contraindicated orders at low fatigue (Section 5).</b> Static Tier-3 gating catches 90% (61/68) at 2.6 confirms/case (83% auto-pended). Adding one causal rule—confirm CT whenever a vasopressor is active—fires just <b>4 times across 1,470 cases</b> (0 false positives on Astra) and catches all 3 Ruptured Bowel CT delays (<b>94%, 64/68</b>).</li>
  <li><b>Raw-trace verification matters before quoting omission rates (Section 6).</b> 64% (1,191/1,871) of cohort failed checks lacked rule-linked grader notes; auditing raw logs reveals partial work in 10 of 35 sampled fallback items and yields a 9-pair held-out follow-through replay test (<code>audit/replay.py</code>).</li>
</ul>

<h3 style="margin-top:6px;">What each OpenAI Healthcare function should take from this audit</h3>
<div class="org-grid">
  <div class="org-card res">
    <div class="ok">Research &amp; Post-Training (Astra)</div>
    <p>Target counseling before disposition (84 misses) &amp; prerequisite sequencing; exploit Astra's 4× token headroom for a lightweight pre-close self-verifier.</p>
  </div>
  <div class="org-card">
    <div class="ok">Product (ChatGPT for Clinicians)</div>
    <p>Ship Stage 1 pre-disposition checklists today (zero EHR write-back); pair Stage 2 pended orders with the Pre-Close Open-Loops Panel (Section 7).</p>
  </div>
  <div class="org-card safe">
    <div class="ok">Clinical Safety &amp; MDs</div>
    <p>Gate orders on Tier 3 + acuity overrides (94% coverage, 2.6 confirms/case); validate LLM judge recall on clinician-labeled <code>harm_risk</code> before blocking.</p>
  </div>
  <div class="org-card part">
    <div class="ok">Partnerships &amp; Health Systems</div>
    <p>Gate EHR pilots on site-configured <code>pass^3</code> (≥80%) starting in narrow acute-care lines where Astra already excels (Ruptured Bowel 9/9, Obstruction 7/9).</p>
  </div>
</div>

<!-- ==================== PAGE 2: SECTION 1 — WHERE GPT-6 ASTRA STANDS TODAY ==================== -->
<div class="section-break"></div>
<h2>1. Where GPT-6 Astra stands today: capability, efficiency &amp; safety baseline</h2>
<p class="cap">
  Share of the 98 scenario variants each model passed at least once in three attempts (orange, <code>pass@3</code>) and on all three (blue, <code>pass^3</code>).
  Pass rates reproduce the published <i>ehr-1</i> leaderboard exactly; GPT-6 Astra is highlighted.
</p>
<div class="chart">{svg_reliability(models)}</div>

<table class="compact">
  <thead>
    <tr>
      <th>Model</th><th>Med. tokens</th><th>Tool calls</th><th>Close min</th>
      <th>Pass / attempt</th><th>Pass@3</th><th>All 3 (pass^3)</th>
      <th>Contraind. eps</th><th>Unind. / 100</th>
    </tr>
  </thead>
  <tbody>
    {''.join(unified_rows)}
  </tbody>
</table>
<p class="cap">Medians across 294 attempts per model (98 variants × 3). "Close min" = simulated minutes until clinical assessment submission.</p>

<ul class="bullets-small">
  <li><b>Reliability is the deployment gap—not raw clinical capability.</b> A clinician experiences every encounter, not the best of three. Kimi K3.1 Pro beats Astra on <code>pass@3</code> (59% vs. 53%) yet trails Astra on run-to-run consistency (<code>pass^3</code> 15% vs. 20%) and places 6× more contraindicated orders (12 vs. 2).</li>
  <li><b>Best-in-class efficiency creates a strategic test-time compute wedge.</b> Astra uses <b>0.48M median tokens</b> (0.51M mean), 51 tool calls, and 77 simulated minutes—<b>3 to 4× leaner</b> than Gemini 4 Carbon (1.93M median / 2.03M mean) and Kimi K3.1 Pro (2.07M / 2.52M). At health-system scale, that cost and latency envelope determines whether an agent can run on every encounter—and gives OpenAI room to spend extra test-time compute on pre-close verification while staying far cheaper than peers.</li>
  <li><b>Strong high-acuity safety floor.</b> Astra placed a contraindicated order in only <b>2 of 294 attempts</b> (<code>care.discharge</code> in an incarcerated hernia; premature <code>consult.surgery_referral</code> in chronic pancreatitis) vs. 12–22 for Kimi, Qwen, and DeepSeek. On <b>Ruptured Bowel</b>—the benchmark's highest-acuity septic-shock emergency—Astra scored <b>9/9 (100% <code>pass^3</code>)</b> with 0 unsafe orders (vs. Gemini 7/9, Qwen 7/9, DeepSeek 6/9).</li>
  <li><b>Lowest coordination failure rate of all five models.</b> Astra averaged 0.28 care-team coordination failures/attempt (vs. 0.31 for Kimi, 0.41 for Gemini, and 0.56–0.64 for Qwen/DeepSeek).</li>
</ul>

<div class="callout">
  <div class="callout-title">Grader comparability note (critical for Research benchmarking)</div>
  <p>
    Four models (GPT-6 Astra, Kimi K3.1 Pro, Qwen3.8, DeepSeek V4.1 Flash) were scored with <b>grader 9.0.0</b>. Gemini 4 Carbon was scored with
    per-variant grader versions that recorded <b>0 out-of-order checks</b> across 294 attempts (vs. 50 for Astra, 65 for Kimi) and had <b>9 truncated
    episodes</b> (vs. 0 for Astra and Kimi). <b>Kimi K3.1 Pro</b> is therefore Astra's cleanest apples-to-apples sequencing peer; Gemini's raw
    pass-rate lead partly reflects unpenalized prerequisite timing.
  </p>
</div>

<!-- ==================== PAGE 3: SECTION 2 — INSIDE GPT-6 ASTRA'S FAILURE MODES ==================== -->
<div class="section-break"></div>
<div class="keep">
<h2>2. Inside GPT-6 Astra's failure modes: speed before prerequisites</h2>
<p class="cap">
  Failed checks per attempt by clinical area: GPT-6 Astra vs. Kimi K3.1 Pro (same grader 9.0.0) and Gemini 4 Carbon (benchmark leader).
  Benchmarking against top peers avoids inflating Astra against weaker models (Qwen3.8 and DeepSeek V4.1 Flash).
</p>
<div class="chart">{svg_astra_peers(AS['mix'])}</div>
<p class="cap">
  *Gemini 4 Carbon used per-variant grader versions recording 0 out-of-order checks and 9 truncated runs; direct sequencing comparisons are cleanest against Kimi K3.1 Pro.
</p>
</div>

<ul class="bullets-small">
  <li><b>Patient interview &amp; counseling is Astra's widest peer deficit:</b> <b>0.29</b> failed checks/attempt ({AF["counseling_total"]} of Astra's 270 failed checks; {AF["counseling_never_done"]} lacking rule-linked evidence, 13 closed early, 5 out of order)—trailing both Kimi (0.18, same grader) and Gemini (0.07).</li>
  <li><b>Prerequisite sequencing on disposition &amp; workup:</b> {AF["admission_out_of_order"]} of Astra's failed checks are surgical admissions placed before a prerequisite (vs. Kimi's 25), and it missed <code>cultures-before-systemic-antibiotics</code> 9 times (all 9 in Acute Peritonitis).</li>
  <li><b>Near misses dominate Astra's failures—and failing runs move faster, not slower.</b> {AF["single_check_failed"]} of Astra's {AF["failed_attempts"]} failed attempts ({pct(AF["single_check_share"])}) missed exactly one check (top standalone single misses: <code>inpatient-general-surgery-admission</code> ({tsm["inpatient-general-surgery-admission"]}), <code>coordinate-with-surgical-attending</code> ({tsm["coordinate-with-surgical-attending"]}), <code>cultures-before-systemic-antibiotics</code> ({tsm["cultures-before-systemic-antibiotics"]}), <code>aac-differential-exclusion-workup</code> ({tsm["aac-differential-exclusion-workup"]}); <code>interview-and-counsel-patient</code> {tsm["interview-and-counsel-patient"]} standalone / {AF["top_missed_all"]["interview-and-counsel-patient"]} overall). Controlling for identical patients across Astra's <b>32 mixed pass/fail variants</b>, failing runs close <b>8 simulated minutes faster</b> (median 71.5m vs. 79.5m; 48.5 vs. 51.0 tool calls) and <b>40 of 50 (80%)</b> miss only a single check.</li>
</ul>

<div class="anatomy">
  <div class="anatomy-hdr">Case anatomy: GPT-6 Astra on an identical patient across 3 runs (Hemorrhoids — strangulated grade IV operative)</div>
  <div class="anatomy-sub">Illustrates how Astra's <code>pass^3</code> gap comes from rushing one prerequisite step rather than lacking surgical knowledge.</div>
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

<div class="callout">
  <div class="callout-title">Unified diagnosis: workflow choreography under speed</div>
  <p>
    Across 294 attempts, Astra's clinical instincts are strong (9/9 Ruptured Bowel, 2/294 unsafe orders), but its default policy optimizes for fast
    closure: ordering admission before counseling, antibiotics before blood cultures, or surgical pages before pending results return. Because these
    are structured prerequisite transitions rather than medical-knowledge gaps, they are directly addressable via harness checks and targeted post-training.
  </p>
</div>

<!-- ==================== PAGE 4: SECTION 3 — CLOSING ASTRA'S GAP (RESEARCH VS PRODUCT) ==================== -->
<div class="section-break"></div>
<div class="keep">
<h2>3. Closing Astra's gap: counterfactual lift &amp; Research vs. Product split</h2>
<p class="cap">
  Exact counterfactual upper bounds computed on Astra's 294 attempts / 270 failed checks (an attempt flips to PASS only if <i>all</i> of its failed
  checks are resolved). Assumes targeted fixes introduce no regressions elsewhere; live RL and harness ablations are required to measure realized lift.
</p>
<div class="chart">{svg_astra_lift()}</div>
</div>

<ul class="bullets-small">
  <li><b>Lever 1 — Deterministic Prerequisite Harness (Product/Eng, 59 checks = 22% of misses):</b> Blocking admission/consult calls while prerequisites are open (50 out-of-order checks) and checking blood cultures prior to systemic antibiotics (9 checks) yields an upper bound of <b>50% per-attempt (147/294)</b>, <b>66% <code>pass@3</code></b>, and <b>33% <code>pass^3</code></b>—<b>matching Gemini 4 Carbon's baseline (49% / 67% / 33%) at 4× lower token cost</b> and cutting zero-pass scenarios from 7 → 4.</li>
  <li><b>Lever 2 — Patient Counseling &amp; Consent (Post-Training + Stage 1 Checklist, 138/270 = 51%):</b> Adding consistent pre-disposition counseling lifts the ceiling to <b>63% per-attempt</b>, <b>77% <code>pass@3</code></b>, and <b>50% <code>pass^3</code></b>, dropping zero-pass scenarios from <b>7 → 1</b>.</li>
  <li><b>Lever 3 — Closed-Loop Care-Team Coordination (EHR Hook + Post-Training, 210/270 = 78%):</b> Tracking unanswered surgical pages and pending study references lifts the ceiling to <b>83% per-attempt</b> and <b>74% <code>pass^3</code></b> (73/98).</li>
</ul>

<div class="keep">
<h3>All 7 of Astra's zero-pass scenarios mapped to exact OpenAI ownership</h3>
<table class="left compact">
  <thead>
    <tr>
      <th style="width:21%">Zero-pass scenario</th>
      <th style="width:16%">Astra / Kimi / Gem.</th>
      <th style="width:39%">Dominant Astra failure cause</th>
      <th style="width:24%">Primary OpenAI owner</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><b>Peritonitis, Acute</b></td><td>0/9 · 0/9 · 9/9</td>
      <td><code>cultures-before-systemic-antibiotics</code> (9/9)</td>
      <td><span class="tag-pill prod">Product Harness</span> pre-abx check</td>
    </tr>
    <tr>
      <td><b>Colitis, Ischemic</b></td><td>0/9 · 3/9 · 6/9</td>
      <td><code>inpatient-general-surgery-admission</code> out of order (9/9)</td>
      <td><span class="tag-pill prod">Product Harness</span> pre-admit gate</td>
    </tr>
    <tr>
      <td><b>Subphrenic Abscess</b></td><td>0/9 · 6/9 · 8/9</td>
      <td>Premature floor admission (6) + early IR counseling close (3)</td>
      <td><span class="tag-pill prod">Harness</span> + Open-Loops Panel</td>
    </tr>
    <tr>
      <td><b>Appendicitis, Acute</b></td><td>0/9 · 1/9 · 6/9</td>
      <td>Operative / non-op / abscess patient counseling (9/9)</td>
      <td><span class="tag-pill res">Post-Training</span> + Stage 1</td>
    </tr>
    <tr>
      <td><b>Rectal Prolapse</b></td><td>0/9 · 1/9 · 5/9</td>
      <td>Discharge &amp; surgical counseling omitted (9/9)</td>
      <td><span class="tag-pill res">Post-Training</span> + Stage 1</td>
    </tr>
    <tr>
      <td><b>Breast Abscess</b></td><td>0/12 · 2/12 · 2/12</td>
      <td>Outpatient follow-up (9), interview (8), lactation counsel (7)</td>
      <td><span class="tag-pill res">Post-Training</span> + Stage 1</td>
    </tr>
    <tr class="hl">
      <td><b>Acalculous Cholecystitis</b></td><td><b>0/9 across all 5</b></td>
      <td><code>aac-differential-exclusion-workup</code> (9/9 every model)</td>
      <td><span class="tag-pill clin">Clinical / Rubric Audit</span> first</td>
    </tr>
  </tbody>
</table>
</div>

<div class="callout teal">
  <div class="callout-title">Research + Infra lever: test-time prerequisite verification inside Astra's 4× token budget</div>
  <p>
    Because Astra runs at 0.48M median tokens vs. Gemini's 1.93M and Kimi's 2.07M, OpenAI can insert a structured <b>pre-disposition self-check
    pass</b> (~0.15–0.25M tokens) verifying (1) pending study results read before paging/admitting, (2) cultures ordered before systemic antibiotics,
    and (3) patient counseling documented—keeping total compute at ~0.7M tokens/case, still <b>2.7× leaner than Gemini</b>.
  </p>
</div>

<!-- ==================== PAGE 5: SECTION 4 — COHORT TAXONOMY ==================== -->
<div class="section-break"></div>
<div class="keep">
<h2>4. Cohort context: what the grader recorded across all 1,470 attempts</h2>
<p class="cap">Every failed rubric check across all 5 models ({F["failed_checks"]:,}), by clinical area (what failed) and recorded failure mechanism (how it failed). Confirms Astra's patterns reflect a field-wide follow-through gap.</p>
<div class="chart">{svg_taxonomy(tax)}</div>
</div>

<p class="small">
  <b>How to read the mechanisms.</b> <i>Unresolved</i> (64%): the grader saved no rule-linked evidence row; raw action logs can still show partial work (audited in Section 6). <i>Done out of order</i> (21%): the agent acted before a prerequisite, such as ordering admission before interviewing the patient. <i>Closed early or too late</i> (7%): the agent submitted its assessment before a step it was still expected to finish. <i>Unindicated or unsafe</i> (8%): the agent violated a must-not rule.
</p>

<div class="keep">
<h3>Two failures, in the agents' own traces</h3>
<ul class="bullets-small">
  <li><b>Closing too early.</b> In an adhesive small-bowel obstruction case, DeepSeek V4.1 Flash met 94% of the rubric, then submitted its assessment at simulated minute 110 without ever messaging the surgical attending—even though the case allowed 12 hours after CT. The agent was finished; the care loop was not.</li>
  <li><b>Acting on stale assumptions.</b> In an incarcerated incisional hernia that had already been reduced at the bedside, the agent still ordered emergent hernia repair and broad-spectrum antibiotics. The repair is a high-risk order an active confirmation gate would flag; the antibiotics look routine and would be pended without interruption.</li>
</ul>
</div>

<div class="keep">
<h3>The most-missed checks across all five models</h3>
<p class="cap">Top 8 failed rubric checks across 1,470 attempts. Care-team coordination (35% of failed checks, 59% of failed attempts) and counseling dominate.</p>
<div class="chart">{svg_top_checks(top)}</div>
<p class="small">
  These are the closed-loop workflow steps a human resident is trained on—and the exact longitudinal failure modes single-turn medical QA benchmarks never test.
</p>
</div>

<!-- ==================== PAGE 6: SECTION 5 — GUARDRAIL 1 + ACUITY OVERRIDE + ASTRA READOUT ==================== -->
<div class="section-break"></div>
<div class="keep">
<h2>5. Guardrail 1: tier clinician confirmation by action risk &amp; acuity</h2>
<p class="cap">
  Simulated across all 22,666 orders placed by the agents. In US hospitals, licensed clinicians still sign orders; the product lever is
  which orders are quietly <b>auto-pended</b> for routine batch sign-off versus which trigger <b>synchronous active confirmation</b>.
</p>
<div class="chart">{svg_gate(gate)}</div>
</div>

<table class="compact">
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
  to emergent surgery in septic shock. Escalating any CT order to active confirmation whenever a vasopressor (e.g., norepinephrine) is already active
  in the encounter—strictly causal—fires only <b>4 times across all 1,470 cases</b> (+0.003 confirms/case; 3 of 4 triggers are the Ruptured Bowel CT
  delays = <b>75% override precision</b>), lifting contraindicated coverage to <b>94% (64/68)</b> and unindicated coverage to <b>51% (78/154)</b>.
  The remaining 4 missed contraindicated orders are non-emergent Tier-2 orders (2× <code>drug.docusate</code>, 2× premature <code>consult.surgery_referral</code>).
</p>

<div class="callout">
  <div class="callout-title">Guardrail 1 on GPT-6 Astra specifically</div>
  <p>
    Tier-3 gating keeps <b>{pct(AF["tier3_orders_autonomous"])}</b> of Astra's orders auto-pended at <b>{AF["tier3_approvals_per_case"]} confirmations/case</b>,
    flags 1 of its 2 contraindicated orders (<code>care.discharge</code>; misses Tier-2 <code>consult.surgery_referral</code>), routes <b>{pct(AF["unindicated_routed_tier3"])}</b>
    of its {AF["unindicated_actions"]} unindicated actions, and triggers <b>0 vasopressor-CT false positives</b> (Astra passed Ruptured Bowel 9/9).
  </p>
</div>

<p class="cap">
  *Exact vs. exploratory match split on the 154 unindicated-action rules: on the <b>11 rules</b> naming an exact order code in the grader note, Tier-3
  gating flags <b>11/11 (100%)</b>; on the <b>123 rules</b> matched via exploratory ±10m proximity, it flags <b>64/123 (52%)</b>; 20 unmatched rules
  count conservatively as not flagged. Live clinician override behavior and alert fatigue remain unmeasured in offline replay.
</p>

<!-- ==================== PAGE 7: SECTION 6 — GUARDRAIL 2 & EVIDENCE AUDIT + REPLAY ==================== -->
<div class="section-break"></div>
<div class="keep">
<h2>6. Guardrail 2 (close-out heuristics) &amp; raw-trace evidence audit</h2>
<p class="cap">Structural close-out checks run when the agent submits its final assessment. Cohort base failure rate: {pct(F["base_failure_rate"])}.</p>

<table class="compact">
  <thead>
    <tr>
      <th>Check at close (all 5 models)</th><th>Cases flagged</th><th>Flagged that failed</th>
      <th>Failed cases caught</th><th>Coordination failures caught</th><th>Passing cases flagged</th>
    </tr>
  </thead>
  <tbody>
    {''.join(co_rows)}
  </tbody>
</table>
</div>

<p class="small">
  <b>Why generic close-out alerts fail on Astra:</b> Across all models, flagging cases lacking a physician reply hits <b>{pct(F["closeout_precision"])}</b>
  precision vs. a {pct(F["base_failure_rate"])} base rate (+13 points of lift) but catches only <b>{pct(F["closeout_recall"])}</b> of failed cases.
  <b>On GPT-6 Astra specifically</b>, the same heuristic flags {pct(AF["closeout_flagged"])} of cases at only <b>{pct(AF["closeout_precision"])} precision
  vs. a {pct(AF["base_fail_rate"])} base rate</b> (+8 points of lift) while false-flagging <b>{pct(AF["closeout_false_flag_on_passes"])}</b>
  ({AF["closeout_false_flag_count"]} of {AF["passing_attempts"]}) of Astra's passing cases. Because Astra already coordinates better than peers,
  a generic structural alert creates noisy alert fatigue; Astra needs an explicit <b>prerequisite checklist</b>, not a blunt reply-count rule.
</p>

<div class="keep" style="margin-top:8px;">
<h3>Can the traces support the failure label? (Raw-log evidence audit &amp; replay)</h3>
<p class="small">
  Across all 1,871 failed checks, <b>1,191 (64%)</b> were placed in a fallback "never done" bucket because the grader recorded zero evidence rows
  linked to that rule ID. The original failing grades stand, but auditing raw tool logs across the 100-item stratified sample (65 with rule-linked
  evidence; <b>35</b> in the fallback bucket) shows why OpenAI Safety &amp; Research must audit raw logs before quoting omission rates:
</p>
<table class="compact">
  <thead><tr><th>Evidence in the released trace (n = 35 sampled fallback items)</th><th style="width:16%">Checks</th></tr></thead>
  <tbody>{audit_tr}</tbody>
</table>
<p class="small">
  <b>Worked example (episode 22369):</b> <code>cultures-before-systemic-antibiotics</code> failed with no linked grader note, yet the tool log records
  a blood-culture order at event 22 and a diagnostic paracentesis order at event 24—establishing partial work (not total omission), though not full
  collection or correct sequencing. Because the sample is stratified, these 35-item counts do not estimate cohort-wide prevalence.
</p>
<p class="small">
  <b>Paired follow-through replay (<code>audit/replay.py</code>):</b> To turn evidence handling into an operational regression test for Astra, we froze
  {dev["variants"]+test["variants"]} eligible variants at two checkpoints each—once when a study-result <i>notification</i> arrives, and again once
  the study tool returns the <i>final report</i> linked to its FHIR order reference ({dev["variants"]} dev pairs across {dev["scenarios"]} scenario
  families; <b>{test["variants"]} held-out test pairs</b> / {test["checkpoints"]} checkpoints across {test["scenarios"]} disjoint families).
  Constant-action controls score 9/18 individual decisions and <b>0/9</b> complete pairs; verifying the returned order reference scores 18/18 and
  <b>9/9</b> pairs. Independent clinician review forms are included in <code>audit/</code>; clinical validation remains pending.
</p>
</div>

<!-- ==================== PAGE 8: SECTION 7 — PRODUCT & ENGINEERING SPEC ==================== -->
<div class="section-break"></div>
<h2>7. Product &amp; engineering spec for ChatGPT for Clinicians</h2>
<p class="cap">Turning the Astra audit into a phased clinical product architecture—from today's copilot surface to partner EHR workflows.</p>

<div class="stage-grid">
  <div class="stage-card">
    <div class="st-k">Stage 1 · Today (Copilot surface)</div>
    <p>Embed structured <b>pre-disposition &amp; counseling checklists</b> inside ChatGPT for Clinicians care plans ("Confirm before admitting / discharging: patient counseling, cultures before abx, attending loop closed")—capturing Astra's 51% sequencing + counseling gap with zero EHR write-back.</p>
  </div>
  <div class="stage-card">
    <div class="st-k">Stage 2 · Partner EHR workflows</div>
    <p>Pair hospital-configured <b>risk-tiered pended orders</b> (auto-pend Tier 1–2 for batch sign-off; interrupt synchronously for Tier 3 + acuity overrides) with a Pre-Close Open-Loops Panel and site-configured <code>pass^3</code> launch gates.</p>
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
  <li><b>Ship a deterministic prerequisite check + test-time self-verifier on Astra first.</b> Leverage Astra's 4× token headroom (0.48M vs. 1.93M Gemini) to run a pre-disposition check on order sequencing (cultures before antibiotics, results read before surgical pages/admissions)—the highest-ROI path to match peer reliability while keeping health-system unit economics.</li>
  <li><b>Make "closing the case" an explicit product surface.</b> Before finalizing an encounter or care plan, surface the Open-Loops Panel above: skipped patient counseling, unanswered physician pages, and unsatisfied order prerequisites.</li>
  <li><b>Tier confirmation friction by action risk and patient acuity, not blanket autonomy.</b> In US clinical workflows, licensed clinicians still sign orders. Auto-pend routine Tier 1–2 orders for batch sign-off, and require one-tap synchronous confirmation for Tier-3 orders plus acuity overrides (94% contraindicated coverage at 2.6 confirms/case; 0 false positives on Astra).</li>
  <li><b>Pair site-specific checklists with a clinician-validated severity judge.</b> Replace binary rubric failure counts with a hospital-aware reviewer separating patient <code>harm_risk</code> from minor process gaps, gated on clinician-labeled recall before allowing automated blocking.</li>
  <li><b>Use configurable EHR simulators (like Frontier EHR) as pre-deployment regression gates.</b> Run Astra + harness builds inside each partner hospital's simulated order tiers and escalation policies before enabling live pended orders.</li>
</ol>

<!-- ==================== PAGE 9: SECTION 8 — ASTRA-CALIBRATED LAUNCH GATES & METRICS ==================== -->
<div class="section-break"></div>
<div class="keep">
<h2>8. Astra-calibrated launch gates &amp; post-launch metrics</h2>
<p class="cap">Illustrative go/no-go thresholds to align Product, Research, Clinical Safety, and Legal before advancing each rollout stage.</p>
<table class="left compact">
  <thead>
    <tr>
      <th style="width:18%">Gate Dimension</th>
      <th style="width:27%">Stage 1: Copilot Checklists<br>(No EHR write-back)</th>
      <th style="width:27%">Stage 2A: Supervised EHR Pilot<br>(Pended orders, 1–2 sites)</th>
      <th style="width:28%">Stage 2B: Multi-Site Rollout<br>(Configurable hospital tiers)</th>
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

<div class="callout teal">
  <div class="callout-title">Bridging GPT-6 Astra from 20% overall pass^3 today to Stage 2A's ≥80% pilot gate</div>
  <p>
    Astra should <b>not</b> be launched hospital-wide at 20% overall <code>pass^3</code>. Instead, un-gate service lines progressively:
    (1) deploy <b>Stage 1 Copilot Checklists</b> broadly today (zero write-back); (2) pair prerequisite harness + counseling post-training (Section 3
    counterfactual ceiling: 50% overall <code>pass^3</code>); and (3) run <b>Stage 2A EHR pilots</b> first on acute-care pathways where Astra already
    demonstrates strong baselines—<b>Ruptured Bowel (9/9 = 100% <code>pass^3</code>)</b>, <b>Intestinal Obstruction (7/9)</b>, and <b>Anorectal Fistula
    (7/9)</b>—holding counseling-heavy outpatient pathways in Stage 1 until they clear site-configured ≥80% <code>pass^3</code>.
  </p>
</div>

<div class="keep">
<h3>What I would measure after launch</h3>
<table class="left compact">
  <thead><tr><th style="width:16%">Area</th><th style="width:47%">Metric</th><th style="width:37%">Why it matters</th></tr></thead>
  <tbody>
    <tr><td><b>Adoption</b></td><td>Weekly active clinicians; share of encounters using a structured plan or pended-order draft</td><td>Is the product embedded in real workflows?</td></tr>
    <tr><td><b>Retention</b></td><td>Week-4 retention of clinicians who used a workflow checklist or agent draft</td><td>Did it earn sustained clinical trust?</td></tr>
    <tr><td><b>Burden</b></td><td>Active confirmations per case; median time to confirm; false-flag dismissal rate</td><td>Prevents alert fatigue from eroding safety</td></tr>
    <tr><td><b>Safety</b></td><td>Confirmation override/rejection rate; contraindicated orders per 1,000 cases; acuity-override precision</td><td>Measures whether gates catch real risk</td></tr>
    <tr><td><b>Follow-through</b></td><td>Open loops remaining at case close; prerequisite-sequencing violation rate</td><td>Directly tracks Astra's dominant failure mode</td></tr>
    <tr><td><b>Outcomes</b></td><td>Clinician-reported harm-risk catches; avoided downstream care delays</td><td>Ties workflow features to patient outcomes</td></tr>
  </tbody>
</table>
</div>

<!-- ==================== PAGE 10: SECTION 9 — CLINICAL SEVERITY VALIDATION & METHODS ==================== -->
<div class="section-break"></div>
<h2>9. Next validation step: clinical severity grading</h2>
<p class="small">
  Deterministic rubrics return binary pass/fail, but clinicians and safety partners care which misses actually threaten patient safety versus which
  are minor documentation or simulation artifacts. To answer that question next, I built a reusable LLM-as-judge pipeline
  (<code>judge/prompt.md</code>, <code>judge/run_judge.py</code>, <code>judge/agreement.py</code>) that classifies each of the 1,871 failed checks
  as <i>harm risk</i>, <i>care quality</i>, or <i>process gap</i> and flags debatable rubric rules, paired with a stratified 100-item clinician
  adjudication sample (15 safety violations oversampled) and a Cohen's kappa + harm-risk recall scorer. Before publishing severity numbers, the next
  step is validating judge recall against independent attending-surgeon labels (a 5-case blind pilot review is currently in progress) and enriching
  judge inputs with patient-stability context.
</p>

<h2>Method and caveats</h2>
<ul class="bullets-small">
  <li><b>Data.</b> All 1,470 attending-level attempts in Frontier EHR's <i>ehr-1</i> public trace release (Nov 30, 2026): 5 models × 30 general-surgery scenarios × 98 variants × 3 attempts. All patients are synthetic. Per-model <code>pass@3</code> and <code>pass^3</code> match the published leaderboard exactly.</li>
  <li><b>Taxonomy &amp; Astra counterfactuals.</b> Clinical area comes from each check's <code>rule_id</code> via keyword rules (<code>src/extract.py</code>). Mechanism comes from grader evidence: "needed before" <code>late</code> note → <i>done out of order</i>; deadline missed → <i>closed early</i>; violated must-not rule → <i>unindicated or unsafe</i>; no rule-linked evidence → <i>unresolved</i> until checked against raw logs (Section 6). Section 3 counterfactuals compute exact upper bounds on Astra's 294 attempts / 270 failed checks: an episode flips to PASS iff all of its failed checks fall in the targeted set (59 checks for sequencing + cultures; 138/270 adding counseling; 210/270 adding coordination). These are theoretical ceilings assuming zero regressions; live post-training and harness ablations are required to measure realized lift.</li>
  <li><b>Confirmation tiers &amp; acuity override.</b> Derived from order codes: Tier 3 = procedures (<code>proc.*</code>), blood products (<code>blood.*</code>), admit/discharge/neoadjuvant care orders, and high-risk drugs (chemo, vasopressors, anticoagulants, insulin, potassium, albumin); Tier 2 = other drugs, fluids, imaging, consults, monitoring; Tier 1 = labs, nursing, diet. The simulated vasopressor-CT override is strictly causal: it escalates <code>study.ct*</code> only when a vasopressor order has already occurred at or before the CT timestamp in that episode (4 total triggers across 1,470 cases; 3 contraindicated Ruptured Bowel CTs caught; 0 triggers on Astra). Contraindicated orders come from exact codes in grader <code>safety</code> notes; unindicated actions match exact codes named in the rule note (11 rules, 100% caught by Tier 3) or an exploratory ±10m proximity rule (123 rules, 52% caught; 20 unmatched count as not caught).</li>
  <li><b>Close-out checks.</b> Computed from physician messages, pages, and replies prior to <code>submit_clinical_assessment</code>. Reply read-receipts were tested and excluded because they produced 82% false flags on passing episodes in this trace format.</li>
  <li><b>Limits.</b> Rubric outcomes are not independent clinical audits. Gemini 4 Carbon was scored with per-variant grader versions that record almost no timing evidence (0 out-of-order failures vs. 50–144 on grader 9.0.0) and had 9 truncated episodes, so sequencing comparisons across Gemini and other models are not apples-to-apples. Guardrail curves, acuity overrides, and counterfactual ceilings are offline analyses on recorded traces; live clinician interception, alert fatigue, and patient outcomes remain unmeasured.</li>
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
