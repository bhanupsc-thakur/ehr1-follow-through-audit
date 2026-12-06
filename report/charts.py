"""Static charts for the PDF write-up (PNG, 2x)."""
import json, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
DASH = os.path.join(ROOT, 'out', 'dash')
OUT = os.path.join(ROOT, 'report', 'img'); os.makedirs(OUT, exist_ok=True)
FD = os.path.join(ROOT, 'report', 'fonts') + os.sep
for f in ('FiraSans-Regular.ttf', 'FiraSans-Medium.ttf', 'FiraSans-SemiBold.ttf'):
    fm.fontManager.addfont(FD + f)
plt.rcParams.update({'font.family': 'Fira Sans', 'font.size': 9, 'axes.edgecolor': '#cfcfcf', 'axes.linewidth': 0.8,
                     'xtick.color': '#666666', 'ytick.color': '#666666', 'text.color': '#191919',
                     'axes.labelcolor': '#666666', 'savefig.dpi': 220})
C = ['#257de0', '#f47230', '#00b894', '#f2a600']
INK, MUTED, GRID = '#191919', '#666666', '#e6e6e6'
rows = lambda n: json.load(open(os.path.join(DASH, n + '.json')))['rows']
pct = lambda v: f'{round(v * 100)}%'


def clean(ax, grid_axis='x'):
    for s in ('top', 'right', 'left'):
        ax.spines[s].set_visible(False)
    ax.tick_params(length=0)
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


# 1. Reliability dumbbell
m = sorted(rows('models'), key=lambda r: r['pass_at_3'])
fig, ax = plt.subplots(figsize=(6.6, 2.5))
for i, r in enumerate(m):
    ax.plot([r['pass_all_3'], r['pass_at_3']], [i, i], color='#bdbdbd', lw=2, zorder=1)
    ax.scatter([r['pass_all_3']], [i], s=60, color=C[0], edgecolor='white', linewidth=1.5, zorder=2)
    ax.scatter([r['pass_at_3']], [i], s=60, color=C[1], edgecolor='white', linewidth=1.5, zorder=2)
    ax.text(r['pass_at_3'] + 0.02, i, pct(r['pass_at_3']), va='center', fontsize=8.5, color=INK)
    ax.text(r['pass_all_3'] - 0.02, i, pct(r['pass_all_3']), va='center', ha='right', fontsize=8.5, color=INK)
ax.set_yticks(range(len(m)), [r['model'] for r in m], color=INK)
ax.set_xlim(-0.06, 1); ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
clean(ax)
ax.scatter([], [], color=C[0], s=40, label='Passed all 3 attempts'); ax.scatter([], [], color=C[1], s=40, label='Passed at least 1 of 3')
ax.legend(loc='lower right', frameon=False, fontsize=8.5, labelcolor=MUTED)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'reliability.png')); plt.close(fig)

# 2. Taxonomy stacked bars
mechs = ['Unresolved', 'Done out of order', 'Closed early or too late', 'Unindicated or unsafe']
tax = rows('taxonomy')
doms = {}
for r in tax:
    doms.setdefault(r['domain'], {k: 0 for k in mechs})[r['mechanism']] += r['failures']
order = sorted(doms, key=lambda d: sum(doms[d].values()))
fig, ax = plt.subplots(figsize=(6.6, 3.0))
left = [0] * len(order)
for ci, k in enumerate(mechs):
    vals = [doms[d][k] for d in order]
    ax.barh(range(len(order)), vals, left=left, color=C[ci], height=0.62, edgecolor='white', linewidth=1.2, label=k)
    left = [a + b for a, b in zip(left, vals)]
for i, t in enumerate(left):
    ax.text(t + 6, i, f'{t:,}', va='center', fontsize=8.5, color=INK)
ax.set_yticks(range(len(order)), order, color=INK)
ax.set_xlabel('Failed rubric checks')
clean(ax)
ax.legend(loc='lower right', frameon=False, fontsize=8, labelcolor=MUTED)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'taxonomy.png')); plt.close(fig)

# 3. Top checks
top = sorted(rows('top_checks'), key=lambda r: r['failures'])
fig, ax = plt.subplots(figsize=(6.6, 2.5))
ax.barh(range(len(top)), [r['failures'] for r in top], color=C[0], height=0.6)
for i, r in enumerate(top):
    ax.text(r['failures'] + 3, i, str(r['failures']), va='center', fontsize=8.5, color=INK)
ax.set_yticks(range(len(top)), [r['check'] for r in top], color=INK, fontsize=8.5)
clean(ax)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'top_checks.png')); plt.close(fig)

# 4. Approval gate trade-off
g = sorted(rows('gate'), key=lambda r: r['orders_autonomous'])
fig, ax = plt.subplots(figsize=(6.6, 3.0))
xs = [r['orders_autonomous'] for r in g]
for ci, (k, lab) in enumerate([('contraindicated_orders_caught', 'Contraindicated orders routed to a clinician'),
                               ('unindicated_actions_caught', 'Unindicated actions routed to a clinician')]):
    ax.plot(xs, [r[k] for r in g], color=C[ci], lw=2, marker='o', ms=6, mec='white', mew=1.5, label=lab)
hi = next(r for r in g if r['policy'] == 'High-risk orders')
ax.annotate(f"Approve high-risk orders only:\n{pct(hi['contraindicated_orders_caught'])} of contraindicated orders routed,\n"
            f"{pct(hi['orders_autonomous'])} of orders autonomous, {hi['approvals_per_episode']} approvals per case",
            xy=(hi['orders_autonomous'], hi['contraindicated_orders_caught']), xytext=(0.30, 0.06), fontsize=8, color=INK,
            arrowprops=dict(arrowstyle='-', color='#9c9c9c', lw=0.8))
for r in g:
    ax.text(r['orders_autonomous'], -0.13, r['policy'], ha='center', fontsize=7.5, color=MUTED, transform=ax.get_xaxis_transform())
ax.set_xlim(-0.05, 1.05); ax.set_ylim(-0.03, 1.05)
ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0)); ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
ax.set_xlabel('Orders the agent places without approval', labelpad=16)
clean(ax, 'y')
ax.legend(loc='center left', bbox_to_anchor=(0, 0.52), frameon=False, fontsize=8, labelcolor=MUTED)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'gate.png')); plt.close(fig)
print('charts written')

# 5. GPT-6 Astra failure mix vs other models
ast = json.load(open(os.path.join(DASH, 'astra.json')))
mix = sorted(ast['mix'], key=lambda r: r['astra'] + r['others_mean'])
fig, ax = plt.subplots(figsize=(6.6, 3.0))
import numpy as np
yy = np.arange(len(mix)); h = 0.36
ax.barh(yy + h / 2, [r['astra'] for r in mix], height=h, color=C[0], label='GPT-6 Astra')
ax.barh(yy - h / 2, [r['others_mean'] for r in mix], height=h, color='#bdbdbd', label='Other four models, average')
for i, r in enumerate(mix):
    ax.text(r['astra'] + 0.008, i + h / 2, f"{r['astra']:.2f}", va='center', fontsize=8, color=INK)
    ax.text(r['others_mean'] + 0.008, i - h / 2, f"{r['others_mean']:.2f}", va='center', fontsize=8, color=MUTED)
ax.set_yticks(yy, [r['domain'] for r in mix], color=INK)
ax.set_xlabel('Failed checks per attempt')
clean(ax)
ax.legend(loc='lower right', frameon=False, fontsize=8, labelcolor=MUTED)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'astra_mix.png')); plt.close(fig)
print('astra chart written')
