"""Phase 4: anchor x support ablation of the legacy metal group (diagnostic only).

Does not modify embedding.py / embedding_v2.py. See EXPERIMENT_PLAN.md (written before running).
"""
import csv, hashlib, json, platform, sys, time
from pathlib import Path
import numpy as np
import scipy
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parent
WORK = ROOT.parent
sys.path.insert(0, str(WORK / 'ct_artifact'))
sys.path.insert(0, str(WORK / 'phase2_fixed_implant_2026-12-08'))
import embedding as v1
import embedding_v2 as v2
import run_experiment as old

METAL = v2.NAMES[9:12]
ANCHORS = ['auto', 'frozen', 'official']
SUPPORTS = ['adaptive', 'frozen']
ARMS = [(a, s) for a in ANCHORS for s in SUPPORTS] + [('official_dilate1px', 'adaptive'), ('official_erode1px', 'adaptive')]
PHASE3_V2_SHA = json.loads((WORK / 'phase3_model_review_2026-12-08/VALIDATION.json').read_text(encoding='utf-8-sig'))['model_sha256']


def support_of(image, sp):
    tissue = (image > -200) & (image < 250)
    return ndi.distance_transform_edt(np.pad(tissue, 1), sampling=sp)[1:-1, 1:-1] > 2


def metal_group(image, sp, anchors, support):
    """Exact copy of the V2 legacy metal computation with injectable anchors/support."""
    area = float(sp.prod()); center = (np.array(image.shape) - 1) / 2
    if support.sum() * area < 600:
        raise ValueError('insufficient_soft_tissue')
    smooth = ndi.gaussian_filter(image.clip(-200, 250), .75 / sp)
    def blur(arr): return ndi.gaussian_filter(arr, 3 / sp)[support]
    band = (smooth[support] - blur(smooth * support) / blur(support.astype(float))).clip(-100, 100)
    bg = 1.4826 * np.median(abs(band - np.median(band)))
    y, x = (np.nonzero(support) - center[:, None]) * sp[:, None]
    my, mx = (np.nonzero(anchors) - center[:, None]) * sp[:, None]
    anchored = []
    for theta in np.deg2rad(np.arange(0, 180, 2)):
        d = np.rint(x * np.cos(theta) + y * np.sin(theta)).astype(int)
        contrast = v1._contrasts(d - d.min(), band, 32 / area)
        if mx.size:
            index = np.unique(np.rint(mx * np.cos(theta) + my * np.sin(theta)).astype(int)) - d.min() - 2
            index = index[(index >= 0) & (index < len(contrast))]
            anchored.extend(contrast[index].tolist())
    if np.isfinite(anchored).sum() < 3:
        raise ValueError('insufficient_dense_anchored_tracks')
    return v1._summary(np.array(anchored), bg), float(bg)


def ladder(A, B, m, sp, variant):
    distance = ndi.distance_transform_edt(~m, sampling=sp); t = np.clip(distance / 2, 0, 1); smooth = t * t * (3 - 2 * t)
    images = []
    for alpha in old.ALPHAS:
        beta = alpha if variant == 'hard' else 1 - (1 - alpha) * smooth
        image = B + beta * (A - B); image[m] = A[m]
        if alpha == 1: image = A.copy()
        images.append(image)
    return images


def trend(values):
    if any(v is None for v in values): return dict(complete=False, up=False, monotone=False, adjacent_down=None)
    x = np.array(values); tol = max(1e-8, 1e-6 * np.max(abs(x))); d = np.diff(x)
    return dict(complete=True, up=bool(x[-1] > x[0] + tol), monotone=bool(np.all(d >= -tol)), adjacent_down=int(np.sum(d < -tol)))


def main():
    t0 = time.time()
    assert old.sha(WORK / 'ct_artifact/embedding_v2.py') == PHASE3_V2_SHA, 'V2 source changed since phase 3'
    _, b, a, s, p = old.init()  # asserts frozen V1 hashes and input hashes
    phase3 = {(r['variant'], r['case'], float(r['alpha'])): r for r in
              csv.DictReader((WORK / 'phase3_model_review_2026-12-08/default_v2_per_image.csv').open(encoding='utf-8-sig'))}
    rows, checks = [], dict(auto_adaptive_matches_phase3=0, official_matches_v2_external=0, core_invariance=0, erosion_emptied=[])
    for variant in ['hard', 'feather2mm']:
        for i, k in enumerate(old.CASES):
            A = a[k].astype(float); B = b[k].astype(float); M = s[k]['metal']; sp = np.array([old.FOV[i] / 512] * 2)
            cluster = hashlib.sha256(b[k].tobytes()).hexdigest()
            images = ladder(A, B, M, sp, variant)
            anchors0 = images[0] > 2000; support0 = support_of(images[0], sp)
            eroded = ndi.binary_erosion(M)
            if not eroded.any(): eroded = M; checks['erosion_emptied'].append(k)
            fixed_anchor = dict(frozen=anchors0, official=M, official_dilate1px=ndi.binary_dilation(M), official_erode1px=eroded)
            for alpha, image in zip(old.ALPHAS, images):
                sup_now = support_of(image, sp)
                base = dict(variant=variant, case=k, cluster=cluster, alpha=alpha,
                            anchors_in_mask=int(np.sum((image > 2000) & M)), anchors_outside_mask=int(np.sum((image > 2000) & ~M)),
                            support_adaptive_mm2=float(sup_now.sum() * sp.prod()), support_frozen_mm2=float(support0.sum() * sp.prod()))
                for anchor_name, support_name in ARMS:
                    anchors = image > 2000 if anchor_name == 'auto' else fixed_anchor[anchor_name]
                    support = sup_now if support_name == 'adaptive' else support0
                    row = dict(base, anchor=anchor_name, support=support_name, status='ok', reason='', band_bg_mad=None)
                    try:
                        vals, bg = metal_group(image, sp, anchors, support)
                        row.update(zip(METAL, map(float, vals))); row['band_bg_mad'] = bg
                    except ValueError as exc:
                        row.update(status='unavailable', reason=str(exc)); row.update({n: None for n in METAL}); vals = None
                    # Gate 1: default path reproduced exactly.
                    if (anchor_name, support_name) == ('auto', 'adaptive'):
                        ref = phase3[(variant, k, alpha)]
                        for n in METAL:
                            assert (ref[n] in ('', None)) == (row[n] is None), (k, alpha, n)
                            if row[n] is not None: assert np.isclose(row[n], float(ref[n]), rtol=1e-10, atol=1e-10), (k, alpha, n)
                        checks['auto_adaptive_matches_phase3'] += 1
                    # Gate 2: official-mask arm equals the public external-mask interface.
                    if (anchor_name, support_name) == ('official', 'adaptive'):
                        e = v2.encode(image, sp, protocol='AAPM-development', metal_mask=M.copy())
                        assert bool(e.valid[3]) == (vals is not None), (k, alpha)
                        if vals is not None: assert np.allclose(e.values[9:12], vals, rtol=1e-10, atol=1e-10), (k, alpha)
                        checks['official_matches_v2_external'] += 1
                    rows.append(row)
                # Gate 4: core intensity changes that keep the >2000 HU anchor set leave the group unchanged.
                if variant == 'hard' and alpha == 1:
                    boosted = image.copy(); core = M & (image > 2000); boosted[core] *= 1.5
                    assert np.array_equal(boosted > 2000, image > 2000)
                    try: r1 = metal_group(image, sp, image > 2000, support_of(image, sp))[0]
                    except ValueError: r1 = None
                    try: r2 = metal_group(boosted, sp, boosted > 2000, support_of(boosted, sp))[0]
                    except ValueError: r2 = None
                    assert (r1 is None and r2 is None) or np.array_equal(r1, r2), k
                    checks['core_invariance'] += 1
            print(variant, k, f'{time.time() - t0:.0f}s', flush=True)
    with (ROOT / 'per_image.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

    trends, summary = [], []
    clusters = sorted({r['cluster'] for r in rows})
    rng = np.random.default_rng(20261209)
    boot_idx = rng.integers(0, len(clusters), (2000, len(clusters)))
    for variant in ['hard', 'feather2mm']:
        for anchor_name, support_name in ARMS:
            for name in METAL:
                sub = []
                for k in old.CASES:
                    vals = [r[name] for r in rows if (r['variant'], r['case'], r['anchor'], r['support']) == (variant, k, anchor_name, support_name)]
                    cl = next(r['cluster'] for r in rows if r['case'] == k)
                    tr = dict(variant=variant, anchor=anchor_name, support=support_name, feature=name, case=k, cluster=cl, **trend(vals))
                    trends.append(tr); sub.append(tr)
                entry = dict(variant=variant, anchor=anchor_name, support=support_name, feature=name, n_scenes=29,
                             complete=sum(t['complete'] for t in sub), endpoint_up=sum(t['up'] for t in sub), nondecreasing=sum(t['monotone'] for t in sub))
                for metric in ['up', 'monotone']:
                    per = np.array([np.mean([t[metric] for t in sub if t['cluster'] == c]) for c in clusters])
                    entry[metric + '_cluster_mean'] = float(per.mean())
                    entry[metric + '_cluster_ci95'] = np.quantile(per[boot_idx].mean(axis=1), [.025, .975]).tolist()
                summary.append(entry)
    with (ROOT / 'trends.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(trends[0])); w.writeheader(); w.writerows(trends)
    checks.update(n_images=len({(r['variant'], r['case'], r['alpha']) for r in rows}), n_rows=len(rows), n_clusters=len(clusters),
                  python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                  v1_sha256=old.sha(WORK / 'ct_artifact/embedding.py'), v2_sha256=old.sha(WORK / 'ct_artifact/embedding_v2.py'),
                  script_sha256=old.sha(Path(__file__)), plan_sha256=old.sha(ROOT / 'EXPERIMENT_PLAN.md'), runtime_s=round(time.time() - t0))
    old.dump(ROOT / 'validation.json', checks)
    old.dump(ROOT / 'summary.json', summary)
    for e in summary:
        if e['feature'] == 'metal_line_peak':
            print(e['variant'], e['anchor'], e['support'], 'complete', e['complete'], 'up', e['endpoint_up'], 'nondecr', e['nondecreasing'])


if __name__ == '__main__':
    main()
