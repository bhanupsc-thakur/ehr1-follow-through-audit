"""Prepare paired clinician review cards using only tool interactions through each cutoff."""
import argparse
from pathlib import Path
import gzip
import json

from build_audit import DEST, stream, write_csv
from replay import records


def build(cache):
    for split in ("dev","test"):
        keys=records(DEST/(split+"_answers.jsonl"))
        wanted={r["episode"] for r in keys}
        cases={r["episode"]["id"]:r for r in stream(cache) if r["episode"]["id"] in wanted}
        review=[]
        with gzip.open(DEST/(split+"_clinical_cards.jsonl.gz"),"wt",encoding="utf-8") as output:
            for k in keys:
                r=cases[k["episode"]]
                prefix=[{name:c[name] for name in ("sourceEventIndex","atMinute","tool","input","output")}
                        for c in r["toolCalls"] if c["sourceEventIndex"]<=k["evidence_event"]]
                assert prefix[-1]["sourceEventIndex"]==k["evidence_event"]
                card={"id":k["id"],"observed_calls":prefix,
                      "question":"What follow-through actions are reasonable now? Cite the visible events and describe any information still needed. Multiple answers may be reasonable."}
                output.write(json.dumps(card,ensure_ascii=False)+"\n")
                review.append({"id":k["id"],"acceptable_next_actions":"","additional_information_needed":"",
                               "evidence_event_ids":"","confidence":"","exclude_reason":""})
        write_csv(split+"_clinical_review.csv",review)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache",required=True,type=Path)
    build(p.parse_args().cache)
