# Independent review of the ehr-1 failure analysis

The [full report](report/ehr1-failure-analysis.pdf) ([standalone HTML](report/ehr1-failure-analysis.html)) analyzes 1,470 synthetic clinical agent runs published by Frontier EHR. Page 7 adds an audit of one earlier headline and a follow-through replay. [Audit method and replication instructions](audit/README.md) · [Counts](audit/summary.json) · [Baseline results](audit/reference_scores.json) · [Benchmark](https://frontierehr.com/research/ehr-1/)

**Review question.** Does this improve a real evaluation decision? Which claims follow from the released evidence and which still require new runs or clinician judgment?

1. Check the denominator. 1,191 is a count of failed checks without a linked grading explanation. In the existing stratified sample, only 35 had that legacy label. Compare the audit of those 35 with the original interpretation.
2. Inspect one worked example. Episode 22369 records a named blood-culture order and a diagnostic procedure even though a compound check failed. What does that establish about actions taken, their timing, and their adequacy?
3. Try a replay. A notification and a matching returned report support different workflow actions. Use only the input file while answering; score afterward with the supplied runner. Does the paired metric expose shortcuts, and how narrow is the capability being tested?
4. Assess the product evidence. The proposed approval rule would route flagged orders for human review in a retrospective simulation. Clinician interception, review fatigue and patient outcomes are open questions.
5. Decide whether the project is useful as an OpenAI Healthcare PM work sample on its own merits. Name the most valuable decision it informs, the largest inferential gap, and one falsifiable follow-up.

Frontier EHR supplied the clinical simulations, original grades and recorded trajectories. The project adds the taxonomy, policy replay, evidence audit and follow-through test. The human review forms are blank. The author-assisted replay smoke test is distinct from independent clinical validation.
