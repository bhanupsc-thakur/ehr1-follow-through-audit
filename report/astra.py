"""GPT-6 Astra vs the other four models: efficiency, safety, failure mix. Writes out/dash/astra.json."""
import json, os
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(ROOT, 'out')
e = pd.read_csv(os.path.join(OUT, 'episodes.csv'))
f = pd.read_csv(os.path.join(OUT, 'failures.csv'))
a = pd.read_csv(os.path.join(OUT, 'actions.csv'))
u = pd.read_csv(os.path.join(OUT, 'unsafe_orders.csv'))
A = 'GPT-6 Astra'
n = e.groupby('model').size()

prof = e.groupby('model').agg(tokens=('episode_tokens', 'median'), tool_calls=('tool_calls', 'median'),
                              close_minute=('close_minute', 'median'), pass_rate=('passed', 'mean'),
                              contraindicated_eps=('unsafe_order', 'sum')).reset_index()
t = e.groupby(['model', 'scenario', 'variant']).passed.sum().reset_index()
prof['pass_at_3'] = prof.model.map(t.groupby('model').passed.apply(lambda s: (s >= 1).mean()))
prof['pass_all_3'] = prof.model.map(t.groupby('model').passed.apply(lambda s: (s == 3).mean()))
prof['unindicated_per_100'] = prof.model.map(f[f.group == 'violated'].groupby('model').size() / n * 100).round(1)

dom = f.groupby(['model', 'domain']).size().unstack(fill_value=0).div(n, axis=0)
domains = [d for d in dom.columns if d != 'Assessment & documentation']
mix = [{'domain': d, 'astra': round(dom.loc[A, d], 3),
        'others_mean': round(dom.drop(index=A)[d].mean(), 3),
        'kimi': round(dom.loc['Kimi K3.1 Pro', d], 3), 'gemini': round(dom.loc['Gemini 4 Carbon', d], 3)} for d in domains]

fa = f[f.model == A]
ea = e[e.model == A]
one = fa.groupby('episode_id').size()
aa = a[a.model == A]
va = fa[fa.group == 'violated'].copy(); va['vt'] = pd.to_numeric(va.violating_tier, errors='coerce')
sc = ea.groupby('scenario').passed.mean()
field = e[e.model != A].groupby('scenario').passed.mean()
diff = (sc - field).sort_values()
co = (e.no_physician_reply == 1) | (e.awaiting_physician_reply == 1)
ma, y = e.model == A, e.passed == 0
facts = {
    'failed_attempts': int((ea.passed == 0).sum()),
    'single_check_failed': int((one == 1).sum()),
    'single_check_share': round((one == 1).sum() / (ea.passed == 0).sum(), 3),
    'counseling_never_done': int(((fa.domain == 'Patient interview & counseling') & (fa.mechanism == 'Never done')).sum()),
    'counseling_total': int((fa.domain == 'Patient interview & counseling').sum()),
    'admission_out_of_order': int(((fa.domain == 'Disposition (admit / discharge / follow-up)') & (fa.mechanism == 'Acted before a required prerequisite')).sum()),
    'zero_pass_scenarios': sorted(sc[sc == 0].index.tolist()),
    'worse_than_field': {k: round(v, 2) for k, v in diff.head(3).items()},
    'better_than_field': {k: round(v, 2) for k, v in diff.tail(3).items()},
    'contraindicated_orders': u[u.model == A].code.tolist(),
    'tier3_orders_autonomous': round(1 - (aa.tier == 3).mean(), 3),
    'tier3_approvals_per_case': round((aa.tier == 3).sum() / len(ea), 1),
    'unindicated_actions': int(len(va)),
    'unindicated_routed_tier3': round((va.vt == 3).mean(), 3),
    'closeout_flagged': round((co & ma).sum() / ma.sum(), 3),
    'closeout_precision': round((co & ma & y).sum() / (co & ma).sum(), 3),
    'closeout_recall': round((co & ma & y).sum() / (ma & y).sum(), 3),
    'top_missed': fa.rule_id.value_counts().head(5).to_dict(),
}
json.dump({'profile': prof.round(4).to_dict(orient='records'), 'mix': mix, 'facts': facts},
          open(os.path.join(OUT, 'dash', 'astra.json'), 'w'), indent=1, default=int)
print(json.dumps(facts, indent=1, default=int)); print(prof.to_string())
