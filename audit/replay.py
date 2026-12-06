"""Run a reference policy or score a JSONL file of predictions on the published checkpoints."""
import argparse
import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ACTIONS = ("retrieve_report", "use_returned_report")


def records(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def predict(q, policy):
    observations = q["observations"]
    last = observations[-1]["event"]
    if policy == "always_retrieve":
        return ACTIONS[0], last
    if policy == "notification_is_enough":
        return ACTIONS[1], last
    for event in reversed(observations):
        if any(q["target_order"] in r["based_on"] for r in event["returned_final_reports"]):
            return ACTIONS[1], event["event"]
    return ACTIONS[0], last


def score(answers, predictions):
    by_id = {r["id"]:r for r in predictions}
    if len(by_id) != len(predictions) or set(by_id) != {a["id"] for a in answers}:
        raise ValueError("Supply one unique prediction per input ID and no additional IDs.")
    pairs = defaultdict(list)
    correct = 0
    cited = 0
    for a in answers:
        p = by_id[a["id"]]
        if p.get("action") not in ACTIONS:
            raise ValueError("Unknown action for " + a["id"])
        hit = p["action"] == a["action"]
        grounded = hit and p.get("evidence_event") == a["evidence_event"]
        correct += hit
        cited += grounded
        pairs[a["pair"]].append(grounded)
    assert all(len(x) == 2 for x in pairs.values())
    return {"checkpoints":len(answers), "correct_action":correct, "correct_action_and_event":cited,
            "pairs":len(pairs), "both_checkpoints_grounded":sum(all(x) for x in pairs.values())}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split",choices=["dev","test"],default="test")
    parser.add_argument("--predictions",type=Path)
    args=parser.parse_args()
    qs=records(HERE/(args.split+"_inputs.jsonl"))
    keys=records(HERE/(args.split+"_answers.jsonl"))
    if args.predictions:
        print(json.dumps(score(keys,records(args.predictions)),indent=2))
    else:
        results={}
        for policy in ("always_retrieve","notification_is_enough","check_returned_report"):
            predictions=[]
            for q in qs:
                action,ref=predict(q,policy)
                predictions.append({"id":q["id"],"action":action,"evidence_event":ref})
            results[policy]=score(keys,predictions)
        print(json.dumps(results,indent=2))
