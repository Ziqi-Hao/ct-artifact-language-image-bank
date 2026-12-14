"""Generate a no-training CT QC probe and review queue from v2. Python 3.10+."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

def read(p):
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x]

def dump(p, rows):
    with p.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def route(p):
    n = int(p["id"][1:])
    if n in (36, 37):
        return "隔离", "图上直接印有答案和模型分数。原图不用于盲测或监督。"
    if n in (19, 20):
        return "先拆图", "上下排标签相反。分别定位 A–J 并复核。不能把行号或字母提供给模型。"
    if n in (13, 14, 15, 26, 27, 32, 33, 34, 35):
        return "先拆图", "相同图像文件对应不同部位或条件。逐面板核对，比较任务保留配对。"
    if n <= 12:
        return "条纹与目标显示", "核对字母和视野。仅保留单图可见事实。增减变化须同时提供对应的参照图。"
    if n in (24, 25):
        return "同图换目标", "分别询问舌根与颈椎。仅评运动样表现。不可从单层断言患者发生了吞咽。"
    if n in (22, 23, 68):
        return "排序候选", "仅按原文同目标组核对比较轴。打乱面板顺序。不推算 HU、真实 SNR 或统一严重度。"
    if n in (16, 17, 18, 30, 31, 40, 41, 43, 44, 51, 52, 54, 62, 63, 64, 71, 72, 73, 91, 105, 106, 107, 111, 129):
        return "多图核查", "核对对象、模态、窗及前后条件。不同个体不当成同人前后对照。先确认图注是否支持方向。"
    if n in (59, 60, 61, 65, 66, 67, 135):
        return "原研究量表", "保留原研究的目标、量表方向及定义。不可直接映射至本项目四级严重度。"
    if p["modality_scope"] == "体模、模拟或合成":
        return "体模与模拟", "区分装置、投影、体模和合成重建。仅在适用的独立任务中复核。"
    if p["modality_scope"] == "CT 示例":
        return "背景与任务定位", "先查取样框、标注、部位与质量要求。缺少观察结论时不填标签。"
    return "独立资料", "保留作方法、定位或测量说明。勿混作普通轴位 CT 训练样本。"

def make_tasks(by_id):
    prompts, keys = {}, {}
    def add(lang, group, task, spec, used, q, label, values):
        zh = lang == "zh"
        prompt = q + (f" 只依据所给图像，证据不足时选 uncertain。只输出 {values} 中的一个值。"
                      if zh else f" Use only the supplied images. If evidence is insufficient, select uncertain. Output exactly one of {values}.")
        files = [by_id[i]["file"] for i in used]
        ident = hashlib.sha256(json.dumps([prompt, files], ensure_ascii=False).encode()).hexdigest()[:12]
        check(ident not in prompts and label in values.split("/"), ident)
        prompts[ident] = dict(id=ident, images=files, prompt=prompt)
        key = dict(id=ident, lang=lang, group=group, task=task, variant=spec, expected=label,
                   evidence_ids=used, source_group=group.split("-")[0],
                   training_eligible=False, status="draft_control" if not used else "draft_for_review")
        keys[ident] = key
    for lang in ("zh", "en"):
        zh = lang == "zh"
        binary = "yes/no/uncertain"
        order = "first/second/similar/uncertain"
        for fig, cn, en, x, y, ans in [
            ("04", "活动舌", "the mobile tongue", "V001", "V002", "yes"),
            ("05", "双侧腭扁桃体", "both palatine tonsils", "V005", "V006", "yes"),
            ("06", "口底及舌外肌", "the floor of the mouth and extrinsic tongue muscles", "V009", "V011", "no"),
        ]:
            g = "R008-F" + fig
            q = f"可见的条纹是否妨碍辨认{cn}？" if zh else f"Do visible streaks interfere with visualization of {en}?"
            comp = (f"按输入顺序，哪幅图中的{cn}受条纹遮挡更明显？不用图上字母作答。"
                    if zh else f"In input order, which image shows more obscuration of {en} by streaks? Ignore printed panel letters.")
            other = "no" if ans == "yes" else "yes"
            for v, ids, a in [("x",[x],ans), ("y",[y],other), ("no_image",[],"uncertain")]:
                add(lang, g, "change_image", v, ids, q, a, binary)
            for v, ids, a in [("xy",[x,y],ans), ("yx",[y,x],other), ("no_image",[],None)]:
                pick = {"yes":"first", "no":"second", None:"uncertain"}[a]
                add(lang, g, "reverse_order", v, ids, comp, pick, order)
        for target, name, en, ans in [("tongue", "舌根", "the tongue base","yes"), ("spine","颈椎","the cervical spine","no")]:
            q = f"在{name}区域能否看到运动样伪影？" if zh else f"Are motion-like artifacts visible at {en}?"
            for i in ["V024", "V025"]:
                add(lang, by_id[i]["figure"], "change_target", target, [i], q, ans, binary)
            add(lang, "R037-ctrl-" + target, "change_target", "no_image", [], q, "uncertain", binary)
        q = ("待评图中的条纹范围是否比对应的参照图小？待评图排第一，参照图如有则排第二。"
             if zh else "Are the streaks less extensive in the test image than in the matching reference? The test image comes first and the reference, if supplied, comes second.")
        for v, ids, ans in [("alone",["V003"],"uncertain"), ("with_reference",["V003","V001"],"yes"), ("no_image",[],"uncertain")]:
            add(lang, "R008-F04", "add_reference", v, ids, q, ans, binary)
    check(len(prompts)==54 and sum(not p["images"] for p in prompts.values())==18, "unexpected prompt count")
    return [prompts[i] for i in sorted(prompts)], [keys[i] for i in sorted(keys)]

def prepare(repo, out):
    bank = repo/"bank"
    pairs = read(bank/"audit/pairs.jsonl")
    by_id = {p["id"]:p for p in pairs}
    check(len(pairs)==len(by_id)==140 and all(p["training_eligible"] is False for p in pairs), "Expected v2 draft snapshot")
    prompts, keys = make_tasks(by_id)
    required = {i for k in keys for i in k["evidence_ids"]}
    linked = defaultdict(list)
    for p in pairs:
        linked[p["sha256"]].append(p["id"])
        if p["id"] in required:
            check(p["file"] and sha(bank/p["file"])==p["sha256"], p["id"])
    queue = []
    for p in pairs:
        route_name, note = route(p)
        shared = linked[p["sha256"]]
        queue.append(dict(id=p["id"], source=p["source"], figure=p["figure"], where=p["where"],
            mode=p["modality_scope"], same_file_ids=shared if len(shared)>1 else [],
            in_public=bool(p["file"]), route=route_name, action=note, in_probe=p["id"] in required,
            group_floor=p["family"], source_seen_in_probe=p["source"] in {"R008","R037"},
            file_sha256=p["sha256"], training_eligible=False))
    prototypes = read(repo/"data/ct_artifacts_vlm_corpus.jsonl")
    texts = read(repo/"data/v2/ct_qc_bilingual.jsonl")
    index=[]
    for p in prototypes:
        obs = [t for t in texts if t["kind"]=="observation" and t["positive_ids"]==[p["id"]]]
        check(len(obs)==5 and all(t["required_evidence"]==[p["evidence"]] for t in obs), p["id"])
        index.append(dict(prototype_id=p["id"], evidence=p["evidence"], observation_ids=[t["id"] for t in obs],
                          single_axial_retrieval=p["evidence"]=="axial", image_mapping=None))
    check(len(index)==23 and sum(x["single_axial_retrieval"] for x in index)==9, "check text version")
    out.mkdir(exist_ok=True, parents=True)
    for name, items in (("review_queue",queue), ("text_index",index), ("questions",prompts), ("key_do_not_prompt",keys)):
        dump(out/(name+".jsonl"), items)
    result = dict(sources=sorted({by_id[i]["source"]for i in required}), files=len(required),
                  parent_figures=len({by_id[i]["figure"] for i in required}), prompts=len(prompts),
                  no_image=sum(not x["images"] for x in prompts), review_queue=dict(Counter(x["route"] for x in queue)),
                  training_exported=0)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("repo", type=Path)
    a.add_argument("--out", type=Path, default=Path("generated"))
    args = a.parse_args()
    prepare(args.repo, args.out)
