"""Build classification text priors for CT-QC, no medical images or training labels."""
import json
from pathlib import Path
import sys
import hashlib

# Proposed wording for observable morphology. Rewritten from the project prototypes.
# No per-image captions, target visibility, scoring, provenance or forced modality in labels.
MORPH = {
    "metal_star": ("明暗相间的线条从金属边缘向多个方向延伸，跨过组织边界。", "Alternating bright and dark rays extend from metal edges across tissue boundaries."),
    "metal_bridge": ("两处金属高密度影之间可见一条横跨软组织的暗带。", "A dark band spans soft tissue between two dense metallic objects."),
    "metal_dental": ("多处牙科高密度材料边缘发出交叉的明暗条纹。", "Intersecting bright and dark streaks extend from the margins of dense dental material."),
    "motion_double": ("相邻结构出现方向相近的错位次轮廓，边缘可伴拖尾。", "Adjacent structures show similarly displaced duplicate outlines, sometimes with trailing edges."),
    "bone_band": ("两处致密骨之间的软组织内出现较宽的低密度带，走向与两端骨质相连。", "A broad dark band traverses soft tissue between opposing dense bones."),
    "quantum_mottle": ("较均匀组织内可见细小随机明暗颗粒，缺少一致方向。", "Fine random intensity fluctuations in homogeneous tissue have no preferred direction."),
    "photon_starvation": ("跨过高衰减区域的明暗条带方向集中，带内可见粗糙的颗粒起伏。", "Coarse, grainy streaks concentrate along a high-attenuation path."),
    "edge_blur": ("多个细小结构的边界平滑展宽，相邻细节融合，缺少分离的次轮廓。", "Edges of small structures broaden smoothly and details merge without distinct duplicate outlines."),
    "aliasing": ("一组细密斜线从高对比边缘向视野外周扇形散开。", "Closely spaced fine oblique lines fan out from high-contrast edges toward the field periphery.")
}

def read(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line]

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def make(repo, dest):
    config = repo/'configs/artifact_23_to_8.json'
    vocab = repo/'data/ct_artifacts_vlm_corpus.jsonl'
    corpus = repo/'data/v2/ct_qc_bilingual.jsonl'
    cfg = json.loads(config.read_text(encoding="utf-8"))
    proto, text = read(vocab), read(corpus)
    if set(MORPH) != {p["id"] for p in proto if p["evidence"]=="axial"}:
        raise ValueError("Re-review the axial evidence list")
    groups, prompts = [], []
    for g, name in cfg["groups"].items():
        mapped = [p for p in proto if cfg["mapping"][p["id"]]==g]
        subset = [p for p in mapped if p["evidence"]=="axial"]
        groups.append(dict(group=g, name_zh=name, axial_ids=[p["id"] for p in subset],
                           other_evidence={p["id"]:p["evidence"] for p in mapped if p not in subset},
                           status="partial_or_full_text_coverage" if subset else "no_axial_prototype",
                           reviewed_image_count=None))
        for p in subset:
            k = p["id"]
            ids = [t["id"] for t in text if t["kind"]=="observation" and t["positive_ids"]==[k] and t["required_evidence"]==["axial"]]
            if len(ids)!=5:
                raise ValueError(k)
            for lang, desc in zip(["zh","en"],MORPH[k]):
                name_only = ("CT 图像中的"+p["name_zh"]+"。" if lang=="zh" else "A CT image with "+p["name_en"]+".")
                prompts.append(dict(group=g, fine_id=k, lang=lang, status="draft_class_prior_only",
                                    name_only=name_only, description=desc, name_plus_description=name_only+" "+desc,
                                    source_id=k, optional_observation_ids=ids))
    if len(prompts)!=18 or len(groups)!=8:
        raise ValueError("Check taxonomy")
    dest.mkdir(exist_ok=True, parents=True)
    for fn, rows in [("class_prompts.jsonl",prompts),("coverage.jsonl",groups)]:
        (dest/fn).write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in rows),encoding='utf-8',newline='\n')
    (dest/'inputs.sha256').write_text("".join(digest(p)+"  "+p.relative_to(repo).as_posix()+"\n" for p in (config,vocab,corpus)),encoding='utf-8',newline='\n')
    print(len(groups),"proposed groups,",sum(bool(x["axial_ids"]) for x in groups),"groups with axial text,",len(prompts)//2,"bilingual concepts.")
if __name__=="__main__":
    make(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).resolve().parent)
