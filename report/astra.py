"""GPT-6 Astra vs peer models: efficiency, safety, failure mix, and exact single-miss audit.

Pure Python stdlib (no pandas required). Writes out/dash/astra.json.
"""
import csv
import json
import os
import statistics
from collections import Counter, defaultdict

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(ROOT, 'out')
A = 'GPT-6 Astra'
G = 'Gemini 4 Carbon'
K = 'Kimi K3.1 Pro'


def read_csv(name):
    with open(os.path.join(OUT, name), newline='') as fh:
        return list(csv.DictReader(fh))


def main():
    ep = read_csv('episodes.csv')
    fl = read_csv('failures.csv')
    ac = read_csv('actions.csv')
    un = read_csv('unsafe_orders.csv')

    models = sorted({r['model'] for r in ep})
    ep_by_m = defaultdict(list)
    for r in ep:
        ep_by_m[r['model']].append(r)
    fl_by_m = defaultdict(list)
    for r in fl:
        fl_by_m[r['model']].append(r)

    # Per-variant triplet pass counts per model
    triplets = defaultdict(lambda: defaultdict(int))
    for r in ep:
        triplets[r['model']][(r['scenario'], r['variant'])] += int(r['passed'])

    # Model profiles
    prof = []
    for m in models:
        rows = ep_by_m[m]
        n = len(rows)
        tvals = list(triplets[m].values())
        mfl = fl_by_m[m]
        viol_n = sum(1 for r in mfl if r['group'] == 'violated')
        prof.append({
            'model': m,
            'tokens': float(statistics.median(float(r['episode_tokens']) for r in rows)),
            'tool_calls': float(statistics.median(float(r['tool_calls']) for r in rows)),
            'close_minute': float(statistics.median(float(r['close_minute']) for r in rows)),
            'pass_rate': round(sum(int(r['passed']) for r in rows) / n, 4),
            'contraindicated_eps': sum(int(r['unsafe_order']) for r in rows),
            'pass_at_3': round(sum(1 for v in tvals if v >= 1) / len(tvals), 4),
            'pass_all_3': round(sum(1 for v in tvals if v == 3) / len(tvals), 4),
            'unindicated_per_100': round(viol_n / n * 100, 1),
            'truncated_eps': sum(int(r['truncated']) for r in rows),
            'out_of_order_checks': sum(1 for r in mfl if r['mechanism'] == 'Acted before a required prerequisite'),
        })
    prof.sort(key=lambda r: r['model'])

    # Failure mix per attempt by clinical domain (all models + peer breakdown)
    domains = sorted({r['domain'] for r in fl if r['domain'] != 'Assessment & documentation'})
    dom_rate = {}
    for m in models:
        n = len(ep_by_m[m])
        c = Counter(r['domain'] for r in fl_by_m[m])
        dom_rate[m] = {d: c[d] / n for d in domains}

    mix = []
    for d in domains:
        others = [dom_rate[m][d] for m in models if m != A]
        mix.append({
            'domain': d,
            'astra': round(dom_rate[A][d], 3),
            'gemini': round(dom_rate[G][d], 3),
            'kimi': round(dom_rate[K][d], 3),
            'others_mean': round(sum(others) / len(others), 3),
        })

    # Single-check failed episodes by model (apples-to-apples peer check)
    single_check_share_by_model = {}
    for m in models:
        mfl = fl_by_m[m]
        ep_cnt = Counter(r['episode_id'] for r in mfl)
        n_fail = sum(1 for r in ep_by_m[m] if int(r['passed']) == 0)
        n_single = sum(1 for c in ep_cnt.values() if c == 1)
        single_check_share_by_model[m] = round(n_single / n_fail, 3) if n_fail else 0.0

    # Astra-specific deep-dive facts
    fa = fl_by_m[A]
    ea = ep_by_m[A]
    aa = [r for r in ac if r['model'] == A]
    ua = [r for r in un if r['model'] == A]

    ep_fail_cnt_a = Counter(r['episode_id'] for r in fa)
    single_ids_a = {eid for eid, c in ep_fail_cnt_a.items() if c == 1}
    fa_single = [r for r in fa if r['episode_id'] in single_ids_a]

    # Scenario pass rates (Astra vs Gemini vs Kimi vs field)
    sc_pass = defaultdict(lambda: defaultdict(list))
    for r in ep:
        sc_pass[r['scenario']][r['model']].append(int(r['passed']))

    zero_pass_scenarios = sorted(
        sc for sc, md in sc_pass.items() if sum(md[A]) == 0
    )
    zero_pass_comparison = {}
    for sc in zero_pass_scenarios:
        zero_pass_comparison[sc] = {
            'astra': f"{sum(sc_pass[sc][A])}/{len(sc_pass[sc][A])}",
            'gemini': f"{sum(sc_pass[sc][G])}/{len(sc_pass[sc][G])}",
            'kimi': f"{sum(sc_pass[sc][K])}/{len(sc_pass[sc][K])}",
        }

    diff_field = {}
    for sc, md in sc_pass.items():
        a_rate = sum(md[A]) / len(md[A])
        others_vals = [v for m, vals in md.items() if m != A for v in vals]
        diff_field[sc] = round(a_rate - (sum(others_vals) / len(others_vals)), 2)
    sorted_diff = sorted(diff_field.items(), key=lambda kv: kv[1])

    # Astra guardrails
    va = [r for r in fa if r['group'] == 'violated']
    va_tier3 = sum(1 for r in va if str(r['violating_tier']).strip() == '3')
    co_a = [r for r in ea if int(r['no_physician_reply']) == 1 or int(r['awaiting_physician_reply']) == 1]
    co_a_tp = sum(1 for r in co_a if int(r['passed']) == 0)
    co_a_fp = sum(1 for r in co_a if int(r['passed']) == 1)
    n_fail_a = sum(1 for r in ea if int(r['passed']) == 0)
    n_pass_a = sum(1 for r in ea if int(r['passed']) == 1)

    # Contraindicated orders missed by tier-3 gate across all models (context-dependent risk)
    tier2_unsafe = Counter(
        (r['scenario'], r['code']) for r in un if str(r['tier']).strip() != '3'
    )

    facts = {
        'failed_attempts': n_fail_a,
        'base_fail_rate': round(n_fail_a / len(ea), 3),
        'single_check_failed': len(single_ids_a),
        'single_check_share': round(len(single_ids_a) / n_fail_a, 3),
        'single_check_share_by_model': single_check_share_by_model,
        'counseling_never_done': sum(
            1 for r in fa
            if r['domain'] == 'Patient interview & counseling' and r['mechanism'] == 'Never done'
        ),
        'counseling_total': sum(1 for r in fa if r['domain'] == 'Patient interview & counseling'),
        'admission_out_of_order': sum(
            1 for r in fa
            if r['domain'] == 'Disposition (admit / discharge / follow-up)'
            and r['mechanism'] == 'Acted before a required prerequisite'
        ),
        'cultures_before_abx_missed': sum(
            1 for r in fa if r['rule_id'] == 'cultures-before-systemic-antibiotics'
        ),
        'zero_pass_scenarios': zero_pass_scenarios,
        'zero_pass_comparison': zero_pass_comparison,
        'worse_than_field': dict(sorted_diff[:3]),
        'better_than_field': dict(sorted_diff[-3:]),
        'contraindicated_orders': [r['code'] for r in ua],
        'tier3_orders_autonomous': round(1 - (sum(1 for r in aa if str(r['tier']) == '3') / len(aa)), 3),
        'tier3_approvals_per_case': round(sum(1 for r in aa if str(r['tier']) == '3') / len(ea), 1),
        'unindicated_actions': len(va),
        'unindicated_routed_tier3': round(va_tier3 / len(va), 3) if va else 0.0,
        'closeout_flagged': round(len(co_a) / len(ea), 3),
        'closeout_precision': round(co_a_tp / len(co_a), 3) if co_a else 0.0,
        'closeout_recall': round(co_a_tp / n_fail_a, 3) if n_fail_a else 0.0,
        'closeout_false_flag_on_passes': round(co_a_fp / n_pass_a, 3) if n_pass_a else 0.0,
        'closeout_false_flag_count': co_a_fp,
        'passing_attempts': n_pass_a,
        'top_single_missed': dict(Counter(r['rule_id'] for r in fa_single).most_common(6)),
        'top_missed_all': dict(Counter(r['rule_id'] for r in fa).most_common(6)),
        'tier2_unsafe_all_models': {f'{sc} | {code}': cnt for (sc, code), cnt in tier2_unsafe.most_common()},
    }

    out_path = os.path.join(OUT, 'dash', 'astra.json')
    with open(out_path, 'w') as fh:
        json.dump({'profile': prof, 'mix': mix, 'facts': facts}, fh, indent=1)
    print('wrote', out_path)
    print('top_single_missed:', facts['top_single_missed'])
    print('single_check_share_by_model:', facts['single_check_share_by_model'])
    print('closeout_false_flag_on_passes:', facts['closeout_false_flag_on_passes'])


if __name__ == '__main__':
    main()
