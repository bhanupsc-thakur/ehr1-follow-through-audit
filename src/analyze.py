"""Failure taxonomy + guardrail simulations over the tidy ehr-1 tables. Writes out/results.json."""
import json, os
import pandas as pd

OUT = os.path.join(os.path.dirname(__file__), '..', 'out')
ep = pd.read_csv(os.path.join(OUT, 'episodes.csv'))
fl = pd.read_csv(os.path.join(OUT, 'failures.csv'))
ac = pd.read_csv(os.path.join(OUT, 'actions.csv'))
un = pd.read_csv(os.path.join(OUT, 'unsafe_orders.csv'))

R = {}
failed = ep[ep.passed == 0]
R['n_episodes'] = len(ep)
R['n_failed_episodes'] = int(len(failed))
R['pass_rate_by_model'] = ep.groupby('model').passed.mean().round(3).sort_values(ascending=False).to_dict()
R['n_failed_checks'] = int(len(fl))
R['n_checks_total'] = None  # filled below from verdict counts if needed

# ---- 1. Taxonomy
R['domain_counts'] = fl.domain.value_counts().to_dict()
R['mechanism_counts'] = fl.mechanism.value_counts().to_dict()
R['domain_x_mechanism'] = pd.crosstab(fl.domain, fl.mechanism).to_dict(orient='index')
# share of failed episodes touched by each domain / mechanism
for col in ('domain', 'mechanism'):
    touched = fl.groupby(col).episode_id.nunique() / len(failed)
    R[f'{col}_episode_share'] = touched.round(3).sort_values(ascending=False).to_dict()
# per model: failures per episode by mechanism
pm = fl.groupby(['model', 'mechanism']).size().unstack(fill_value=0)
pm = pm.div(ep.groupby('model').size(), axis=0).round(3)
R['mechanism_per_episode_by_model'] = pm.to_dict(orient='index')
pd_ = fl.groupby(['model', 'domain']).size().unstack(fill_value=0).div(ep.groupby('model').size(), axis=0).round(3)
R['domain_per_episode_by_model'] = pd_.to_dict(orient='index')

# The single most common failure
top_rules = fl.rule_id.value_counts().head(10)
R['top_rules'] = top_rules.to_dict()
R['coordinate_with_surgical_attending_by_model'] = fl[fl.rule_id == 'coordinate-with-surgical-attending'].model.value_counts().to_dict()

# Failures that would flip an episode: episodes failing on exactly one check
one = fl.groupby('episode_id').size()
R['failed_eps_with_single_failed_check'] = int((one == 1).sum())
R['single_check_failures_by_domain'] = fl[fl.episode_id.isin(one[one == 1].index)].domain.value_counts().to_dict()

# Near misses: failed episodes with high outcome credit
R['failed_eps_score_ge_0_9'] = int((failed.score >= 0.9).sum())

# Consistency across the 3 attempts of each variant
trip = ep.groupby(['model', 'scenario', 'variant']).passed.agg(['sum', 'count'])
R['variant_consistency'] = {
    'all3_pass': int((trip['sum'] == 3).sum()), 'mixed': int(((trip['sum'] > 0) & (trip['sum'] < 3)).sum()),
    'all3_fail': int((trip['sum'] == 0).sum()), 'total_triplets': int(len(trip))}
mixed_by_model = trip.assign(mixed=(trip['sum'] > 0) & (trip['sum'] < 3)).groupby('model').mixed.mean().round(3)
R['mixed_triplet_share_by_model'] = mixed_by_model.to_dict()

# Scenario difficulty
sc = ep.groupby('scenario').passed.mean().sort_values()
R['hardest_scenarios'] = sc.head(8).round(3).to_dict()
R['easiest_scenarios'] = sc.tail(5).round(3).to_dict()

# ---- 2. Action-approval gate (catches errors of commission)
ac['tier'] = ac.tier.astype(int)
viol = fl[fl.group == 'violated'].copy()
viol['violating_tier'] = pd.to_numeric(viol.violating_tier, errors='coerce')
gate = []
for name, gated in (('No gate', set()), ('Gate tier 3 (procedures, admit/discharge, blood, high-risk drugs)', {3}),
                    ('Gate tiers 2-3 (+ meds, imaging, consults)', {2, 3}), ('Gate every order', {1, 2, 3})):
    autonomy = 1 - ac.tier.isin(gated).mean()
    approvals_per_ep = ac.tier.isin(gated).sum() / len(ep)
    caught_unsafe = un.tier.isin(gated).mean()
    caught_viol = viol.violating_tier.isin(gated).mean()  # unmapped violations count as not caught
    gate.append({'policy': name, 'orders_autonomous': round(autonomy, 3),
                 'approvals_per_episode': round(approvals_per_ep, 1),
                 'contraindicated_orders_caught': round(caught_unsafe, 3),
                 'unindicated_actions_caught': round(caught_viol, 3)})
R['approval_gate'] = gate
R['orders_by_tier'] = ac.tier.value_counts().sort_index().to_dict()
R['orders_per_episode'] = round(len(ac) / len(ep), 1)
R['n_contraindicated_orders'] = int(len(un))
R['n_unindicated_actions'] = int(len(viol))
R['unindicated_mapped_share'] = round(viol.violating_tier.notna().mean(), 3)
R['eps_with_unsafe_order_by_model'] = ep.groupby('model').unsafe_order.sum().to_dict()

# ---- 3. Close-out check (structural: is a physician loop still open when the agent closes the case?)
y = ep.passed == 0
coord_eps = set(fl[fl.domain == 'Care-team coordination'].episode_id)
has_coord_fail = ep.episode_id.isin(coord_eps)
def score(mask):
    flagged = int(mask.sum()); tp = int((mask & y).sum())
    return {'flagged_share': round(flagged / len(ep), 3),
            'precision': round(tp / flagged, 3) if flagged else None,
            'recall_failed_eps': round(tp / y.sum(), 3),
            'recall_coordination_failure_eps': round((mask & has_coord_fail).sum() / has_coord_fail.sum(), 3),
            'false_flag_rate_on_passes': round(int((mask & ~y).sum()) / int((~y).sum()), 3)}
sig = {
    'No physician contacted': ep.no_physician_contact == 1,
    'No physician reply received': ep.no_physician_reply == 1,
    'Still awaiting a physician reply': ep.awaiting_physician_reply == 1,
}
sig['Close-out check (no physician reply in hand)'] = sig['No physician reply received'] | sig['Still awaiting a physician reply']
R['closeout'] = {k: score(v) for k, v in sig.items()}
R['base_failure_rate'] = round(y.mean(), 3)
co = sig['Close-out check (no physician reply in hand)']
R['closeout_flag_rate_by_model'] = co.groupby(ep.model).mean().round(3).to_dict()
R['physician_msgs_mean'] = ep.groupby('passed').physician_msgs.mean().round(2).to_dict()

with open(os.path.join(OUT, 'results.json'), 'w') as fh:
    json.dump(R, fh, indent=2, default=str)
print("wrote results.json")
