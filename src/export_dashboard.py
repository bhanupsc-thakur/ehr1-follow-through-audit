"""Write the small tables the write-up page draws, as {rows, meta} JSON with the code that made them."""
import json, os
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(ROOT, 'out')
DASH = os.path.join(OUT, 'dash'); os.makedirs(DASH, exist_ok=True)
ep = pd.read_csv(os.path.join(OUT, 'episodes.csv'))
fl = pd.read_csv(os.path.join(OUT, 'failures.csv'))
R = json.load(open(os.path.join(OUT, 'results.json')))
SRC = {n: open(os.path.join(ROOT, 'src', n)).read() for n in ('extract.py', 'analyze.py', 'export_dashboard.py')}
INPUT = 'ehr-1 trace release 2026-11-30 (1,470 attending-level attempts, 5 models), frontierehr.com/research/ehr-1'


def write(name, rows, scripts):
    meta = [{'label': 'Input', 'value': INPUT}] + [
        {'label': s, 'value': SRC[s], 'type': 'code', 'lang': 'python'} for s in scripts]
    with open(os.path.join(DASH, f'{name}.json'), 'w') as fh:
        json.dump({'rows': rows, 'meta': meta}, fh)


# Models: per-attempt pass rate, pass@3, pass^3 (all three attempts), unsafe orders
t = ep.groupby(['model', 'scenario', 'variant']).passed.sum().reset_index()
models = []
for m, g in ep.groupby('model'):
    tm = t[t.model == m]
    f = fl[fl.model == m]
    models.append({'model': m, 'episodes': int(len(g)), 'pass_rate': round(g.passed.mean(), 4),
                   'pass_at_3': round((tm.passed >= 1).mean(), 4), 'pass_all_3': round((tm.passed == 3).mean(), 4),
                   'episodes_with_contraindicated_order': int(g.unsafe_order.sum()),
                   'failed_checks_per_episode': round(len(f) / len(g), 3)})
models.sort(key=lambda r: -r['pass_at_3'])
write('models', models, ['extract.py', 'export_dashboard.py'])

# Taxonomy: domain x mechanism group
MECH = {'Never done': 'Unresolved', 'Acted before a required prerequisite': 'Done out of order',
        'Closed the case before follow-through': 'Closed early or too late', 'Missed a time window': 'Closed early or too late',
        'Unindicated or unsafe action': 'Unindicated or unsafe'}
fl['mech'] = fl.mechanism.map(MECH)
tax = fl.groupby(['domain', 'mech']).size().reset_index(name='failures')
tax = [{'domain': r.domain, 'mechanism': r.mech, 'failures': int(r.failures)} for r in tax.itertuples()]
write('taxonomy', tax, ['extract.py', 'export_dashboard.py'])

# Top failed checks
top = fl.groupby(['rule_id', 'domain']).size().reset_index(name='failures').sort_values('failures', ascending=False).head(8)
write('top_checks', [{'check': r.rule_id, 'domain': r.domain, 'failures': int(r.failures)} for r in top.itertuples()],
      ['extract.py', 'export_dashboard.py'])

# Approval gate policies
short = {'No gate': 'No approvals', 'Gate tier 3 (procedures, admit/discharge, blood, high-risk drugs)': 'High-risk orders',
         'Gate tiers 2-3 (+ meds, imaging, consults)': '+ meds, imaging, consults', 'Gate every order': 'Every order'}
gate = [{'policy': short[g['policy']], 'policy_detail': g['policy'], 'orders_autonomous': g['orders_autonomous'],
         'approvals_per_episode': g['approvals_per_episode'],
         'contraindicated_orders_caught': g['contraindicated_orders_caught'],
         'unindicated_actions_caught': g['unindicated_actions_caught']} for g in R['approval_gate']]
write('gate', gate, ['extract.py', 'analyze.py', 'export_dashboard.py'])

# Close-out check signals
co = [{'signal': k, **v} for k, v in R['closeout'].items()]
write('closeout', co, ['extract.py', 'analyze.py', 'export_dashboard.py'])

# Headline facts
n_fail = int((ep.passed == 0).sum())
one = fl.groupby('episode_id').size()
facts = {
    'episodes': len(ep),
    'failed_share': round(n_fail / len(ep), 4),
    'failed_checks': len(fl),
    'never_done_share': round((fl.mechanism == 'Never done').mean(), 4),
    'out_of_order_share': round((fl.mechanism == 'Acted before a required prerequisite').mean(), 4),
    'coordination_share_of_failures': round((fl.domain == 'Care-team coordination').mean(), 4),
    'coordination_share_of_failed_eps': round(fl[fl.domain == 'Care-team coordination'].episode_id.nunique() / n_fail, 4),
    'single_check_failed_eps_share': round((one == 1).sum() / n_fail, 4),
    'mixed_triplets_share': round(R['variant_consistency']['mixed'] / R['variant_consistency']['total_triplets'], 4),
    'contraindicated_orders': R['n_contraindicated_orders'],
    'tier3_orders_autonomous': gate[1]['orders_autonomous'],
    'tier3_approvals_per_episode': gate[1]['approvals_per_episode'],
    'tier3_contraindicated_caught': gate[1]['contraindicated_orders_caught'],
    'tier3_unindicated_caught': gate[1]['unindicated_actions_caught'],
    'closeout_precision': R['closeout']['Close-out check (no physician reply in hand)']['precision'],
    'closeout_recall': R['closeout']['Close-out check (no physician reply in hand)']['recall_failed_eps'],
    'closeout_flagged_share': R['closeout']['Close-out check (no physician reply in hand)']['flagged_share'],
    'base_failure_rate': R['base_failure_rate'],
    'top_check_failures': int(top.failures.iloc[0]),
}
write('facts', [{'key': k, 'value': v} for k, v in facts.items()], ['extract.py', 'analyze.py', 'export_dashboard.py'])
print(json.dumps(models, indent=1)); print(json.dumps(facts, indent=1)); print(tax)
