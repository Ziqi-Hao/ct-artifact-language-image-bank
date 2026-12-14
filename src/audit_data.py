"""Local aggregate CT audit. Never emit filenames, patient or series identifiers."""
import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".audit-deps"))
import numpy as np
import pydicom
from PIL import Image

FIELDS = ("artifact", "severity", "snr_1", "snr_2", "snr_3",
          "snr_acceptable", "contrast_acceptable")
FORMATS = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG", ".npy": "NPY",
           ".dcm": "DICOM", ".dicom": "DICOM", ".ima": "DICOM"}


def inventory(root):
    counts = Counter()
    for p in root.rglob("*"):
        rel = p.relative_to(root)
        if rel.parts[0].startswith("phase") and p.is_file():
            counts[p.suffix.lower()] += 1
    return {k: counts[k] for k in [".png", ".raw", ".pkl", ".csv", ".dcm", ".npy"]}


def read_slice(path, kind, npy_hu):
    ds = {}
    hu = False
    if kind == "DICOM":
        ds = pydicom.dcmread(path, force=True)
        if ds.get("Modality") != "CT":
            raise ValueError("unsupported_modality")
        a = ds.pixel_array
        if ("RescaleSlope" in ds and "RescaleIntercept" in ds
                and ds.get("RescaleType", "HU") == "HU"
                and "LOCALIZER" not in ds.get("ImageType", [])):
            padding = ds.get("PixelPaddingValue")
            if padding is not None:
                lo, hi = sorted([padding, ds.get("PixelPaddingRangeLimit", padding)])
                a = np.ma.masked_inside(a, lo, hi)
            a = a.astype(np.float64) * float(ds.RescaleSlope) + float(ds.RescaleIntercept)
            hu = True
    elif kind == "NPY":
        a = np.load(path, allow_pickle=False)
        hu = npy_hu
    else:
        with Image.open(path) as im:
            if im.mode != "L":
                raise ValueError("not_gray8")
            a = np.asarray(im)
    if a.ndim != 2 or a.dtype.kind not in "iuf" or not np.ma.count(a):
        raise ValueError("invalid_2d")
    if not np.isfinite(a).all():
        raise ValueError("nonfinite")
    return ds, (float(a.min()), float(a.max())), hu


def audit(raw, labels=None, npy_hu=False):
    labels = labels or raw / "labels.csv"
    rows = {}
    if labels.is_file():
        with labels.open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                key = Path(row["path"]).as_posix()
                if key in rows:
                    raise ValueError("Duplicate annotation path")
                rows[key] = {k: (v or "").strip() for k, v in row.items() if k}
    formats, errors, ranges, coverage = Counter(), Counter(), {}, Counter()
    hist = {name: Counter() for name in FIELDS}
    patients, series, partitions = set(), defaultdict(list), defaultdict(set)
    owners = defaultdict(set)
    for p in raw.rglob("*"):
        if not p.is_file() or p.is_symlink():
            continue
        kind = FORMATS.get(p.suffix.lower())
        if not kind:
            with p.open("rb") as f:
                f.seek(128)
                if f.read(4) != b"DICM" and p.suffix:
                    continue
            kind = "DICOM"
        formats[kind] += 1
        try:
            ds, bounds, hu = read_slice(p, kind, npy_hu)
        except Exception as exc:
            errors[type(exc).__name__] += 1
            continue
        key = "HU" if hu else kind + "_stored"
        low, high = ranges.get(key, bounds)
        ranges[key] = [min(low, bounds[0]), max(high, bounds[1])]
        row = rows.pop(p.relative_to(raw).as_posix(), {})
        coverage["readable"] += 1
        coverage["with_label_row"] += bool(row)
        coverage["with_HU"] += hu
        for field in FIELDS:
            hist[field][row.get(field) or "<missing>"] += 1
        ids = []
        for col, tag in (("patient_id", "PatientID"), ("series_id", "SeriesInstanceUID")):
            val = str(ds.get(tag) or "").strip()
            given = row.get(col)
            if val and given and val != given:
                errors["id_conflict"] += 1
            ident = val or given
            ids.append(ident)
            if ident:
                coverage[col] += 1
                if row.get("split"):
                    partitions[col, ident].add(row["split"].lower())
        patient, sid = ids
        if patient:
            patients.add(patient)
        if sid:
            if patient:
                owners[sid].add(patient)
            series[sid].append(ds.get("InstanceNumber", row.get("instance_number")))
    gaps = unknown = 0
    for nums in series.values():
        try:
            indices = sorted(map(int, nums))
        except (TypeError, ValueError):
            unknown += 1
            continue
        gaps += any(b - a != 1 for a, b in zip(indices, indices[1:]))
    n = coverage["readable"]
    return dict(raw_exists=raw.is_dir(), labels_exist=labels.is_file(), formats=formats,
                readable_slices=n, coverage=coverage, ranges=ranges, errors=errors,
                distributions=hist if n else None, unmatched_label_rows=len(rows),
                unique_patients=len(patients), unique_series=len(series),
                series_multiple_patients=sum(len(v)>1 for v in owners.values()),
                series_missing_order=unknown, series_gap_or_duplicate=gaps,
                series_size_histogram=Counter(map(len, series.values())),
                cross_split_groups={col: sum(k==col and len(v)>1 for (k,_),v in partitions.items())
                                    for col in ("patient_id","series_id")} if partitions else None,
                complete_group_key=next((c for c in ("patient_id","series_id")
                                         if n and coverage[c]==n), None))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=ROOT / "data/raw")
    parser.add_argument("--labels", type=Path)
    parser.add_argument("--npy-hu", action="store_true")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = audit(args.raw, args.labels, args.npy_hu)
    result["historical_excluded"] = inventory(ROOT)
    result["corpus_present"] = (ROOT / "data/ct_artifacts_vlm_corpus.jsonl").is_file()
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    print(payload)
    if args.out:
        args.out.parent.mkdir(exist_ok=True, parents=True)
        args.out.write_text(payload + "\n", encoding="utf8")
