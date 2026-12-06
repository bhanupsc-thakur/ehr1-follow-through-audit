"""Compare judge labels with human labels on the hand-label sample, and summarize judge severity overall.

Fill human_severity (harm_risk / care_quality / process_gap) and human_rubric_fair (yes / debatable / no)
in out/hand_label_sample.csv, run the judge on the sample, then:
  python3 judge/agreement.py
"""
import csv, json, os
from collections import Counter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
judge = {}
for l in open(os.path.join(ROOT, 'out', 'judge_labels.jsonl')):
    j = json.loads(l); judge[j['item_id']] = j
human = [r for r in csv.DictReader(open(os.path.join(ROOT, 'out', 'hand_label_sample.csv'))) if r['human_severity'].strip()]


def kappa(pairs):
    n = len(pairs)
    if not n:
        return None
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb.get(k, 0) for k in ca) / (n * n)
    return round((po - pe) / (1 - pe), 3) if pe < 1 else 1.0


for field, hfield in (('severity', 'human_severity'), ('rubric_fair', 'human_rubric_fair')):
    pairs = [(r[hfield].strip(), judge[r['item_id']][field]) for r in human if r['item_id'] in judge and r[hfield].strip()]
    if not pairs:
        print(field, ': no overlapping labels yet'); continue
    agree = sum(a == b for a, b in pairs) / len(pairs)
    print(f'{field}: n={len(pairs)}  agreement={agree:.1%}  cohen_kappa={kappa(pairs)}')
    conf = Counter(pairs)
    print('  confusion (human -> judge):', dict(conf))
    if field == 'severity':
        hr = [(a, b) for a, b in pairs if a == 'harm_risk']
        if hr:
            print(f'  judge recall on human harm_risk: {sum(b == "harm_risk" for _, b in hr) / len(hr):.1%} (n={len(hr)})')

print('\nJudge severity over all labeled items:', dict(Counter(j['severity'] for j in judge.values())))
