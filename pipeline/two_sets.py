"""Check the two curated JSONL files, their Excel view and the portable ZIP."""
import argparse
import zipfile
from pathlib import Path
from collections import Counter
from xml.etree import ElementTree as ET
from build import BANK, ROOT, js, lines, rd, sha
from vlm_examples import examples, REVIEW_ROLES, STUDY_BASES, CLASS_FOCUS
from build_passages import make as make_passages

PACKAGE = ROOT / "experiments/CT_VQA_text.zip"
KINDS = ("mechanism", "conditions", "visibility", "example")
QA_KINDS = ("parameter", "anatomy", "differential", "reduction")
SCENARIOS = ("pattern", "evidence", "pattern", "terminology", "verification",
             "evidence", "evidence", "impact", "impact", "impact")
TOPIC_START = KINDS + tuple(k for k in QA_KINDS for _ in range(2))
ROLE_BASES = {"algorithm": {"method"}, "protocol": {"method", "result"}, "finding": {"result"},
              "limitation": {"inference"}, "training": {"method"}, "validation": {"proposal"}}
INPUTS = {"projection", "paired", "phantom", "multiphase", "image", "reconstruction",
          "spectral", "position", "motion", "hybrid", "hardware"}


def check_workbook(qa, texts, workbook):
    with zipfile.ZipFile(workbook) as book:
        assert book.testzip() is None
        xml = lambda name: ET.fromstring(book.read("xl/" + name + ".xml"))
        names = [node.get("name") for node in xml("workbook").find("{*}sheets")]
        assert names == ["论文图像 VQA", "伪影知识"]
        shared = ["".join(s.itertext()) for s in xml("sharedStrings")]
        for n, records in enumerate((qa, texts), 1):
            sheet = xml(f"worksheets/sheet{n}")
            cells, links = {}, {}
            for cell in sheet.findall(".//{*}c"):
                pos, val = cell.get("r"), cell.findtext("{*}v")
                assert cell.get("t") != "e", (n, pos)
                cells[pos] = shared[int(val)] if cell.get("t") == "s" else val
                formula = cell.findtext("{*}f")
                if formula:
                    assert formula.startswith('HYPERLINK("') and val and "#REF!" not in formula
                    links[pos] = formula.split('"')[1]
            topics = list(dict.fromkeys(t["topic_id"] for t in texts))
            assert len(links) == (2 * len(qa) if n == 1 else len(texts) + 5 * len(topics)), len(links)
            if n == 2:
                counts = Counter(t["topic_id"] for t in texts if t["format"] == "qa")
                layout = {}
                header = 5 + 2 * len(topics)
                for index, topic in enumerate(topics):
                    layout[topic] = (5 + 2 * index, header)
                    header += counts[topic] + 1
                positions = Counter()
                read_positions = {}
                for topic in topics:
                    n_items = sum(1 for t in texts if "passage" in t and t["topic_id"] == topic)
                    read_positions[topic] = header + 1
                    i = layout[topic][0]
                    assert links[f"A{i}"] == f"#'伪影知识'!A{header}"
                    assert links[f"A{header}"] == f"#'伪影知识'!A{i}"
                    header += 1 + n_items
            for offset, rec in enumerate(records):
                if n == 1:
                    i = 5 + offset
                    assert cells[f"B{i}"] == rec["id"]
                    assert cells[f"D{i}"] == rec["question"]
                    assert cells[f"F{i}"] == rec["answer"]
                    assert links[f"G{i}"] == rec["image"]
                    assert links[f"H{i}"] == rec["source"]["url"]
                else:
                    topic = rec["topic_id"]
                    i, header = layout[topic]
                    part = positions[topic]
                    positions[topic] += 1
                    assert cells[f"A{i}"] == rec["type"] + "  ↓"
                    assert cells[f"A{i+1}"] == f"查看 {counts[topic]} 道题 ↓"
                    assert links[f"A{i+1}"] == f"#'伪影知识'!A{header}"
                    assert links[f"A{header}"] == f"#'伪影知识'!A{i}"
                    if "passage" in rec:
                        row = read_positions[topic]
                        read_positions[topic] += 1
                        assert cells[f"A{row}"].endswith(rec["id"]), rec["id"]
                        assert cells[f"C{row}"] == rec["text"].split("\n")[1], rec["id"]
                        for key in rec["passage"]["reference_ids"]:
                            assert key.removeprefix(topic+".") in cells[f"G{row}"], (rec["id"],key)
                        link = f"I{row}"
                    elif part < len(KINDS):
                        col = "CEGI"[part]
                        assert cells[f"{col}{i}"] == rec["text"].split("\n")[1], rec["id"]
                        link = f"{col}{i+1}"
                    else:
                        row = header + 1 + part - len(KINDS)
                        assert cells[f"C{row}"] == rec["question"], rec["id"]
                        assert cells[f"G{row}"] == rec["answer"], rec["id"]
                        if "correction_review" in rec:
                            assert cells[f"A{row}"] == REVIEW_ROLES[rec["correction_review"]["role"]]
                        if "classification" in rec:
                            assert cells[f"A{row}"] == CLASS_FOCUS[rec["classification"]["focus"]]
                            if records[offset-1]["kind"] != "classification":
                                assert links[f"C{header}"] == f"#'伪影知识'!A{row}"
                                assert cells[f"C{header}"].startswith(rec["type"])
                        link = f"I{row}"
                    assert links[link] == rec["sources"][0]["url"]
                    assert cells[link].startswith(rec["sources"][0]["label"])
                    if rec["kind"] == "study":
                        note = "教学演算" if rec["teaching_example"] else STUDY_BASES[rec["correction_review"]["basis"]]
                        assert cells[link].endswith(" · " + note), rec["id"]
        anchors = [(int(a.findtext("{*}from/{*}row")), int(a.findtext("{*}from/{*}col")))
                   for a in xml("drawings/drawing1")]
        starts = [(i + 4, 0) for i, item in enumerate(qa) if not i or item["image"] != qa[i-1]["image"]]
        assert anchors == starts and len(starts) == len({q["image"] for q in qa})


def check_correction(qa, texts):
    # Preserve the published titles, but check the wording actually sent to the model.
    for rec in qa + texts:
        content = " ".join(rec.get(k, "") for k in
                           ("text", "text_en", "question", "answer", "question_en", "answer_en"))
        assert not any(term in content.lower() for term in
                       ("消除", "去金属处理", "完全消失", "eliminat", "completely disappeared")), rec["id"]
        assert ("correction_review" in rec) == (rec.get("kind") in {"reduction", "study"}), rec["id"]
    rows = [t for t in texts if "correction_review" in t]
    study = [t for t in rows if t["kind"] == "study"]
    assert len(study) == 160 and sum(t["teaching_example"] for t in study) == 8
    assert len({t["sources"][0]["url"] for t in study}) == 52
    assert Counter(t["correction_review"]["basis"] for t in study) == {
        "method": 25, "result": 27, "inference": 59, "proposal": 49}
    for t in study:
        assert t["origin"] == "literature_qa" and t["format"] == "qa"
        assert t["teaching_example"] == ("教学演算" in t["source_note"])
        if t["teaching_example"]:
            assert t["correction_review"]["basis"] in {"inference", "proposal"}
    sources = {s["url"] for t in rows for s in t["sources"]}
    review = rd(ROOT / "docs/CT_CORRECTION_REVIEW.md")
    assert len(sources) == 52 and all(f"]({url})" in review for url in sources)
    assert Counter(r["correction_review"]["basis"] for r in rows) == {
        "method": 46, "proposal": 60, "inference": 67, "result": 33}
    assert Counter(r["correction_review"]["role"] for r in rows) == {
        "algorithm": 33, "validation": 60, "limitation": 67, "protocol": 10, "finding": 30, "training": 6}
    for rec in rows:
        meta = rec["correction_review"]
        assert meta["basis"] in ROLE_BASES[meta["role"]] and meta["input"] in INPUTS, rec["id"]
        assert rec["source_note"].startswith(rec["sources"][0]["label"])
        assert all(s["label"] in rec["source_note"] for s in rec["sources"]), rec["id"]
    for role in REVIEW_ROLES:
        selection = [t for t in rows if t["correction_review"]["role"] == role]
        for lang, suffix in (("zh", ""), ("en", "_en")):
            output = list(examples("qa", lang, BANK, role=role))
            assert [r["messages"][0]["content"] for r in output] == [t["question"+suffix] for t in selection]
    for bases in [*[(key,) for key in STUDY_BASES], ("method", "result")]:
        selection = [t for t in study if t["correction_review"]["basis"] in bases]
        output = examples("qa", root=BANK, kind="study", bases=bases)
        assert [r["messages"][0]["content"] for r in output] == [t["question"] for t in selection]


def check_classification(texts, topics):
    rows = [t for t in texts if t["kind"] == "classification"]
    assert len(rows) == 334 and len({s["url"] for t in rows for s in t["sources"]}) == 42
    assert all(("classification" in t) == (t["kind"] == "classification") for t in texts)
    passages = {t["id"] for t in texts if t["format"] == "passage"}
    names = {t["topic_id"]: t["type"] for t in texts}
    verdicts = {"supported": "支持", "unsupported": "不支持", "uncertain": "证据不足"}
    changes = {"reduced_residual": "减轻但有残余", "persistent": "仍存在，未见明显减轻",
               "new_appearance": "对照显示新增异常", "not_visible": "当前未见原表现",
               "indeterminate": "无法单独判断处理效果"}
    seen = Counter()
    for t in rows:
        task = t["classification"]
        key, ids = task["focus"], task["topics"]
        assert t["origin"] == "authored_classification" and t["teaching_example"]
        assert t["format"] == "qa" and key in CLASS_FOCUS and ids[0] == t["topic_id"]
        assert len(ids) == len(set(ids)) and set(ids) <= set(topics)
        assert len(ids) in ((2, 3) if key == "mixed" else (1,))
        assert [p.split(".")[0] for p in t["reference_ids"]] == ids
        assert set(t["reference_ids"]) <= passages
        assert all(s["label"] in t["source_note"] for s in t["sources"])
        seen[ids[0], key] += 1
        assert t["id"] == f"{ids[0]}.{key}{seen[ids[0], key]:02d}"
        if key in ("site", "mixed"):
            assert task["supported"] == ids
            assert all(names[i] in t["answer"] for i in ids)
        else:
            assert "supported" not in task
        if key == "diff":
            assert t["answer"].startswith(verdicts[task["verdict"]] + "。")
        if key == "post":
            assert t["answer"].startswith(changes[task["change"]] + "。")
    for topic in topics:
        group = [r["classification"] for r in rows if r["topic_id"] == topic]
        assert all(seen[topic, key] == 3 for key in CLASS_FOCUS if key != "mixed")
        assert {x["verdict"] for x in group if x["focus"] == "diff"} == set(verdicts)
    mixed = [t["classification"]["topics"] for t in rows if t["classification"]["focus"] == "mixed"]
    assert Counter(map(len, mixed)) == {2: 55, 3: 3}
    assert {i for group in mixed for i in group} == set(topics)
    assert len({frozenset(group) for group in mixed}) == len(mixed)
    for focus in CLASS_FOCUS:
        expected = [t for t in rows if t["classification"]["focus"] == focus]
        assert [r["messages"][0]["content"] for r in examples("qa", root=BANK, focus=focus)] == [
            t["question"] for t in expected]
    for topic in topics:
        expected = [t for t in rows if topic in t["classification"]["topics"]]
        selected = examples("qa", "en", BANK, kind="classification", topic=topic)
        assert [r["messages"][0]["content"] for r in selected] == [t["question_en"] for t in expected]


def check_records(qa, texts):
    check_correction(qa, texts)
    figures = {f["id"]: f for f in lines(BANK / "audit/figures.jsonl")}
    previous = {p["id"]: p for p in lines(BANK / "audit/pairs.jsonl")}
    papers = set()
    images = {}
    assert len(qa) == len({q["id"] for q in qa}) == len({(q["image"], q["question"]) for q in qa})
    for q in qa:
        s = q["source"]
        f, p = figures[s["figure_id"]], previous[s["prior_record"]]
        assert f["id"] == p["figure"] and f["source"] == p["source"] == s["paper_id"]
        assert f["path"] == q["image"] and q["image"].startswith("figures/")
        assert f["sha"] == p["figure_sha256"] == s["sha256"]
        assert s["url"] == (f["pageurl"] or f["article"]) and s["url"].startswith("https://")
        assert s["license"] == f["lic"] == "CC BY 4.0" and s["license_url"] == f["licenseurl"]
        assert s["doi"] == f["doi"] and s["location"] == f["loc"] and s["panels"]
        assert f["modality_scope"] in {"CT 示例", "体模、模拟或合成"}
        assert (s["origin"] == "论文 CT 图例") == (f["modality_scope"] == "CT 示例")
        assert all(q[k].strip() for k in ("question", "answer", "question_en", "answer_en"))
        papers.add(s["paper_id"])
        images[q["image"]] = f["sha"]
    assert (len(qa), len(images), len(set(images.values())), len(papers)) == (31, 19, 19, 10)
    for path, digest in images.items():
        assert sha(BANK / path) == digest, path
    topics = list(dict.fromkeys(t["topic_id"] for t in texts))
    assert set(topics) == set(js(ROOT / "configs/artifact_23_to_8.json")["mapping"])
    assert len(texts) == len({t["id"] for t in texts}) == 3000
    original, added = texts[:1000], texts[1000:]
    assert added == make_passages(original)
    assert Counter(t["kind"] for t in added) == dict(lesson=184,context=161,finding=437,
        distinction=469,contrast=391,joint=358)
    for t in added:
        p = t["passage"]
        assert t["format"] == "passage" and "question" not in t and "answer" not in t
        assert p["topics"][0] == t["topic_id"] and set(p["topics"]) <= set(topics)
        assert p["reference_ids"] and p["family"] and p["basis"]
        assert p["basis"] != "teaching" or t["teaching_example"]
    for col, count in [("new",2000),("core",276),("scenarios",1655)]:
        assert len(list(examples("passage", root=BANK, collection=col))) == count
    assert len(list(examples("passage", root=BANK, collection="new", one_per_family=True))) == len(
        {x["passage"]["family"] for x in added})
    for topic in topics:
        chosen = [r["text_en"] for r in added if topic in r["passage"]["topics"]]
        assert [r["text"] for r in examples("passage","en",BANK,topic=topic,collection="new")] == chosen
    check_classification(texts, topics)
    order = []
    for topic in topics:
        study = [t for t in texts if t["topic_id"] == topic and t["kind"] == "study"]
        assert study and [r["id"] for r in study] == [f"{topic}.study{i+1:02d}" for i in range(len(study))]
        size = sum(t["topic_id"] == topic and t["kind"] == "classification" for t in texts)
        kinds = TOPIC_START + ("study",) * len(study) + ("classification",) * size + SCENARIOS
        order.extend((topic, k) for k in kinds)
    assert [(r["topic_id"], r["kind"]) for r in original] == order
    assert len({s["url"] for r in texts for s in r["sources"]}) == 69
    originals = {r["id"]: r for r in lines(ROOT / "data/v2/authored.jsonl")}
    assert {t["seed_id"] for t in texts if "seed_id" in t} == set(originals)
    passages = {r["id"]: r for r in texts if r["format"] == "passage"}
    questions = [r for r in texts if r["format"] == "qa"]
    assert len(passages) == 2092 and len(questions) == 908
    assert Counter(x["origin"] for x in questions) == {
        "literature_qa": 344, "authored_scenario": 230, "authored_classification": 334}
    assert Counter(t["answer"].split("。")[0] for t in questions if t["kind"] == "evidence") == {
        "支持": 23, "不支持": 23, "证据不足": 23}
    for suffix in ("", "_en"):
        for field in ("question", "answer"):
            assert len({t[field+suffix] for t in questions}) == len(questions)
        assert len({t["text"+suffix] for t in texts}) == len(texts)
        assert len({(t["topic_id"], t["type"+suffix]) for t in texts}) == len(topics)
    for t in texts:
        assert t["id"].startswith(t["topic_id"] + ".")
        assert "image" not in t and t["sources"] and t["source_note"]
        assert all(s["title"] and s["label"] and s["url"].startswith("https://") for s in t["sources"])
        if t["origin"] == "authored_scenario":
            seed = originals[t["seed_id"]]
            assert t["teaching_example"] and seed["family_id"] == t["seed_family"]
            assert t["seed_id"].startswith(t["topic_id"]+"-")
            zh, en = seed["zh"], seed["en"]
            # Keep the historical seeds intact and permit only these two terminology edits.
            if seed["id"] == "mar_lucency-3-obs":
                zh = zh.replace("只有去金属处理后", "仅金属伪影校正后")
            if seed["id"] == "bone_band-specific-severe":
                en = en.replace("eliminates the target boundary", "obscures the target boundary")
            assert t["question"].startswith(zh) and t["question_en"].startswith(en)
            assert passages[t["reference_id"]]["topic_id"] == t["topic_id"]
        for suffix in ("", "_en"):
            first, second = t["text" + suffix].split("\n")
            assert first.strip() and second.strip()
            if t["format"] == "passage":
                assert first == t["type"+suffix] and (t["kind"] in KINDS or "passage" in t)
                if "passage" in t:
                    assert not any(sign in second for sign in ("？","?","\ufffd")), t["id"]
            else:
                assert first == t["question"+suffix] and second == t["answer"+suffix]
                assert second.casefold() not in first.casefold(), t["id"]
    for lang, suffix in (("zh", ""), ("en", "_en")):
        for mode, selection in (("vqa", qa), ("qa", questions), ("passage", passages.values())):
            result = list(examples(mode, lang, BANK))
            assert len(result) == len(selection)
            for rec, record in zip(selection, result):
                if mode == "passage":
                    assert record == {"text": rec["text"+suffix]}
                    continue
                question = rec["question"+suffix]
                if mode == "vqa":
                    question = [{"type": "image", "image": rec["image"]}, {"type": "text", "text": question}]
                assert record == {"messages": [{"role": "user", "content": question},
                                                 {"role": "assistant", "content": rec["answer"+suffix]}]}
    assert all(r["reviewed"] is False for r in qa + texts)
    return papers, images


def verify_two_sets(pack=False, workbook=BANK / "CT_VLM.xlsx"):
    if not __debug__:
        raise RuntimeError("Run without -O to enable all assertions")
    qa, texts = (lines(BANK / name) for name in ("vqa.jsonl", "text.jsonl"))
    papers, images = check_records(qa, texts)
    check_workbook(qa, texts, workbook)
    sections = rd(BANK / "ATTRIBUTION.md").split("### ")[1:]
    credits = [part for part in sections if part[:4] in papers]
    assert {part[:4] for part in credits} == papers
    note = ("# 论文图像来源与署名\n\n文件名前四位对应下方论文编号。原图保留 PMC 文件或论文 PDF 的整幅图区，"
            "Excel 使用缩略图。图中原有的字母和标记均保留。图像问答与知识文本由项目根据图像和文献编写，"
            "尚待专业复核。每道题的原图链接或文献入口、图号、面板、许可和文件校验值见 vqa.jsonl 的 source。"
            "文字参考文献见 text.jsonl 的 sources。标为 teaching_example=true 的情境和演算用来解释原理，"
            "不代表新增患者或实测数据。\n\n")
    files = {p: (BANK / p).read_bytes() for p in ("vqa.jsonl", "text.jsonl", *images)}
    files["CT_VLM.xlsx"] = workbook.read_bytes()
    files["ATTRIBUTION.md"] = (note + "".join("### " + x for x in credits)).encode("utf8")
    files["vlm_examples.py"] = (ROOT / "pipeline/vlm_examples.py").read_bytes()
    files["VLM_FORMATS.md"] = (ROOT / "docs/VLM_FORMATS.md").read_bytes()
    files["CT_CORRECTION_REVIEW.md"] = (ROOT / "docs/CT_CORRECTION_REVIEW.md").read_bytes()
    if pack:
        with zipfile.ZipFile(PACKAGE, "w") as z:
            for key in sorted(files):
                entry = zipfile.ZipInfo("CT/" + key, (2026, 12, 18, 0, 0, 0))
                z.writestr(entry, files[key], compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(PACKAGE) as z:
        assert sorted(z.namelist()) == sorted("CT/" + k for k in files)
        for path, data in files.items():
            assert z.read("CT/" + path) == data, path
    print(f"{len(papers)} papers, {len(images)} figures, {len(qa)} questions, "
          f"{len(texts)} texts, 2 sheets, {len(files)} files verified in {PACKAGE.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", action="store_true", help="rebuild the portable ZIP before checking it")
    parser.add_argument("--workbook",type=Path,default=BANK/"CT_VLM.xlsx",help="Check a separately built workbook")
    args = parser.parse_args()
    verify_two_sets(args.pack,args.workbook)
