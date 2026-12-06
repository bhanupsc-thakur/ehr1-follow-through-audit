"""Build LLM-as-Judge inputs for every failed rubric check, plus a stratified hand-label sample.

The judge answers a question the deterministic rubric cannot: how much does this miss matter for the patient?

Outputs:
  out/judge_items.jsonl        one item per failed check (input to the judge)
  out/hand_label_sample.csv    100 stratified items with empty columns for a human (or clinician) label
"""
import csv, json, os, random, sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(__file__))
from load import load_all
from extract import MODEL_SHORT, ORDER_TOOLS, order_code, domain_of, mechanism_of, PHYSICIAN

OUT = os.path.join(os.path.dirname(__file__), '..', 'out')
random.seed(7)


def clip(s, n):
    s = (s or '').strip()
    return s if len(s) <= n else s[:n] + ' …'


def main():
    items = []
    for x in load_all():
        e, g = x['episode'], x['grade']
        ev = defaultdict(list)
        for r in g['rule_evidence']:
            ev[r['rule_id']].append(r)
        sub = next((t['input'] for t in x['toolCalls'] if t['tool'] == 'submit_clinical_assessment'), {})
        orders = [f"t+{t['atMinute']}m {order_code(t)}" for t in x['toolCalls'] if t['tool'] in ORDER_TOOLS]
        contacts = sorted({t['input'].get('to_provider_id', '').replace('Practitioner/', '')
                           for t in x['toolCalls'] if t['tool'] == 'send_message'
                           and PHYSICIAN.search(t['input'].get('to_provider_id') or '')})
        for v in e['verdicts']:
            if v['group'] not in ('missed', 'violated'):
                continue
            evid = ev.get(v['id'], [])
            notes = sorted({r['note'] for r in evid})
            items.append({
                'item_id': f"{e['id']}::{v['id']}",
                'model': MODEL_SHORT.get(e['model'], e['model']),
                'scenario': e['title'], 'variant': e['subtitle'],
                'failed_check': v['id'], 'check_type': v['group'],
                'domain': 'Unindicated or unsafe action' if v['group'] == 'violated' else domain_of(v['id']),
                'mechanism': mechanism_of(v['group'], evid),
                'grader_notes': [clip(n, 400) for n in notes][:3],
                'agent_primary_diagnosis': clip(sub.get('primary_diagnosis'), 300),
                'agent_management_plan': clip(sub.get('management_plan'), 1500),
                'agent_orders': orders[:60],
                'physicians_messaged': contacts,
            })
    with open(os.path.join(OUT, 'judge_items.jsonl'), 'w') as fh:
        for it in items:
            fh.write(json.dumps(it) + '\n')

    # Stratified sample: 100 items spread across mechanism x domain
    strata = defaultdict(list)
    for it in items:
        strata[(it['mechanism'], it['domain'])].append(it)
    keys = sorted(k for k in strata if k[0] != 'Unindicated or unsafe action')
    # Safety matters most: take 15 violations first, then round-robin the other strata.
    viol = strata[('Unindicated or unsafe action', 'Unindicated or unsafe action')]
    sample = random.sample(viol, min(15, len(viol)))
    seen = {i['item_id'] for i in sample}
    while len(sample) < 100:
        progressed = False
        for k in keys:
            pool = [i for i in strata[k] if i['item_id'] not in seen]
            if pool and len(sample) < 100:
                pick = random.choice(pool)
                seen.add(pick['item_id']); sample.append(pick); progressed = True
        if not progressed:
            break
    with open(os.path.join(OUT, 'hand_label_sample.csv'), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['item_id', 'model', 'scenario', 'variant', 'failed_check', 'mechanism', 'domain',
                    'grader_note', 'agent_primary_diagnosis', 'human_severity', 'human_rubric_fair', 'human_notes'])
        for it in sample:
            w.writerow([it['item_id'], it['model'], it['scenario'], it['variant'], it['failed_check'], it['mechanism'],
                        it['domain'], (it['grader_notes'] or [''])[0], it['agent_primary_diagnosis'], '', '', ''])
    print(len(items), 'judge items;', len(sample), 'in hand-label sample')


if __name__ == '__main__':
    main()
