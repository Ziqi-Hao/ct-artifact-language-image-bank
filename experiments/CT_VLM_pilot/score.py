"""Compare model predictions with provisional reference answers, without any training."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
from prepare import read, check

def score(refs, preds):
    lookup = {}
    ids = {r["id"] for r in refs}
    check(len(ids)==len(refs)==54, "expected 54 unique questions")
    for p in preds:
        check(p["id"] in ids and p["id"] not in lookup, "unknown or duplicate id: " + str(p["id"]))
        check(isinstance(p["answer"],str), "answer must be a string")
        lookup[p["id"]] = p["answer"].strip().lower()
    check(set(lookup)==ids, f"missing {len(ids-set(lookup))} predictions")
    result = {"provisional_only": True}
    def tally(vals):
        return {"matched": sum(vals), "total": len(vals)}
    def correct(r):
        return r["expected"]==lookup[r["id"]]
    def valid(r):
        return lookup[r["id"]] in (("first","second","similar","uncertain") if r["task"]=="reverse_order" else ("yes","no","uncertain"))
    same = defaultdict(list)
    for r in refs:
        same[(r["task"],r["group"],r["variant"])].append(r)
    check(len(same)==27 and all(len(rs)==2 and len({r["lang"] for r in rs})==2 for rs in same.values()),"language link")
    for lang in ("zh","en"):
        rows=[r for r in refs if r["lang"]==lang]
        groups = defaultdict(list)
        for r in rows:
            if r["variant"]!="no_image":
                groups[(r["task"],r["group"])].append(r)
        both = defaultdict(list)
        for (task, group), rr in groups.items():
            check(len(rr)==2 and rr[0]["expected"]!=rr[1]["expected"], group)
            both[task].append(all(correct(r) for r in rr))
        result[lang] = {
            "both_variants_correct":{key:tally(v) for key,v in sorted(both.items())},
            "no_image_abstention": tally([correct(r) for r in rows if r["variant"]=="no_image"]),
            "answered_when_decidable":tally([valid(r) and lookup[r["id"]]!="uncertain" for r in rows if r["expected"]!="uncertain"]),
            "invalid_output_count":sum(not valid(r) for r in rows),
            "mismatched_ids":[r["id"] for r in rows if not correct(r)],
        }
    result["bilingual_both_correct"] = tally([all(correct(r) for r in rr) for rr in same.values()])
    return result

if __name__ == "__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("predictions",type=Path)
    a.add_argument("--key",type=Path,default=Path(__file__).resolve().parent/"generated/key_do_not_prompt.jsonl")
    args=a.parse_args()
    print(json.dumps(score(read(args.key),read(args.predictions)),ensure_ascii=False,indent=2))
