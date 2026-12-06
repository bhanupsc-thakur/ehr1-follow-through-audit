# Evidence audit and paired replay

The evidence audit asks what the released record establishes about failed requirements. The replay asks whether an agent distinguishes a notification that a report is available from receipt of the final report for a particular order. The original release grades are preserved. See page 7 (Section 6) of the [overall report](../report/ehr1-failure-analysis.pdf).

## Evidence behind the audit

The 1,871 failed checks were joined to the original grade on episode ID and exact rule ID. For all 1,191 items the previous extractor labeled “Never done,” this join returned zero evidence rows. This is a property of the saved grading records. A separate tool log can still document the action.

The audit covers the original 100-item sample, stratified by the earlier mechanism and domain labels, with 15 violations deliberately sampled. Of the 35 items in the fallback category, 10 contain an identifiable completed order documenting a component of the criterion, 2 lack a specifically named order in a nontruncated episode, 5 lack final submission in a truncated prefix, and 18 remain unresolved by the narrow extraction rules. An order documents an order; it does not prove delivery or clinical adequacy. The other 65 have rule-linked evidence. The automatic audit does not independently validate these grades. The sampled percentages are inappropriate for estimating the cohort prevalence of clinical omissions.

[Audit implementation](build_audit.py) · [Aggregate counts](summary.json) · [Original release](https://frontierehr.com/research/ehr-1/)

## Independent clinical review

The downloadable bundle and local rebuild include the following review materials.

- Each reviewer takes a separate copy of `reviewer_input.csv`. `review_evidence.jsonl` supplies recorded timelines and source IDs. Supplied criterion text is taken from an episode with the same task, variant and rule that recorded a met event. An empty criterion means no such note was found.
- Review the original tool payloads whenever a condensed timeline leaves room for doubt. Record an evidence verdict, supporting event IDs and the reason. Use `skipped_in_record`, `partial`, `observed`, `unclear`, or `truncated`. The absence of rule-linked evidence alone is insufficient for `skipped_in_record`. A grading sequence number and a timeline source event index are different references.
- Keep `sample_audit.csv` aside until independent labeling is complete. It contains the automated dispositions and the event pointers used to reach them. Compare two completed copies using `python audit/reviewer_agreement.py reviewer_a.csv reviewer_b.csv`. Retain disputed cases for adjudication. Clinical severity and grading fairness are separate fields.

## Running the operational test

The workflow contract is to retrieve the target study when its final report has not yet been returned by the study-result tool, and to use the returned finding once the exact order reference is present. This is an offline evidence-handling exercise for synthetic records.

A question contains an arbitrary ID, the target order and the visible history of study orders, arrival notifications and result-tool responses. Provide one JSON object per question, with its ID, the action `retrieve_report` or `use_returned_report`, and the checkpoint’s supporting integer `evidence_event`. The scorer reports action accuracy, action-plus-event accuracy and pairs for which both answers are grounded. Give the evaluated model only the instructions and input file. The separate answers, later case events and original grades are restricted to scoring.

Selection begins with variants represented in the existing review sample. A same-variant saved criterion must mention review and explicitly name a study code. The original order, a notification referencing the report, and a final report linked to that order through its FHIR reference must all be observable. One eligible episode per variant is retained, with preference for a failed criterion and a sampled episode, followed by a deterministic tie-break. Both checkpoints are after completed tool responses. An event's timestamp denotes when the tool was called; the observation includes its returned payload. The two stops are deliberately selected with hindsight. Each input includes only responses visible through that stop. The rubric mention identifies a suitable study but does not establish that a bedside clinician had only one reasonable next action.

There are 46 checkpoints in 23 pairs. Scenario families have disjoint development and test splits, including every model and variant of a family. Seven families supply 14 development pairs. Four others supply nine test pairs. Cases were selected for observable endpoints, so the task provides no population estimate of failure frequency. The two checkpoints of a pair are correlated. The public release already exists and model training exposure is unknown.

```sh
python audit/replay.py --split dev
python audit/replay.py --split test
python audit/replay.py --split test --predictions predictions.jsonl
```

The reference lookup follows a returned report’s order reference. Its 9/9 held-out pairs are expected by construction. Both constant-action controls complete 0/9 pairs even though each gets 9/18 individual decisions right. Codex also completed an author-assisted smoke test from the held-out observation summaries before scoring its predictions. The author knew the task design, so this serves as a format and scorer check. No independent frontier-model comparison was performed.

## Open-ended clinical decisions

The separate `dev_clinical_cards.jsonl.gz` and `test_clinical_cards.jsonl.gz` contain the actual observed tool calls, inputs and outputs up to the same checkpoints. The full cards support a different question: which follow-through actions are reasonable with the information available then? Each reviewer can record multiple acceptable actions, missing information, confidence and an exclusion reason in the corresponding clinical review sheet. These cards have no clinical answer key yet. Freeze adjudicated alternatives before evaluating a model; keep whole test scenarios separate. Clinical agreement, intervention effects and patient outcomes remain unmeasured.
