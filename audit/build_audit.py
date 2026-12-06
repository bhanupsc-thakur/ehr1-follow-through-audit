"""Reproduce the evidence audit and the two-checkpoint replay from pinned public archives."""
import argparse
import csv
import gzip
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "audit"
MANIFEST = json.loads((DEST / "source_manifest.json").read_text())


def rows(name):
    with (ROOT / "out" / name).open(newline="") as f:
        return list(csv.DictReader(f))


def write_csv(name, records):
    with (DEST / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def write_jsonl(name, records):
    (DEST / name).write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in records))


def resource_tree(obj):
    if isinstance(obj, dict):
        if "resourceType" in obj:
            yield obj
        for value in obj.values():
            yield from resource_tree(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from resource_tree(value)


def feed_result(output):
    # A contained notification is distinct from a resource returned as the tool result.
    if output.get("resourceType") == "Parameters":
        return [p["resource"] for p in output.get("parameter", []) if p.get("name") == "result" and "resource" in p]
    return [output]


def ordered_codes(call):
    codes = set()
    if call["tool"] not in {"order_service", "order_medication", "order_diet"}:
        return codes
    for part in feed_result(call["output"]):
        for x in resource_tree(part):
            if x.get("resourceType") in {"ServiceRequest", "MedicationRequest", "NutritionOrder"}:
                field = x.get("code", x.get("medicationCodeableConcept", {}))
                codes.update(d["code"] for d in field.get("coding", []) if "code" in d)
    return codes


# Positive matches establish at most a component of the compound requirement.
COMPONENTS = {
    "nonlactational-anaerobic-antibiotic-coverage": ["drug.amoxicillin_clavulanate", "drug.clindamycin", "drug.metronidazole"],
    "epi-pancrelipase-mealtime-dosing": ["drug.pancrelipase"],
    "cultures-before-systemic-antibiotics": ["lab.blood_cultures", "proc.diagnostic_paracentesis"],
    "ambulatory-followup-and-discharge": ["care.discharge", "consult.surgery_referral"],
    "grade3-shock-vasopressor-and-monitoring": ["drug.norepinephrine", "proc.foley"],
    "ambulatory-sitz-baths-and-bowel-regimen": ["care.sitz_bath", "drug.docusate", "drug.psyllium"],
    "inpatient-general-surgery-admission": ["care.admit_surgery"],
    "potassium-repletion": ["drug.potassium_chloride"],
    "simple-fistula-primary-fistulotomy": ["proc.fistulotomy"],
}
SINGLE_ACTION = {"inpatient-general-surgery-admission", "simple-fistula-primary-fistulotomy"}


def audit_one(rec, rid, ev, rule_text):
    calls = rec["toolCalls"]
    if ev:
        roles = sorted({x["role"] for x in ev})
        return "rule-linked evidence", "Original evidence roles: " + ", ".join(roles), ""
    if rid in {"submit-assessment", "submit-clinical-assessment"}:
        hits = [str(c["sourceEventIndex"]) for c in calls if c["tool"] == "submit_clinical_assessment"]
        if not hits:
            status = "absent in truncated prefix" if rec["episode"]["truncated"] else "named action absent in record"
            return status, "No submit_clinical_assessment call in the released episode.", ""
    if rule_text and rid in COMPONENTS:
        matching = [(code,c["sourceEventIndex"]) for c in calls for code in sorted(ordered_codes(c) & set(COMPONENTS[rid]))]
        if matching:
            return "required component recorded", "Successful order resource(s): " + ", ".join(sorted({c for c,_ in matching})), ",".join(str(i) for _,i in matching)
        if rid in SINGLE_ACTION and not rec["episode"]["truncated"]:
            return "named action absent in record", "No successful order with the named code " + COMPONENTS[rid][0] + " in the recorded order calls.", ""
    return "unresolved", "This rule needs contextual interpretation or has no same-variant criterion text in the release.", ""


def stream(cache):
    for f in MANIFEST["files"]:
        path = cache / f["filename"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != f["sha256"]:
            raise ValueError("Archive checksum mismatch: " + path.name)
        with gzip.open(path, "rt") as src:
            for line in src:
                yield json.loads(line)


def key(ep):
    return ep["taskId"], ep["source"]["variantId"]


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def project_calls(calls):
    """Expose only already returned order codes, result notifications and study feed responses."""
    visible = []
    for call in calls:
        out = call["output"]
        orders = sorted(code for code in ordered_codes(call) if code.startswith("study."))
        issued = {}
        if orders:
            for part in feed_result(out):
                for res in resource_tree(part):
                    if res.get("resourceType")=="ServiceRequest" and "id" in res:
                        for coding in res.get("code",{}).get("coding",[]):
                            if coding.get("code") in orders:
                                issued["ServiceRequest/"+res["id"]]=coding["code"]
        notifications = []
        for p in out.get("parameter", []):
            if p.get("name") != "notification":
                continue
            parts = p.get("part", [])
            if any(x.get("valueCode") == "result-available" for x in parts):
                notifications += [x["valueReference"]["reference"] for x in parts if x.get("name") == "focus" and "valueReference" in x]
        reports = []
        if call["tool"] == "get_study_result":
            for result in feed_result(out):
                for r in resource_tree(result):
                    if r.get("resourceType") == "DiagnosticReport" and r.get("status") == "final":
                        reports.append({"id":"DiagnosticReport/"+r["id"], "code":r["code"]["text"], "based_on":[b["reference"] for b in r.get("basedOn",[]) if "reference" in b], "finding":r.get("conclusion","")[:480]})
        if orders or notifications or call["tool"] == "get_study_result":
            visible.append({"event":call["sourceEventIndex"],"minute":call["atMinute"],"tool":call["tool"],
                            "study_orders":issued,"result_notifications":notifications,"returned_final_reports":reports})
    return visible


def eligible_pair(rec, required):
    e = rec["episode"]
    history = project_calls(rec["toolCalls"])
    observed, notices, orders = set(), {}, {}
    for j, event in enumerate(history):
        for reference in event["result_notifications"]:
            notices[reference] = j
        for order_id,code in event["study_orders"].items():
            orders.setdefault(order_id,(code,j))
        for report in event["returned_final_reports"]:
            refs = [ref for ref in report["based_on"] if ref in orders]
            if len(refs)!=1:continue
            order_id=refs[0]
            code, ordered_at=orders[order_id]
            prev = notices.get(report["id"])
            fresh = order_id not in observed
            observed.add(order_id)
            if not(fresh and code in required and prev is not None and ordered_at <= prev < j):
                continue
            rid, source_ep = required[code]
            pair = f"{e['id']}/{event['event']}/{code}"
            examples, refs = [], []
            for k, label in ((prev,"retrieve_report"),(j,"use_returned_report")):
                qid=digest(pair+"/"+str(history[k]["event"]))[:16]
                examples.append({"id":qid,"target_study":code,"target_order":order_id,"observations":history[:k+1]})
                refs.append({"id":qid,"pair":digest(pair)[:16],"action":label,
                             "evidence_event":history[k]["event"],"episode":e["id"],"task":e["taskId"],
                             "scenario":e["title"],"variant":e["source"]["variantId"],"criterion":rid,
                             "criterion_source_episode":source_ep})
            return examples, refs


def build(cache):
    failures = {(int(r["episode_id"]), r["rule_id"]):r for r in rows("failures.csv")}
    sample = rows("hand_label_sample.csv")
    ids = {int(r["item_id"].split("::",1)[0]) for r in sample}
    packets, criteria, failed_fallback_rules = {}, {}, set()
    source_coverage = Counter()
    exact_failures = set()
    for r in stream(cache):
        e=r["episode"]; k=key(e); eid=e["id"]
        if eid in ids:packets[eid]=r
        for ev in r["grade"]["rule_evidence"]:
            if ev["role"]=="met":
                criteria.setdefault((*k,ev["rule_id"]),(ev["note"],eid))
        rules=r["grade"]["detail"]["rules"]
        linked={ev["rule_id"] for ev in r["grade"]["rule_evidence"]}
        for rid, verdict in rules.items():
            if verdict not in ("missed","violated"):continue
            exact_failures.add((eid,rid))
            f=failures[eid,rid]
            source_coverage[(f["mechanism"],rid in linked)]+=1
            if f["mechanism"]=="Never done":failed_fallback_rules.add((*k,rid))
    assert exact_failures==set(failures)
    assert source_coverage["Never done",True]==0
    audited=[]; envelopes=[]; blind=[]
    for row in sample:
        eid,rid=row["item_id"].split("::",1);r=packets[int(eid)];e=r["episode"]
        ev=[x for x in r["grade"]["rule_evidence"] if x["rule_id"]==rid]
        note,source_id=criteria.get((*key(e),rid),("",None))
        status,detail,indices=audit_one(r,rid,ev,note)
        audited.append({"item_id":row["item_id"],"source_mechanism":row["mechanism"],"check":rid,"audit_status":status,
                        "basis":detail,"source_event_indices":indices,"truncated":e["truncated"],
                        "criterion_source_episode":source_id,"linked_evidence_count":len(ev)})
        blind.append({**row, "human_evidence_verdict":"","human_evidence_event_ids":"","human_acceptable_next_actions":""})
        envelopes.append({"item_id":row["item_id"],"episode":e["id"],"scenario":e["title"],"variant":e["source"]["variantId"],
                          "source_grade_id":e["source"]["gradeId"],"grade_sha256":e["source"]["gradeSha256"],
                          "events_sha256":e["source"]["eventsSha256"],"truncated":e["truncated"],"criterion":note,
                          "criterion_source_episode":source_id,"original_rule_evidence":ev,
                          "timeline":[{"at":s["clock"],"event":s["title"],"indices":s["sourceEventIndices"]} for s in e["steps"]]})
    assert len(audited)==100==len({a['item_id'] for a in audited})
    write_csv("sample_audit.csv",audited)
    write_csv("reviewer_input.csv", [{k:v for k,v in row.items() if k not in {"mechanism","domain","grader_note","agent_primary_diagnosis"}} for row in blind])
    write_jsonl("review_evidence.jsonl",envelopes)
    # Only build controls on variants/rules affected by the audit, with explicit named study codes.
    required=defaultdict(dict)
    audited_variants = {key(rec["episode"]) for rec in packets.values()}
    for t,v,rid in sorted(criteria):
        if (t,v) not in audited_variants:continue
        note, ex=criteria.get((t,v,rid),("",None))
        if "review" not in note.lower():continue
        for code in re.findall(r"\bstudy\.[a-zA-Z0-9_]+",note):
            required[t,v].setdefault(code,(rid,ex))
    pairs={}
    for r in stream(cache):
        e=r["episode"]; k=key(e)
        if k not in required or e["truncated"]:continue
        active={code:crit for code,crit in required[k].items() if crit[0] in r["grade"]["detail"]["rules"]}
        if not active:continue
        result=eligible_pair(r,active)
        if result:
            # One episode per variant. Prefer audited checks and break ties by a stable source identity.
            rid=result[1][0]["criterion"]
            priority=((e["id"],rid) not in failures, e["id"] not in ids, digest(str(e["id"])))
            if k not in pairs or priority<pairs[k][0]:pairs[k]=(priority,*result)
    tasks=sorted({k[0] for k in pairs},key=lambda t:digest("ehr1-audit-split-v1/"+t))
    print("Eligible variants and scenarios:",len(pairs),len(tasks),flush=True)
    if len(tasks)<2:raise ValueError("At least two distinct scenarios are required")
    held=set(tasks[:max(1,(len(tasks)+2)//3)])
    counts={}
    for split in ["dev","test"]:
        qs=[];ks=[]
        for (task,variant),(_,examples,answers) in pairs.items():
            if (task in held)!=(split=="test"):continue
            qs.extend(examples);ks.extend(answers)
        write_jsonl(split+"_inputs.jsonl",sorted(qs,key=lambda x:x["id"]))
        write_jsonl(split+"_answers.jsonl",sorted(ks,key=lambda x:x["id"]))
        counts[split]={"checkpoints":len(qs),"variants":len(qs)//2,"scenarios":len({x["task"] for x in ks})}
    summary={"episodes":MANIFEST["scope"]["episodes"],"failed_checks":len(exact_failures),
             "without_linked_evidence_in_legacy_bucket":source_coverage["Never done",False],
             "legacy_bucket_linked":source_coverage["Never done",True],"sample":dict(Counter(a["audit_status"] for a in audited)),
             "sample_legacy":dict(Counter(a["audit_status"] for a in audited if a["source_mechanism"]=="Never done")),"replay":counts}
    (DEST/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,indent=2))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache",type=Path,required=True,help="Directory containing the five .jsonl.gz source archives")
    build(parser.parse_args().cache)
