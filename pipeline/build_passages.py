"""Compose traceable bilingual reading examples. Only the first 1,000 records are inputs."""
import re
from collections import Counter
from itertools import combinations
from pathlib import Path
from build import ROOT, BANK, lines, rd, rows

DIR = Path(__file__).with_name("passages")
FIELDS = ("shape", "location", "impact", "ambiguity", "physics", "parameter", "correction", "validation")
TECH = ("parameter1", "parameter2", "param01", "param02", "param03", "reduction1", "reduction2")
BASES = ("visibility", "visibility", "visibility", "example", "mechanism", "conditions",
         "reduction1", "reduction2")
KIND = {"lesson": "知识短文", "context": "参数与校正", "finding": "观察笔记", "contrast": "情境对照",
        "joint": "并存表现", "distinction": "跨类辨析"}
DIMS = dict(zip(FIELDS, "形态 部位 影响 证据边界 物理机制 参数 校正 验证".split()))
DIMS.update(site="部位", evidence="证据", extent="可见性", post="前后对照", pattern="形态",
            mixed="共同观察", anchors="定位", check="复核", rationale="原理", limited="证据不足",
            counter="反例", transfer="跨部位", severity="局部影响", paired="独立情境")


def read_psv(name):
    return [x.split("|") for x in rd(DIR / (name + ".psv")).splitlines() if x]


def combine(*parts):
    return "".join(p[0] for p in parts), " ".join(p[1] for p in parts)


def body(item, field):
    return tuple(item[field + s].split("\n")[-1] for s in ("", "_en"))


def sentence(parts, first=True):
    zh, en = parts
    if first:
        return zh.split("。")[0] + "。", en.split(". ")[0].rstrip(".") + "."
    return zh.split("。", 1)[1], en.split(". ", 1)[1]


def scene(item):
    zh, en = body(item, "question")
    zh = zh.replace("较薄层而言，", "与薄层相比，").replace("对过扫描范围", "核对扫描范围后")
    if item.get("seed_id"):
        return sentence((zh, en))
    zh = re.split("最符合哪类 CT|怎样概括这里|应优先考虑哪种 CT|现有线索支持|如何判断这次处理|按描述顺序", zh)[0]
    en = re.split(" Which CT pattern| How would you classify| Which CT artifact| Does this support| How would you assess| Classify each CT", en)[0]
    return zh.replace("要判断算法的独立贡献。", ""), en.replace(" Assess the algorithm alone.", "")


def clean_answer(item):
    zh, en = body(item, "answer")
    zh = re.sub(r"^(不能确定|不能|会)。", "", zh)
    en = re.sub(r"^(Generally no|No|Yes)\. ", "", en)
    return zh, en


def load_notes():
    notes = {}
    for parts in read_psv("notes"):
        if len(parts) == 1:
            section = parts[0][1:-1]
            notes[section] = []
        else:
            assert len(parts) == 2
            notes[section].append(tuple(parts))
    assert len(notes) == 23 and all(len(v) == 8 for v in notes.values())
    return notes


def make(base):
    assert len(base) == 1000
    db = {x["id"]: x for x in base}
    notes = load_notes()
    topics = list(notes)
    assert topics == list(dict.fromkeys(x["topic_id"] for x in base))
    cue = {t: (z, e) for t, z, e in read_psv("cues")}
    impact = {t: [(a,b),(c,d)] for t,a,b,c,d in read_psv("impact")}
    local = {t: [(a,b),(c,d)] for t,a,b,c,d in read_psv("local")}
    leads = {t: fields for t, *fields in read_psv("context")}
    assert set(topics) == set(leads) == set(cue) == set(impact) == set(local)
    out = []
    counts = Counter()

    def record(t, tag):
        return db[t + "." + tag]

    def add(keys, kind, dim, content, refs, family, *, authored=(), archive=None):
        t = keys[0]
        main = record(t, "mechanism")
        counts[t, kind] += 1
        key = f"{t}.{kind}{counts[t,kind]:03}"
        zh, en = content
        assert zh.endswith("。") and en.endswith(".") and not re.search("[?？\n|]", zh+en), (key, content)
        ids = list(dict.fromkeys(r["id"] for r in refs))
        assert all(i in db for i in ids)
        src = {}
        for i in ids:
            for s in db[i]["sources"]:
                src.setdefault(s["url"], s)
        teaching = kind not in ("context", "lesson") or any(r["teaching_example"] for r in refs if kind == "context")
        origin = {"lesson": "authored_passage", "context": "qa_to_prose",
                  "finding": "scenario_note"}.get(kind, "composed_comparison")
        note = {"authored_passage":"项目新编的原理归纳与观察建议，非论文原句",
                "qa_to_prose":"据原问答补写主题，保留依据的证据范围",
                "scenario_note":"教学情境改写，未观察新图像",
                "composed_comparison":"组合教学材料，文献仅支持相关原理"}[origin]
        meta = dict(focus=dim, topics=keys, family=family, reference_ids=ids, authored_units=list(authored))
        if kind == "context":
            ref = refs[0]
            meta["basis"] = ref.get("correction_review", {}).get("basis",
                                 "inference" if teaching else "source_summary")
        else:
            meta["basis"] = "synthesis" if kind == "lesson" else "teaching"
        if archive:
            meta["archive_id"] = archive
        out.append(dict(id=key, topic_id=t, kind=kind, type=main["type"], type_en=main["type_en"],
            format="passage", text=main["type"]+"\n"+zh, text_en=main["type_en"]+"\n"+en,
            sources=list(src.values()), source_note=note+"。"+refs[0]["source_note"],
            teaching_example=teaching, reviewed=False, origin=origin, passage=meta))

    def unit(t, j):
        return t + "/" + FIELDS[j]

    def basis(t, j):
        return record(t, BASES[j])

    for t in topics:
        for j, note in enumerate(notes[t]):
            refs = [basis(t, j), record(t, "mechanism")]
            if j >= 4:
                refs += [record(t, "conditions"), record(t, "parameter1"), record(t, "parameter2")]
            if j >= 6:
                refs += [record(t, "reduction1"), record(t, "reduction2")]
            add([t], "lesson", FIELDS[j], note, refs, unit(t, j), authored=[unit(t, j)])
        for k, lead in zip(TECH, leads[t], strict=True):
            ref = record(t, k)
            title, title_en = lead.split("/")
            zh, en = clean_answer(ref)
            add([t], "context", "correction" if k.startswith("red") else "parameter",
                (title+"　"+zh, title_en+" — "+en), [ref], ref["id"])
        cases = [record(t, f"case{i:02}") for i in range(1,11)]
        sites, diffs, posts = [[record(t, f"{k}{i:02}") for i in range(1,4)] for k in ("site","diff","post")]
        verdict = {r["classification"]["verdict"]:r for r in diffs}
        yes, no, unsure = [verdict[k] for k in ("supported","unsupported","uncertain")]
        for j, r in enumerate(cases):
            # The first clause is an observation, never a synthetic image caption.
            a, ans = scene(r), body(r, "answer")
            units = []
            refs = [r]
            if j == 0:
                extra = sentence(notes[t][0], first=t in {"cupping","ring_multiple","contrast_streak"})
                units = [unit(t,0)]
                refs.append(basis(t,0))
            elif j in (1,2):
                extra = local[t][j-1]
                units = [t+f"/local{j}"]
                refs.append(record(t,"visibility"))
            elif j == 3:
                a = ("“"+a[0][:-1]+"”可表述为"+ans[0],
                     "The observation “"+a[1][:-1]+"” can be described more precisely. "+ans[1])
                extra = ()
            elif j in (4,5,6):
                extra = ans
            elif j == 7:
                extra = ("判断影响时可另行核对"+cue[t][0]+"。","For a separate assessment, check "+cue[t][1]+".")
                units = [t+"/cue"]
            else:
                extra = impact[t][j-8]
                units = [t+f"/impact{j-7}"]
            dim = "extent" if j>=7 else "evidence" if j>=5 else "pattern"
            add([t], "finding", dim, combine(a, extra) if extra else a, refs,
                r["seed_family"], authored=units)
        for r in sites+diffs+posts:
            dim = {"site":"site","diff":"evidence","post":"post"}[r["classification"]["focus"]]
            add([t], "finding", dim, combine(scene(r),body(r,"answer")), [r],r["id"])

        def contrast(dim, a, b, close, other=(), authored=()):
            first, second = scene(a), scene(b)
            zh, en = close
            # Independent scenarios; no before/after relationship is implied between them.
            paragraphs = ("甲例中，"+first[0]+"乙例中，"+second[0]+zh,
                          "First example. "+first[1]+" Second example. "+second[1]+" "+en)
            add([t],"contrast",dim,paragraphs,[a,b,*other],t+"/contrast/"+dim,authored=authored)

        for a,b,meaning in [
            (cases[0],no,"negative"),(cases[1],unsure,"uncertain"),(yes,cases[5],"negative"),
            (cases[2],cases[6],"uncertain"),(cases[5],unsure,"limited"),(no,cases[6],"limited"),
            (cases[4],cases[5],"negative"),(yes,unsure,"uncertain")]:
            if meaning == "limited":
                conclusion = ("甲例的线索不支持该表现。乙例仍缺少判定依据。","The first account argues against the pattern. The second remains inconclusive.")
            elif meaning == "negative":
                conclusion = ("甲例有支持线索，乙例缺少相应表现。","The first supports the pattern. The second lacks the corresponding feature.")
            else:
                conclusion = ("甲例的证据更充分。乙例尚不足以归类。","Evidence is stronger in the first example. The second remains unresolved.")
            why = sentence(body(b,"answer"),False)
            contrast("evidence",a,b,combine(conclusion,why))
        for j,(a,b) in enumerate(combinations(cases[7:10],2)):
            close = [("两例都可辨认该表现，乙例的局部影响更明显。","The pattern is apparent in both, with greater local interference in the second."),
                     notes[t][2],
                     ("两例均有局部干扰。乙例的影响范围或程度更大，比较只涉及所述目标。",
                      "Both show local interference. The second has greater extent or intensity for the stated target.")][j]
            contrast("severity",a,b,close, [basis(t,2)], [t+"/impact"] if j==1 else [])
        for a,b in combinations(posts,2):
            az,ae = body(a,"answer")
            bz,be = body(b,"answer")
            add([t],"contrast","post",
                ("第一组对照中，"+scene(a)[0]+az+"另一组对照中，"+scene(b)[0]+bz,
                 "One comparison. "+scene(a)[1]+" "+ae+" A separate comparison. "+scene(b)[1]+" "+be),
                [a,b],t+"/contrast/post")
        for a,b in combinations(sites,2):
            az, ae = sentence(body(a,"answer"),False)
            bz, be = sentence(body(b,"answer"),False)
            add([t], "contrast", "transfer",
                ("甲例中，"+scene(a)[0]+az+"乙例中，"+scene(b)[0]+bz,
                 "First example. "+scene(a)[1]+" "+ae+" Second example. "+scene(b)[1]+" "+be),
                [a,b],t+"/contrast/transfer")
    for r in base:
        if r.get("classification",{}).get("focus")=="mixed":
            keys = r["classification"]["topics"]
            names=[record(k,"mechanism") for k in keys]
            close=("按出现顺序可分别考虑"+"、".join(v["type"] for v in names)+"。",
                   "In order, these findings suggest " + ", then ".join(v["type_en"] for v in names)+".")
            add(keys,"joint","mixed",combine(scene(r),close),[r],r["id"])
    seeds={r["seed_id"]:r for r in base if "seed_id" in r}
    for r in lines(ROOT/"data/v2/ct_qc_bilingual.jsonl"):
        if r["kind"]!="mixed":
            continue
        t,u=r["positive_ids"]
        a,b=[seeds[k+"-obs"] for k in r["related_families"]]
        z,e=cue[t]
        y,f=cue[u]
        area = r["zh"].split("。")[0]
        area_en = r["en"].split(". ")[0]
        zh = area+"　"+scene(a)[0]+scene(b)[0]+"复核时分别关注"+z+"和"+y+"。"
        en = area_en+" — "+scene(a)[1]+" "+scene(b)[1]+" Check "+e+" and "+f+" separately."
        add([t,u],"joint","mixed",(zh,en),[a,b,record(t,"visibility"),record(u,"visibility")],
            r["family_id"],archive=r["id"],authored=[t+"/cue",u+"/cue"])
    for pair,z,e in read_psv("compare"):
        t,u=[topics[int(x)] for x in pair.split()]
        group="compare/"+t+"/"+u
        for j,dim in enumerate(("anchors","site","extent","limited","counter","rationale","check")):
            refs=[]
            units=[group]
            snippets=[]
            for key in (t,u):
                if dim in ("rationale","check"):
                    idx=4 if dim=="rationale" else 7
                    units.append(unit(key,idx))
                    refs.append(basis(key,idx))
                    snippets.append(notes[key][idx])
                else:
                    n=topics.index(t)+topics.index(u)
                    suffix=["case%02d"%(1+n%5),"site%02d"%(1+n%3),"case%02d"%(8+n%3),
                            "case07","case06"][j]
                    q=record(key,suffix)
                    if dim in ("limited","counter") and n%2:
                        v="uncertain" if dim=="limited" else "unsupported"
                        q=next(x for x in base if x["topic_id"]==key and x.get("classification",{}).get("verdict")==v)
                    refs.append(q)
                    snippets.append(scene(q))
            (aa,ab),(ba,bb)=snippets
            if dim in ("limited","counter"):
                prefix=("两项独立观察均缺乏足够信息。" if dim=="limited" else "两项独立观察均不支持各自的候选表现。")
                intro=("Both independent examples are inconclusive. " if dim=="limited" else
                       "Both independent observations argue against their respective candidate patterns. ")
            elif j<3:
                prefix,intro="分别看两个独立情境。","Consider two separate examples. "
            else:
                prefix=intro=""
            zh = z+prefix+record(t,"mechanism")["type"]+"方面，"+aa+record(u,"mechanism")["type"]+"方面，"+ba
            en = e+" "+intro+record(t,"mechanism")["type_en"]+" — "+ab+" "+record(u,"mechanism")["type_en"]+" — "+bb
            add([t,u],"distinction",dim,(zh,en),refs,group,authored=units)
    assert len(out)==2000
    return out


if __name__ == "__main__":
    path = BANK / "text.jsonl"
    existing = lines(path)
    originals = [x for x in existing if "passage" not in x]
    new = make(originals)
    for field in ["id","text","text_en"]:
        vals = Counter(t[field] for t in originals+new)
        assert len(vals)==3000, (field,[x for x, count in vals.items() if count>1][:2])
    rows(path, originals + new)
    print(Counter(r["kind"] for r in new))
