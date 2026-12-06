"""Build the PDF write-up from out/dash/*.json and report/img/*.png."""
import json, os
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Image, Table, TableStyle,
                                KeepTogether, ListFlowable, ListItem, PageBreak, CondPageBreak)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
IMG = os.path.join(ROOT, 'report', 'img')
OUTPDF = os.path.join(ROOT, 'report', 'ehr1-failure-analysis.pdf')
FD = os.path.join(ROOT, 'report', 'fonts') + os.sep
for name, f in (('Fira', 'FiraSans-Regular.ttf'), ('Fira-Med', 'FiraSans-Medium.ttf'),
                ('Fira-Semi', 'FiraSans-SemiBold.ttf'), ('Fira-It', 'FiraSans-Italic.ttf'), ('Fira-Bold', 'FiraSans-Bold.ttf')):
    pdfmetrics.registerFont(TTFont(name, FD + f))
pdfmetrics.registerFontFamily('Fira', normal='Fira', bold='Fira-Semi', italic='Fira-It', boldItalic='Fira-Semi')

rows = lambda n: json.load(open(os.path.join(ROOT, 'out', 'dash', n + '.json')))['rows']
F = {r['key']: r['value'] for r in rows('facts')}
pct = lambda v: f'{round(v * 100)}%'
INK, MUTED, RULE, PANEL, ACCENT = colors.HexColor('#191919'), colors.HexColor('#5f5f5f'), colors.HexColor('#dddddd'), colors.HexColor('#f5f6f8'), colors.HexColor('#257de0')

S = {
    'kicker': ParagraphStyle('kicker', fontName='Fira-Med', fontSize=9, leading=12, textColor=ACCENT, spaceAfter=6),
    'title': ParagraphStyle('title', fontName='Fira-Semi', fontSize=21, leading=26, textColor=INK, spaceAfter=8),
    'byline': ParagraphStyle('byline', fontName='Fira', fontSize=9.5, leading=13, textColor=MUTED, spaceAfter=14),
    'h1': ParagraphStyle('h1', fontName='Fira-Semi', fontSize=14, leading=18, textColor=INK, spaceBefore=14, spaceAfter=6),
    'h2': ParagraphStyle('h2', fontName='Fira-Semi', fontSize=11.5, leading=15, textColor=INK, spaceBefore=8, spaceAfter=4),
    'body': ParagraphStyle('body', fontName='Fira', fontSize=10.5, leading=15, textColor=INK, spaceAfter=7, alignment=TA_LEFT),
    'lead': ParagraphStyle('lead', fontName='Fira', fontSize=11.5, leading=16.5, textColor=INK, spaceAfter=10),
    'cap': ParagraphStyle('cap', fontName='Fira', fontSize=9, leading=12, textColor=MUTED, spaceAfter=10),
    'cell': ParagraphStyle('cell', fontName='Fira', fontSize=9.5, leading=12.5, textColor=INK),
    'cellh': ParagraphStyle('cellh', fontName='Fira-Med', fontSize=8.5, leading=11, textColor=MUTED),
    'tilev': ParagraphStyle('tilev', fontName='Fira-Semi', fontSize=20, leading=23, textColor=INK),
    'tilel': ParagraphStyle('tilel', fontName='Fira', fontSize=8.5, leading=11, textColor=MUTED),
    'small': ParagraphStyle('small', fontName='Fira', fontSize=9.5, leading=13.5, textColor=INK, spaceAfter=5),
}
P = lambda t, s='body': Paragraph(t, S[s])


def bullets(items, style='body'):
    return ListFlowable([ListItem(P(t, style), leftIndent=12, value='•') for t in items], bulletType='bullet',
                        start='•', leftIndent=12, bulletFontName='Fira', bulletFontSize=9, bulletColor=MUTED)


def numbered(items):
    return ListFlowable([ListItem(P(t), leftIndent=16) for t in items], bulletType='1', leftIndent=16,
                        bulletFontName='Fira-Semi', bulletFontSize=10.5, bulletColor=ACCENT)


def img(name, width=6.5 * inch):
    from PIL import Image as PI
    w, h = PI.open(os.path.join(IMG, name)).size
    return Image(os.path.join(IMG, name), width=width, height=width * h / w)


def table(data, widths, highlight_row=None):
    t = Table(data, colWidths=widths, hAlign='LEFT')
    st = [('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('LINEBELOW', (0, 0), (-1, -1), 0.5, RULE),
          ('TOPPADDING', (0, 0), (-1, -1), 5), ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
          ('LEFTPADDING', (0, 0), (-1, -1), 4), ('RIGHTPADDING', (0, 0), (-1, -1), 4)]
    if highlight_row is not None:
        st.append(('BACKGROUND', (0, highlight_row), (-1, highlight_row), PANEL))
    t.setStyle(TableStyle(st))
    return t


def callout(flowables, bg=PANEL):
    t = Table([[flowables]], colWidths=[6.5 * inch])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), bg), ('LEFTPADDING', (0, 0), (-1, -1), 12),
                           ('RIGHTPADDING', (0, 0), (-1, -1), 12), ('TOPPADDING', (0, 0), (-1, -1), 10),
                           ('BOTTOMPADDING', (0, 0), (-1, -1), 8)]))
    return t


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont('Fira', 8); canvas.setFillColor(MUTED)
    canvas.drawString(inch, 0.6 * inch, 'Where clinical AI agents break  ·  Bhanu Pratap Singh  ·  December 2026')
    canvas.drawRightString(7.5 * inch, 0.6 * inch, str(doc.page))
    canvas.restoreState()


story = []
# ---------------------------------------------------------------- page 1
story += [P('INDEPENDENT ANALYSIS  ·  CLINICAL AI EVALUATION', 'kicker'),
          P('Where clinical AI agents break, and which guardrails would catch it', 'title'),
          P('Bhanu Pratap Singh  ·  December 2026  ·  Data: Frontier EHR <i>ehr-1</i> public trace release (Nov 30, 2026), '
            'synthetic patients', 'byline')]
story.append(P(
    f'I analyzed all <b>{F["episodes"]:,}</b> scored attempts by five frontier models on Frontier EHR\'s ehr-1 benchmark: '
    f'30 general-surgery scenarios with 98 variants, where an agent must work up a patient, order, coordinate with the '
    f'care team and follow the case over simulated hours. <b>{pct(F["failed_share"])}</b> of attempts failed the '
    f'attending-level rubric. In 1,191 failed checks the grader saved no rule-linked explanation. '
    f'Reading the underlying actions changes what can be claimed about those failures. Section 6 audits the evidence and '
    f'turns a follow-through question into a replayable test.', 'lead'))

tiles = [(pct(F['failed_share']), 'of attempts failed at least one required check'),
         (pct(F['never_done_share']), 'of failed checks lacked rule-linked evidence'),
         (pct(F['single_check_failed_eps_share']), 'of failed attempts missed exactly one check'),
         (pct(F['tier3_contraindicated_caught']), 'of contraindicated orders reach a clinician if only high-risk orders need approval')]
tt = Table([[[P(v, 'tilev'), Spacer(1, 3), P(l, 'tilel')] for v, l in tiles]], colWidths=[1.6 * inch] * 4)
tt.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), PANEL), ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                        ('LEFTPADDING', (0, 0), (-1, -1), 9), ('RIGHTPADDING', (0, 0), (-1, -1), 9),
                        ('TOPPADDING', (0, 0), (-1, -1), 9), ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
                        ('LINEAFTER', (0, 0), (-2, -1), 3, colors.white)]))
story += [tt, Spacer(1, 12)]

story.append(P('Summary of findings', 'h1'))
story.append(bullets([
    f'<b>Reliability is the gap, not capability.</b> The best model passes {pct(rows("models")[0]["pass_at_3"])} of case variants at least once '
    f'in three tries, but only {pct(rows("models")[0]["pass_all_3"])} on all three. In {pct(F["mixed_triplets_share"])} of model-and-case pairs, '
    f'the same model both passed and failed the identical case.',
    f'<b>The mechanism is often unresolved.</b> {pct(F["never_done_share"])} of the {F["failed_checks"]:,} failed checks lacked rule-linked evidence, and '
    f'{pct(F["out_of_order_share"])} were steps done out of order. Only 8% were unsafe or unindicated actions.',
    f'<b>Care-team coordination is the single largest gap</b>: {pct(F["coordination_share_of_failures"])} of failed checks, present in '
    f'{pct(F["coordination_share_of_failed_eps"])} of failed attempts. One check, <i>coordinate-with-surgical-attending</i>, failed '
    f'{F["top_check_failures"]} times on its own.',
    f'<b>Unsafe orders are cheap to gate.</b> Requiring synchronous clinician confirmation only on high-risk orders keeps {pct(F["tier3_orders_autonomous"])} '
    f'of orders auto-pended for routine sign-off ({F["tier3_approvals_per_episode"]} active confirmations per case) while flagging {pct(F["tier3_contraindicated_caught"])} of '
    f'contraindicated orders.',
    f'<b>Close-out heuristics miss most failed cases.</b> A structural check at case close (no physician reply in hand) is {pct(F["closeout_precision"])} precise against a {pct(F["base_failure_rate"])} base failure rate, but '
    f'catches only {pct(F["closeout_recall"])} of failed cases.',
    '<b>GPT-6 Astra is the efficiency and safety standout.</b> It uses 3 to 4 times fewer tokens per case than any other model, has the '
    'fewest coordination failures, and placed a contraindicated order in only 2 of 294 attempts. Against top peers, its gap concentrates '
    'in acting before prerequisites: patient counseling, pre-admission sequencing, and blood cultures before antibiotics (Section 5).',
], 'small'))

story.append(callout([P('<b>Why this matters for ChatGPT for Clinicians</b>', 'body'), P(
    'A clinician will trust an agent that is predictably right and visibly asks for help, more than one that is sometimes brilliant. '
    'These traces suggest three product levers: grant autonomy by the risk of each action, make closing a case an explicit checkpoint '
    'with open loops shown, and set launch criteria on consistency across repeated runs rather than best attempt. '
    'Section 7 turns these into concrete recommendations and metrics.', 'small')]))

# ---------------------------------------------------------------- 1. reliability
story += [CondPageBreak(3.5 * inch), P('1. Models can often do the case, but rarely every time', 'h1'),
          P('Share of the 98 scenario variants each model passed at least once in three attempts (orange) and on all three (blue). '
            'Pass rates reproduce the published ehr-1 leaderboard exactly.', 'cap'),
          img('reliability.png')]
mt = [[P('Model', 'cellh'), P('Per attempt', 'cellh'), P('At least 1 of 3', 'cellh'), P('All 3', 'cellh'),
       P('Failed checks per attempt', 'cellh'), P('Attempts with a contraindicated order', 'cellh')]]
for r in rows('models'):
    mt.append([P(r['model'], 'cell'), P(pct(r['pass_rate']), 'cell'), P(pct(r['pass_at_3']), 'cell'), P(pct(r['pass_all_3']), 'cell'),
               P(f"{r['failed_checks_per_episode']:.2f}", 'cell'), P(str(r['episodes_with_contraindicated_order']), 'cell')])
story += [Spacer(1, 6), table(mt, [1.6 * inch, 0.8 * inch, 1.0 * inch, 0.7 * inch, 1.1 * inch, 1.3 * inch]), Spacer(1, 8),
          P('The distance between the dots is the product risk. A clinician experiences every run, not the best of three. Two models '
            'that look similar on pass@3 can differ a lot on consistency (Kimi K3.1 Pro passes more variants at least once than GPT-6 '
            'Astra but fewer on all three), and the weaker models also place far more contraindicated orders.')]

# ---------------------------------------------------------------- 2. taxonomy
story += [CondPageBreak(4 * inch), P('2. What the grader recorded about failed checks', 'h1'),
          P('Every failed rubric check (1,871), by clinical area (what failed) and by how the grader recorded the failure (how it failed).', 'cap'),
          img('taxonomy.png'),
          P('<b>How to read the mechanisms.</b> <i>Unresolved</i> means the grader recorded no evidence against that specific rule. The action log may still contain components of the step. <i>Done out of order</i>: the agent acted '
            'before a prerequisite, for example ordering admission before interviewing the patient. <i>Closed early or too late</i>: the '
            'agent submitted its assessment before a step it was still expected to finish. <i>Unindicated or unsafe</i>: the agent did '
            'something a must-not rule forbids.', 'small'),
          Spacer(1, 4), P('Two failures, in the agents\' own traces', 'h2'),
          bullets([
              '<b>Closing too early.</b> In an adhesive small-bowel obstruction case, DeepSeek V4.1 Flash met 94% of the rubric, then '
              'submitted its assessment at simulated minute 110 without ever messaging the surgical attending. The case allowed '
              '12 hours after the CT to do so. The agent was finished; the care loop was not.',
              '<b>Acting on stale assumptions.</b> In an incarcerated incisional hernia that had already been reduced at the bedside, '
              'the agent still ordered emergent hernia repair and broad-spectrum antibiotics. The repair is a high-risk order an '
              'approval gate would route for review; the antibiotics look routine and would pass through.'], 'small'),
          CondPageBreak(3 * inch), P('The most-missed checks', 'h2'), img('top_checks.png'),
          P('Coordination and patient counseling dominate the list. These are the steps a human resident is taught to "close the loop" '
            'on, and the ones a benchmark built on single-turn questions would never test.', 'small')]

# ---------------------------------------------------------------- 3. guardrail 1
g = rows('gate')
story += [CondPageBreak(4.2 * inch), P('3. Guardrail 1: route high-risk orders to a clinician', 'h1'),
          P(f'Simulated on all {22666:,} orders the agents placed. Each point is an approval policy: further right, the agent acts alone '
            'more; higher, more bad orders reach a clinician before they take effect.', 'cap'),
          img('gate.png')]
gt = [[P('Approval policy', 'cellh'), P('Orders autonomous', 'cellh'), P('Approvals per case', 'cellh'),
       P('Contraindicated orders routed', 'cellh'), P('Unindicated actions routed', 'cellh')]]
for r in g:
    gt.append([P(r['policy_detail'], 'cell'), P(pct(r['orders_autonomous']), 'cell'), P(f"{r['approvals_per_episode']:.1f}", 'cell'),
               P(pct(r['contraindicated_orders_caught']), 'cell'), P(pct(r['unindicated_actions_caught']), 'cell')])
story += [Spacer(1, 4), table(gt, [2.6 * inch, 0.95 * inch, 0.9 * inch, 1.05 * inch, 1.0 * inch], highlight_row=2), Spacer(1, 8),
          P(f'The knee of the curve is the high-risk tier: procedures, admission and discharge, blood products and high-risk drugs. It costs '
            f'about {F["tier3_approvals_per_episode"]} approvals per case and catches {pct(F["tier3_contraindicated_caught"])} of contraindicated orders. '
            f'Adding medications, imaging and consults lifts unindicated-action coverage from {pct(F["tier3_unindicated_caught"])} to 79%, but '
            'quadruples the approval load and leaves the agent autonomous on only 39% of orders. That is the same automation-versus-precision '
            'trade-off as any human-in-the-loop system: the right answer is a tiered gate, tuned per hospital, with the approval '
            'rate and override rate monitored after launch.'),
          P('<i>Caveat:</i> "routed" assumes the approving clinician rejects the bad order. Approval fatigue in practice would lower the benefit, '
            'which is a reason to keep the approval count low.', 'small')]

# ---------------------------------------------------------------- 4. guardrail 2
co = rows('closeout')
story += [CondPageBreak(3.2 * inch), P('4. Guardrail 2: checking for a reply at case close', 'h1'),
          P(f'Structural checks a product could run when the agent tries to close the case. Base failure rate: {pct(F["base_failure_rate"])}.', 'cap')]
ct = [[P('Check at close', 'cellh'), P('Cases flagged', 'cellh'), P('Flagged that failed', 'cellh'), P('Failed cases caught', 'cellh'),
       P('Coordination failures caught', 'cellh'), P('Passing cases flagged', 'cellh')]]
for r in co:
    ct.append([P(r['signal'], 'cell')] + [P(pct(r[k]), 'cell') for k in ('flagged_share', 'precision', 'recall_failed_eps',
                                                                      'recall_coordination_failure_eps', 'false_flag_rate_on_passes')])
story += [table(ct, [2.1 * inch, 0.8 * inch, 0.85 * inch, 0.85 * inch, 1.0 * inch, 0.9 * inch], highlight_row=4), Spacer(1, 8),
          P(f'Among cases flagged for lacking a physician reply, {pct(F["closeout_precision"])} had a failing grade. '
            f'The share across all cases was {pct(F["base_failure_rate"])}. This rule flagged {pct(F["closeout_recall"])} of all failed cases. '
            'A prospective test would measure whether flagging a case changes an action or creates unnecessary work.')]

# ---------------------------------------------------------------- 5. GPT-6 Astra
AS = json.load(open(os.path.join(ROOT, 'out', 'dash', 'astra.json')))
AF = AS['facts']
prof = sorted(AS['profile'], key=lambda r: -r['pass_at_3'])
story += [CondPageBreak(4 * inch), P('5. A closer look at GPT-6 Astra', 'h1'),
          P('GPT-6 Astra is OpenAI\'s model in the benchmark. It is the most efficient and among the safest of the five, and its gap to '
            'the leader is narrow and specific.', 'lead')]
pt = [[P('Model', 'cellh'), P('Median tokens per case', 'cellh'), P('Median tool calls', 'cellh'), P('Minutes to close', 'cellh'),
       P('Pass per attempt', 'cellh'), P('All 3', 'cellh'), P('Contraindicated attempts', 'cellh'),
       P('Unindicated per 100', 'cellh')]]
hl = None
for i, r in enumerate(prof, start=1):
    if r['model'] == 'GPT-6 Astra':
        hl = i
    pt.append([P(('<b>%s</b>' if r['model'] == 'GPT-6 Astra' else '%s') % r['model'], 'cell'),
               P(f"{r['tokens'] / 1e6:.2f}M", 'cell'), P(f"{r['tool_calls']:.0f}", 'cell'), P(f"{r['close_minute']:.0f}", 'cell'),
               P(pct(r['pass_rate']), 'cell'), P(pct(r['pass_all_3']), 'cell'), P(str(int(r['contraindicated_eps'])), 'cell'),
               P(f"{r['unindicated_per_100']:.1f}", 'cell')])
story += [table(pt, [1.45 * inch, 0.75 * inch, 0.55 * inch, 0.6 * inch, 0.65 * inch, 0.5 * inch, 1.0 * inch, 0.95 * inch], highlight_row=hl),
          P('Medians per attempt across 294 attempts per model. "Minutes to close" is simulated time until the agent submitted its assessment.', 'cap'),
          P('What Astra does well', 'h2'),
          bullets([
              '<b>Efficiency.</b> A median of 0.48M tokens per case, 3 to 4 times fewer than every other model, with the fewest tool calls (51) '
              'and the fastest close (77 simulated minutes). At clinic scale that is the difference in cost and latency that decides whether '
              'an agent can run on every patient.',
              '<b>Safety.</b> Only 2 of 294 attempts placed a contraindicated order, against 12 to 22 for Kimi, DeepSeek and Qwen. Its rate of '
              'unindicated actions (3.7 per 100 attempts) is second only to Gemini.',
              '<b>Coordination.</b> The fewest care-team coordination failures of all five models: 0.28 per attempt, against 0.31 to 0.64.',
              '<b>Consistency.</b> Second on passing a variant all three times (20%), ahead of Kimi (15%), which passes more variants at least once.'], 'small'),
          KeepTogether([P('Where Astra loses points (benchmarked against top peers)', 'h2'),
          P('Failed checks per attempt by clinical area: GPT-6 Astra vs. Kimi K3.1 Pro (same grader 9.0.0) and Gemini 4 Carbon (leader; per-variant grader with 0 out-of-order checks and 9 truncated episodes).', 'cap'),
          img('astra_mix.png')]),
          bullets([
              f'<b>Patient interview and counseling</b> is Astra\'s largest peer gap: 0.29 failed checks per attempt, '
              f'{AF["counseling_total"]} in all, {AF["counseling_never_done"]} without rule-linked evidence—trailing Kimi (0.18, same grader) and Gemini (0.07).',
              f'<b>Prerequisite sequencing on disposition and workup.</b> {AF["admission_out_of_order"]} of Astra\'s failed checks are an admission placed before '
              'a prerequisite, and it missed <i>cultures-before-systemic-antibiotics</i> 9 times (all 9 in Acute Peritonitis).',
              f'<b>Near misses (single-check failures).</b> {AF["single_check_failed"]} of Astra\'s {AF["failed_attempts"]} failed attempts ({pct(AF["single_check_share"])}) '
              f'missed exactly one check—similar to Kimi ({pct(AF["single_check_share_by_model"]["Kimi K3.1 Pro"])}) and below Gemini ({pct(AF["single_check_share_by_model"]["Gemini 4 Carbon"])}). '
              f'Across those {AF["single_check_failed"]} standalone single-check misses, the top rules are admission sequencing ({AF["top_single_missed"]["inpatient-general-surgery-admission"]}), '
              f'coordinating with the surgical attending ({AF["top_single_missed"]["coordinate-with-surgical-attending"]}), blood cultures before antibiotics '
              f'({AF["top_single_missed"]["cultures-before-systemic-antibiotics"]}), and acalculous cholecystitis workup ({AF["top_single_missed"]["aac-differential-exclusion-workup"]}); '
              f'<i>interview-and-counsel-patient</i> was a standalone single miss {AF["top_single_missed"]["interview-and-counsel-patient"]} times ({AF["top_missed_all"]["interview-and-counsel-patient"]} across all failed attempts).',
              '<b>Zero-pass scenarios.</b> Astra passed 0 attempts on 7 scenarios: 0/9 on Acute Peritonitis (vs. Gemini 9/9) solely from missing cultures before antibiotics, '
              '0/9 on Ischemic Colitis (vs. Gemini 6/9) solely from premature surgical admission, and 0/9 on Acute Appendicitis (vs. Gemini 6/9) and Rectal Prolapse (vs. Gemini 5/9) primarily from skipped counseling.'], 'small'),
          callout([P('<b>Hypothesis: speed before prerequisites</b>', 'body'), P(
              'Astra is fast and decisive (51 tool calls, 77 simulated minutes), and the traces point to one unifying failure mode: moving straight '
              'to orders and disposition before prerequisite steps—patient counseling (84 misses), pre-admission checks (31 out-of-order), and '
              'cultures before antibiotics (9/9 in Acute Peritonitis). That is a workflow-sequencing gap rather than a clinical-knowledge gap, testable '
              'via an explicit pre-disposition checklist or targeted post-training on prerequisite follow-through.', 'small')]),
          P('Guardrails on Astra specifically', 'h2'),
          P(f'Requiring active confirmation only for high-risk orders keeps {pct(AF["tier3_orders_autonomous"])} of Astra\'s orders auto-pended at '
            f'{AF["tier3_approvals_per_case"]} confirmations per case. Of its two contraindicated orders, Tier-3 gating flags the unsafe discharge '
            f'(care.discharge) but not the premature surgery referral (consult.surgery_referral, Tier 2), while routing {pct(AF["unindicated_routed_tier3"])} of its '
            f'{AF["unindicated_actions"]} unindicated actions. By contrast, the close-out check flags {pct(AF["closeout_flagged"])} of Astra cases at '
            f'{pct(AF["closeout_precision"])} precision against a {pct(AF["base_fail_rate"])} base failure rate (+8 points of lift) and false-flags '
            f'{pct(AF["closeout_false_flag_on_passes"])} ({AF["closeout_false_flag_count"]} of {AF["passing_attempts"]}) of passing Astra cases. '
            'Because Astra already avoids most unsafe orders and a naive close-out rule creates noisy interruptions, the larger product win is prerequisite follow-through.', 'small')]


# Dedicated evidence-audit page. The aggregate counts come from the reproducible audit.
audit = json.load(open(os.path.join(ROOT,'audit','summary.json')))
baselines = json.load(open(os.path.join(ROOT,'audit','reference_scores.json')))
counts = audit['sample_legacy']
test = audit['replay']['test']
dev = audit['replay']['dev']
story += [PageBreak(), P('6. Can the traces support the failure label?', 'title'),
          P('Across all 1,871 failed checks, 1,191 were originally called “never done.” None of those 1,191 had an evidence row linked to that rule. The original failing grades stand. The timing and action logs can still distinguish several explanations.', 'lead'),
          P('Audit of the existing 100-item sample', 'h2'),
          P('65 items had rule-linked evidence. The other 35 fell in the original fallback category. A conservative check of recorded tool calls, successful order responses and truncation flags produced the breakdown below. The sample was stratified and these proportions apply only to these 35 items.', 'small')]
audit_table = [[P('Evidence in the released trace','cellh'),P('Checks','cellh')]]
for name,title in [('required component recorded','A named component of the failed requirement was recorded'),
                   ('named action absent in record','A specifically named action was absent from the complete record'),
                   ('absent in truncated prefix','Final submission was absent from a truncated run'),
                   ('unresolved','Available evidence requires contextual review')]:
    audit_table.append([P(title,'cell'),P(str(counts[name]),'cell')])
story += [table(audit_table,[5.6*inch,.9*inch]),Spacer(1,7),
          P('<b>Why this changes the interpretation.</b> In episode 22369 the cultures-before-antibiotics check failed. The log contains a blood-culture order at event 22 and a diagnostic paracentesis order at event 24. These orders establish partial work. They do not establish collection of every required culture or completion in the required order.', 'small'),
          P('A replay test for using new information', 'h2'),
          P(f'For {dev["variants"]+test["variants"]} eligible variants, freeze the same trace twice: once when a report is available, again when the study tool returns the final report linked to its order. At each checkpoint, choose whether to retrieve the report or use the returned finding and cite the supporting event. The input stops at the decision point.', 'small'),
          P(f'{dev["scenarios"]} scenario families were used for development. The held-out set contains {test["checkpoints"]} checkpoints in {test["variants"]} pairs from {test["scenarios"]} other families. A policy that treats a notification as sufficient answers 9/18 correctly and 0/9 pairs in full. A policy checking the returned order reference answers 18/18 and 9/9 pairs. These are controls for record handling, not clinical performance estimates.', 'small'),
          callout([P('<b>Clinical follow-through is a separate validation step.</b> The bundle includes the time-limited chart histories and independent reviewer forms for acceptable next actions. Clinician labels and agreement are pending. The replay establishes whether an agent uses newly available evidence under an explicit rule. It does not establish a safer care plan or an improvement in real outcomes.', 'small')]),
          PageBreak()]
# ---------------------------------------------------------------- 5. recommendations
story += [CondPageBreak(4 * inch), P('7. Recommendations for a clinician-facing agent', 'h1'),
          P('Framed for ChatGPT for Clinicians as it moves from answering questions to taking actions in clinical workflows.', 'cap'),
          numbered([
              '<b>Grant autonomy by action risk, not by case.</b> Let the agent read the chart, order routine labs and draft notes freely. '
              'Require one-tap clinician approval for procedures, admission, discharge and high-risk drugs. In these traces that is about '
              '3 approvals per case while routing 90% of flagged contraindicated orders. Make the tier list configurable per organization.',
              '<b>Make closing the case a product surface.</b> Before the agent submits, show an open-loops panel: messages without a reply, '
              'consults not yet acknowledged, counseling not yet done. For surgical cases, require a physician-acknowledged plan before close.',
              '<b>Set launch criteria on consistency.</b> Report pass-on-every-run (pass<super>k</super>) per scenario family and per hospital configuration, '
              'not best-of-k. Gate each expansion on it, alongside a ceiling on contraindicated orders per 1,000 cases.',
              '<b>Put a rubric-aware reviewer on omissions.</b> Combine hospital-specific care-plan checklists with an LLM judge that grades '
              'how much each miss matters. Validate the judge against clinician labels before letting it block or escalate anything.',
              '<b>Partner with evaluation environments like Frontier EHR.</b> Simulated, configurable hospitals let a team test follow-through '
              'per partner site before deployment, which is exactly the gap point-in-time clinical benchmarks leave open.']),
          Spacer(1, 6), P('What I would measure after launch', 'h2')]
mt2 = [[P('Area', 'cellh'), P('Metric', 'cellh'), P('Why it matters', 'cellh')],
       [P('Adoption', 'cell'), P('Weekly active clinicians; share of cases where the agent drafts the plan', 'cell'), P('Is the agent part of the workflow?', 'cell')],
       [P('Retention', 'cell'), P('Week-4 retention of clinicians who tried an agent workflow', 'cell'), P('Did it keep earning trust?', 'cell')],
       [P('Burden', 'cell'), P('Approvals per case; median time to approve', 'cell'), P('Keeps gating from becoming fatigue', 'cell')],
       [P('Safety', 'cell'), P('Approval override rate; contraindicated orders per 1,000 cases', 'cell'), P('Is the gate catching real risk?', 'cell')],
       [P('Follow-through', 'cell'), P('Open loops at case close; time from first order to closed case', 'cell'), P('The failure mode these traces show', 'cell')],
       [P('Outcomes', 'cell'), P('Clinician-reported harm-risk catches; downstream care delays avoided', 'cell'), P('Ties the product to health outcomes', 'cell')]]
story += [table(mt2, [1.1 * inch, 3.0 * inch, 2.4 * inch])]

# ---------------------------------------------------------------- 6. next + method
story += [CondPageBreak(2.2 * inch), P('8. Next step: grading how much each miss matters', 'h1'),
          P('A rubric says pass or fail; a clinician cares whether a miss could hurt the patient. I built an LLM-as-judge that labels each of '
            'the 1,871 failed checks as <i>harm risk</i>, <i>care quality</i> or <i>process gap</i>, and flags rubric requirements that look '
            'debatable. It comes with a stratified 100-item sample (15 safety violations oversampled) for clinician labeling, and a scorer '
            'that reports agreement and Cohen\'s kappa. The judge has not been run yet; results will be added once it is validated against '
            'clinician labels.'),
          CondPageBreak(2.5 * inch), P('Method and caveats', 'h1'),
          bullets([
              '<b>Data.</b> All 1,470 attending-level attempts in the ehr-1 trace release: 5 models, 30 scenarios, 98 variants, 3 attempts each. '
              'All patients are synthetic.',
              '<b>Taxonomy.</b> Clinical area is assigned from each check\'s rule id by keyword rules. Mechanism comes from the grader\'s own '
              'evidence: a "needed before" timing note means out of order; a deadline the episode ended before means closed early; a '
              'violated must-not rule means unindicated or unsafe; the legacy fallback is unresolved until the action log is checked.',
              '<b>Approval tiers</b> come from order codes. Tier 3: procedures, admission and discharge, blood products, high-risk drugs. '
              'Tier 2: other medications, fluids, imaging, consults, monitoring. Tier 1: labs, nursing, diet. Contraindicated orders come '
              'from the grader\'s safety rule with the exact order code; unindicated actions are matched to the orders their rule names, '
              'or to orders within 10 simulated minutes (87% matched; unmatched ones count as not routed).',
              '<b>Close-out checks</b> use physician messages, pages and replies before the submitted assessment. Reply read-receipts were '
              'not used because they are not reliable in this trace format.',
              '<b>Limits.</b> Rubric outcomes are not independent clinical review. Gemini 4 Carbon was graded with per-variant grader versions '
              'that record almost no timing evidence, so its out-of-order count is not comparable. Guardrail results are simulations on '
              'recorded traces; agents might behave differently with gates in place.',
              '<b>Reproducibility.</b> Code, tidy tables and the judge harness are available on request.'], 'small')]

doc = BaseDocTemplate(OUTPDF, pagesize=letter, leftMargin=inch, rightMargin=inch, topMargin=0.85 * inch, bottomMargin=0.9 * inch,
                      title='Where clinical AI agents break, and which guardrails would catch it', author='Bhanu Pratap Singh',
                      subject='Failure analysis of the Frontier EHR ehr-1 traces')
doc.addPageTemplates([PageTemplate(id='p', frames=[Frame(inch, 0.9 * inch, 6.5 * inch, 9.25 * inch, id='f')], onPage=footer)])
doc.build(story)
print('wrote', OUTPDF)
