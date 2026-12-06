"""Compare independently completed copies of reviewer_input.csv."""
import argparse
import csv
from collections import Counter
from pathlib import Path

CATEGORIES = {"skipped_in_record", "partial", "observed", "unclear", "truncated"}


def load(path):
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    labels = {r["item_id"]:r["human_evidence_verdict"].strip() for r in rows}
    if len(labels)!=len(rows) or set(labels.values()) - CATEGORIES - {""}:
        raise ValueError("Duplicate item IDs or unknown verdicts.")
    return labels


def agreement(left, right):
    if left.keys()!=right.keys():
        raise ValueError("The two files must contain the same item IDs.")
    pairs=[(a,right[k]) for k,a in left.items() if a and right[k]]
    if not pairs:
        return "No paired clinician labels. Agreement is pending."
    n=len(pairs)
    observed=sum(a==b for a,b in pairs)/n
    ca,cb=Counter(a for a,b in pairs),Counter(b for a,b in pairs)
    chance=sum(ca[x]*cb[x] for x in CATEGORIES)/n**2
    kappa="undefined" if chance==1 else f"{(observed-chance)/(1-chance):.3f}"
    return f"Paired labels {n}/{len(left)}. Agreement {observed:.1%}. Cohen kappa {kappa}."


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reviewer_a",type=Path)
    p.add_argument("reviewer_b",type=Path)
    args=p.parse_args()
    print(agreement(load(args.reviewer_a),load(args.reviewer_b)))
