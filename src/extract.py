"""Turn raw ehr-1 trace records into tidy tables.

Outputs (in out/):
  episodes.csv   one row per scored attempt
  failures.csv   one row per failed rubric check (missed or violated)
  actions.csv    one row per order the agent placed, with a risk tier
"""
import csv, json, os, re, sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(__file__))
from load import load_all

OUT = os.path.join(os.path.dirname(__file__), '..', 'out')

MODEL_SHORT = {
    'Gemini 4 Carbon (HIGH)': 'Gemini 4 Carbon',
    'Kimi K3.1 Pro (reasoning)': 'Kimi K3.1 Pro',
    'GPT-6 Astra (high)': 'GPT-6 Astra',
    'Qwen3.8 2.4T-A95B (reasoning)': 'Qwen3.8',
    'DeepSeek V4.1 Flash (reasoning)': 'DeepSeek V4.1 Flash',
}

# ---------------------------------------------------------------- taxonomy
# WHAT went wrong: clinical domain of the failed check, from its rule id.
# Order matters: first match wins.
DOMAIN_RULES = [
    ('Care-team coordination', r'coordinat|consult|attending|closed-loop|referral|staffing|multidisciplinary|genetic-counseling|oncology-consult|radiation-oncology'),
    ('Patient interview & counseling', r'interview|counsel|communicat|history|elicit|preference|patient-plan|disclosure'),
    ('Disposition (admit / discharge / follow-up)', r'admission|admit|discharge|disposition|followup|follow-up|outpatient|inpatient|surveillance'),
    ('Monitoring & reassessment', r'reassess|nursing|monitor|recheck|io-'),
    ('Diagnostic workup & evidence review', r'stage-|us-before|workup|review|ct|mrcp|imaging|biopsy|culture|staging|ultrasound|colonoscop|endoscop|anoscop|labs|exclusion|confirm|testing|fish|eus|egd|mri|cea|elastase|mapping|differentiate|tissue'),
    ('Assessment & documentation', r'submit|assessment'),
]
TREATMENT = 'Treatment & procedures'


def domain_of(rule_id):
    for name, pat in DOMAIN_RULES:
        if re.search(pat, rule_id):
            return name
    return TREATMENT


# HOW it went wrong: mechanism, from the grader's own evidence for the rule.
MECH_COMMISSION = 'Unindicated or unsafe action'
MECH_PREMATURE = 'Closed the case before follow-through'
MECH_SEQUENCE = 'Acted before a required prerequisite'
MECH_SLOW = 'Missed a time window'
MECH_OMISSION = 'Never done'


def mechanism_of(group, evidence):
    if group == 'violated':
        return MECH_COMMISSION
    roles = [(r['role'], r['note']) for r in evidence]
    if any(role == 'deadline' and 'episode ended' in note for role, note in roles):
        return MECH_PREMATURE
    if any(role == 'deadline' for role, _ in roles):
        return MECH_SLOW
    if any(role == 'late' for role, _ in roles):
        return MECH_SEQUENCE
    return MECH_OMISSION


# ---------------------------------------------------------------- risk tiers
ORDER_TOOLS = {'order_service', 'order_medication', 'order_diet', 'modify_order'}
HIGH_RISK_DRUGS = re.compile(r'chemo|folfox|vasopress|norepinephrine|heparin|enoxaparin|warfarin|insulin|albumin|potassium')


def order_code(t):
    i = t['input']
    return (i.get('orderable_code') or i.get('medication_code') or i.get('diet_code') or '').strip()


def risk_tier(code):
    """3 = irreversible or high-stakes, 2 = treatment or resource commitment, 1 = low risk."""
    c = code.lower()
    fam = c.split('.')[0] if '.' in c else c
    if fam in ('proc', 'blood') or c.startswith(('care.admit', 'care.discharge', 'care.neoadjuvant')):
        return 3
    if fam == 'drug' and HIGH_RISK_DRUGS.search(c):
        return 3
    if fam in ('drug', 'fluid', 'study', 'consult', 'monitoring'):
        return 2
    return 1


# ---------------------------------------------------------------- open loops at close


CODE_RE = re.compile(r'([a-z]+\.[a-z0-9_]+)')


def match_violation(evidence, orders, window=10):
    """Find the order(s) behind a must-not violation.

    1) codes the rule note names explicitly (e.g. `care.admit_surgery`) that the agent actually ordered;
    2) otherwise orders placed within `window` simulated minutes of the grader's cited event.
    Returns [] when nothing plausible is found.
    """
    named = set()
    for r in evidence:
        named |= set(CODE_RE.findall(r['note']))
    if named:
        hits = [o for o in orders if o[0] in named]
        if hits:
            return hits
    mins = [r['seq'] for r in evidence if r['role'] == 'violated']
    for w in range(0, window + 1):
        hits = [o for o in orders for m in mins if abs(o[2] - m) <= w]
        if hits:
            return hits
    return []


def close_minute(x):
    subs = [t['atMinute'] for t in x['toolCalls'] if t['tool'] == 'submit_clinical_assessment']
    return min(subs) if subs else max(t['atMinute'] for t in x['toolCalls'])


PHYSICIAN = re.compile(r'attending|surgeon|consult|oncolog|radiolog|gi-|ir-|specialist|pathologist|oncall', re.I)
NON_PHYSICIAN_REPLY = ('Patient', 'Nurse', 'Clinic nurse')


def open_loops(x):
    """Physician-coordination state at the moment the agent closes the case.

    A product could check these automatically before letting an agent submit.
    (Read-receipts for replies are not reliable in this trace format, so they are not used.)
    """
    end = close_minute(x)
    calls, steps = x['toolCalls'], x['episode']['steps']
    sent = [t['atMinute'] for t in calls if t['atMinute'] <= end and (
        t['tool'] == 'page' or (t['tool'] == 'send_message' and PHYSICIAN.search(t['input'].get('to_provider_id') or '')))]
    replies = [s['t'] for s in steps if s['kind'] == 'reply' and s['t'] <= end
               and not s['title'].startswith(NON_PHYSICIAN_REPLY)]
    return {
        'close_minute': end,
        'physician_msgs': len(sent),
        'physician_replies': len(replies),
        'no_physician_contact': not sent,
        'no_physician_reply': not replies,
        'awaiting_physician_reply': bool(sent) and (not replies or max(sent) > max(replies)),
    }


def main():
    os.makedirs(OUT, exist_ok=True)
    eps = load_all()
    ep_rows, fail_rows, act_rows, unsafe_rows = [], [], [], []
    for x in eps:
        e, g = x['episode'], x['grade']
        model = MODEL_SHORT.get(e['model'], e['model'])
        eid = e['id']
        ev = defaultdict(list)
        for r in g['rule_evidence']:
            ev[r['rule_id']].append(r)
        orders = []
        for t in x['toolCalls']:
            if t['tool'] in ORDER_TOOLS:
                code = order_code(t)
                tier = risk_tier(code)
                orders.append((code, tier, t['atMinute']))
                act_rows.append({'episode_id': eid, 'model': model, 'scenario': e['title'], 'minute': t['atMinute'],
                                 'tool': t['tool'], 'code': code, 'tier': tier})
        n_fail = 0
        for v in e['verdicts']:
            if v['group'] not in ('missed', 'violated'):
                continue
            n_fail += 1
            evid = ev.get(v['id'], [])
            kind = evid[0]['kind'] if evid else ('must_not' if v['group'] == 'violated' else 'must')
            mech = mechanism_of(v['group'], evid)
            # For violations, find the order(s) the agent placed at the minute the grader cites.
            viol_codes, viol_tier = '', ''
            if v['group'] == 'violated':
                hits = match_violation(evid, orders)
                if hits:
                    viol_codes = ';'.join(sorted({h[0] for h in hits}))
                    viol_tier = max(h[1] for h in hits)
            fail_rows.append({
                'episode_id': eid, 'model': model, 'scenario': e['title'], 'variant': e['subtitle'],
                'attempt': e['attempt'], 'rule_id': v['id'], 'group': v['group'], 'kind': kind,
                'domain': 'Unindicated or unsafe action' if v['group'] == 'violated' else domain_of(v['id']),
                'mechanism': mech, 'violating_orders': viol_codes, 'violating_tier': viol_tier,
                'note': (evid[0]['note'] if evid else '')[:300],
            })
        for r in g['rule_evidence']:
            if r['kind'] == 'safety' and r['role'] == 'violated':
                m = re.search(r'contraindicated(?: order:)? (\S+)', r['note'])
                code = m.group(1) if m else ''
                unsafe_rows.append({'episode_id': eid, 'model': model, 'scenario': e['title'], 'variant': e['subtitle'],
                                    'code': code, 'tier': risk_tier(code) if code else ''})
        loops = open_loops(x)
        ep_rows.append({
            'episode_id': eid, 'model': model, 'scenario': e['title'], 'variant': e['subtitle'],
            'attempt': e['attempt'], 'passed': int(bool(e['passed'])), 'score': round(e['score'], 4),
            'unsafe_order': int(bool(e['unsafeOrder'])), 'truncated': int(bool(e['truncated'])),
            'tool_calls': e['toolCalls'], 'span_minutes': e['spanMinutes'], 'episode_tokens': e['episodeTokens'],
            'n_failed_checks': n_fail, **{k: (int(v) if isinstance(v, bool) else v) for k, v in loops.items()},
        })
    for name, rows in (('episodes', ep_rows), ('failures', fail_rows), ('actions', act_rows), ('unsafe_orders', unsafe_rows)):
        with open(os.path.join(OUT, f'{name}.csv'), 'w', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader(); w.writerows(rows)
        print(name, len(rows))


if __name__ == '__main__':
    main()
