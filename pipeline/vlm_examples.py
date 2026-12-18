"""Stream one input format at a time. Data are research drafts, not adjudicated labels."""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE if (HERE / "vqa.jsonl").exists() else HERE.parent / "bank"
REVIEW_ROLES = {"algorithm": "校正算法", "protocol": "实验与采集设置", "finding": "研究结果",
                "limitation": "适用局限", "training": "训练数据构造", "validation": "评估建议"}
STUDY_BASES = {"method": "方法", "result": "报告结果", "inference": "原理推断", "proposal": "建议验证"}
CLASS_FOCUS = {"site": "部位与形态", "diff": "鉴别与反例", "mixed": "多伪影并存",
               "post": "校正前后", "param": "参数与机制"}


def as_example(row, lang="zh"):
    """Output a model-neutral draft. Apply your model's image processor/chat template later."""
    suffix = {"zh": "", "en": "_en"}[lang]
    if row.get("format") == "passage":
        return {"text": row["text" + suffix]}
    question = row["question" + suffix]
    if "image" in row:
        # Resolve the image path from the data root, not from the export destination.
        question = [{"type": "image", "image": row["image"]},
                    {"type": "text", "text": question}]
    return {"messages": [
        {"role": "user", "content": question},
        {"role": "assistant", "content": row["answer" + suffix]},
    ]}


def examples(mode, lang="zh", root=DATA, kind=None, origin=None, topic=None, role=None, bases=None, focus=None):
    source = "vqa.jsonl" if mode == "vqa" else "text.jsonl"
    with (root / source).open(encoding="utf8") as stream:
        for line in stream:
            row = json.loads(line)
            if row.get("format", "vqa") != mode:
                continue
            if kind and row.get("kind") != kind:
                continue
            if origin and row.get("origin") != origin:
                continue
            task = row.get("classification", {})
            if topic and topic not in task.get("topics", [row.get("topic_id")]):
                continue
            if focus and task.get("focus") != focus:
                continue
            if role and row.get("correction_review", {}).get("role") != role:
                continue
            if bases and row.get("correction_review", {}).get("basis") not in bases:
                continue
            if mode == "vqa" and not (root / row["image"]).is_file():
                raise FileNotFoundError(row["image"])
            yield as_example(row, lang)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["qa", "passage", "vqa"])
    parser.add_argument("--lang", choices=["zh", "en"], default="zh")
    parser.add_argument("--root", type=Path, default=DATA)
    parser.add_argument("--kind", help="For example, classification, study, reduction or evidence")
    parser.add_argument("--origin", help="For example, literature_qa or authored_scenario")
    parser.add_argument("--topic", help="Match a topic in any position, including secondary findings")
    parser.add_argument("--focus", choices=CLASS_FOCUS, help="Select one classification exercise type")
    parser.add_argument("--role", choices=REVIEW_ROLES, help="Filter correction QA by its teaching purpose")
    parser.add_argument("--basis", nargs="+", choices=STUDY_BASES,
                        help="Accept any listed evidence basis, e.g. --basis method result")
    parser.add_argument("--out", type=Path, help="New UTF-8 JSONL path. Default: show one record.")
    args = parser.parse_args()
    rows = examples(args.mode, args.lang, args.root, args.kind, args.origin, args.topic, args.role,
                    args.basis, args.focus)
    selected = list(rows)
    if not selected:
        parser.error("No matching records")
    if args.out:
        with args.out.open("x", encoding="utf8", newline="\n") as out:
            for example in selected:
                out.write(json.dumps(example, ensure_ascii=False) + "\n")
    else:
        print(json.dumps(selected[0], ensure_ascii=False, indent=2))
    print(f"{len(selected)} draft examples matched. Image paths are relative to {args.root}.",
          file=sys.stderr)


if __name__ == "__main__":
    main()
