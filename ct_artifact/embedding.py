"""Research-only, single-slice CT quality descriptors. All distances in mm."""
import argparse
import json

import numpy as np
from scipy import ndimage as ndi


GROUPS = ("noise", "streak", "ring", "metal", "motion")
NAMES = ("noise_mad", "noise_local_q25", "noise_local_q50",
         "line_peak", "line_top3", "line_prominence",
         "radial_peak", "radial_top3", "radial_prominence",
         "metal_line_peak", "metal_line_top3", "metal_line_prominence",
         "edge_wing_q75", "edge_wing_q90", "edge_echo_q90")
METAL = slice(9, 12)


def _contrasts(bins, values, minimum):
    # A ridge must differ from BOTH flanks. A soft-tissue step is not a ridge.
    n = np.bincount(bins)
    mu = np.bincount(bins, weights=values) / np.maximum(n, 1)
    mu[n < minimum] = np.nan
    left = mu[2:-2] - mu[:-4]
    right = mu[2:-2] - mu[4:]
    return np.maximum(np.minimum(left, right), np.minimum(-left, -right)).clip(0)


def _summary(contrast, background):
    valid = contrast[np.isfinite(contrast)]
    if valid.size < 3:
        raise ValueError("Insufficient support for geometric features")
    top = np.partition(valid, -3)[-3:]
    return [top.max(), top.mean(), top.max() / max(1., background)]


def _rings(x, y, residual, area):
    # Require a signed radial ridge across many directions. A structure in just
    # one quadrant should not dominate a full annulus's mean.
    r = np.rint(np.hypot(x, y)).astype(int)
    sectors = 12
    s = np.floor(np.arctan2(y, x) * sectors / (2*np.pi)).astype(int) % sectors
    bins = r * sectors + s
    def sums(weights=None):
        return np.bincount(bins, weights, minlength=(r.max()+1)*sectors).reshape(-1, sectors)
    count = sums()
    means = sums(residual) / np.maximum(count, 1)
    coverage = np.arange(len(count))[:, None] * np.pi / sectors
    means[count * area < np.maximum(1., coverage)] = np.nan
    ridge = means[2:-2] - .5 * (means[:-4] + means[4:])
    ridge = ridge[6:]  # ignore radii below 8 mm
    usable = np.isfinite(ridge).sum(axis=1) >= 8
    return np.abs(np.nanmedian(ridge[usable], axis=1))


def _motion(image, spacing):
    # Follow strong edges along their normals. Broad gradients and repeated
    # same-sign transitions are proxies for smear and ghost contours.
    smooth = ndi.gaussian_filter(image.clip(-1000, 1200), .65 / spacing)
    grad = np.array(np.gradient(smooth, *spacing))
    mag = np.hypot(*grad)
    pos = np.array(np.nonzero(mag > 120.))
    g = grad[:, pos[0], pos[1]]
    normal = g / mag[tuple(pos)]
    step = normal / spacing[:, None]
    inside = np.all((pos >= 5*abs(step)) &
                    (pos + 5*abs(step) <= np.array(image.shape)[:, None]-1), axis=0)
    pos, normal, step = pos[:, inside], normal[:, inside], step[:, inside]
    def profile(offset):
        loc = pos + offset * step
        return sum(v * ndi.map_coordinates(a, loc, order=1) for v, a in zip(normal, grad))
    peak = profile(0)
    keep = (peak >= profile(-1)) & (peak > profile(1))
    if keep.sum() < 25:
        return [0., 0., 0.]
    traces = np.array([[profile(sign*d)[keep] for d in (2, 3, 4, 5)] for sign in (-1, 1)])
    traces = np.clip(traces / peak[keep], -1., 1.)
    wing = np.abs(traces).mean(axis=1).max(axis=0)
    echo = traces[:, 1:].max(axis=(0, 1)).clip(0)
    return [*np.quantile(wing, [.75, .90]), np.quantile(echo, .90)]


def encode(hu, spacing, center=None):
    """Return 9 raw features. spacing=(row_mm, col_mm), center=(row,col) in pixels."""
    image = np.asarray(hu, dtype=float)
    spacing = np.asarray(spacing, dtype=float)
    if image.ndim != 2 or not image.size or not np.isfinite(image).all():
        raise ValueError("Supply one finite 2D HU slice")
    if spacing.shape != (2,) or not np.all((spacing >= .2) & (spacing <= 1.5)):
        raise ValueError("Expected two in-plane spacings in [0.2,1.5] mm")
    if center is None:
        center = (np.array(image.shape) - 1) / 2
    center = np.asarray(center, dtype=float)
    if center.shape != (2,) or not np.all((center >= 0) & (center < image.shape)):
        raise ValueError("Rotation center must lie inside the slice")

    # Avoid leaking air/bone edges into the residual via the smoothing kernel.
    tissue = (image > -200) & (image < 250)
    mask = ndi.distance_transform_edt(np.pad(tissue, 1), sampling=spacing)[1:-1, 1:-1] > 2
    if mask.sum() * spacing.prod() < 600:
        raise ValueError("Insufficient soft tissue for this encoder")
    smooth = ndi.gaussian_filter(image.clip(-200, 250), .75 / spacing)
    high = image - smooth
    high_roi = high[mask]
    mad = 1.4826 * np.median(np.abs(high_roi - np.median(high_roi)))
    size = 2 * np.rint(2 / spacing).astype(int) + 1
    local = np.sqrt(ndi.uniform_filter((high * mask)**2, size).clip(0))
    interior = ndi.uniform_filter(mask.astype(float), size) > .95
    if interior.sum() < 50:
        raise ValueError("Too few interior windows")
    noise = [mad, *np.quantile(local[interior], [.25, .50])]

    # Mask-normalized bandpass. Limit individual pixels' influence on long tracks.
    def blur(arr):
        return ndi.gaussian_filter(arr, 3. / spacing)[mask]
    band = smooth[mask] - blur(smooth * mask) / blur(mask.astype(float))
    band = band.clip(-100, 100)
    background = 1.4826 * np.median(np.abs(band - np.median(band)))
    y, x = (np.nonzero(mask) - center[:, None]) * spacing[:, None]
    area = spacing.prod()
    lines, anchored = [], []
    my, mx = (np.nonzero(image > 2000) - center[:, None]) * spacing[:, None]
    for angle in np.deg2rad(np.arange(0, 180, 2)):
        c, s = np.cos(angle), np.sin(angle)
        d = np.rint(x * c + y * s).astype(int)
        contrast = _contrasts(d - d.min(), band, 32 / area)
        lines.append(contrast)
        if mx.size:
            # Only score ridges on soft-tissue tracks crossing a dense object.
            index = np.unique(np.rint(mx * c + my * s).astype(int)) - d.min() - 2
            index = index[(index >= 0) & (index < len(contrast))]
            anchored.extend(contrast[index].tolist())
    streak = _summary(np.concatenate(lines), background)
    metal = _summary(np.array(anchored), background) if np.isfinite(anchored).sum() >= 3 else [0.]*3
    ring = _summary(_rings(x, y, high_roi, area), mad)
    return np.array(noise + streak + ring + metal + _motion(image, spacing))


def calibrate(clean):
    """Fit only on independent, protocol-matched, artifact-free references."""
    x = np.asarray(clean, dtype=float)
    if (x.ndim != 2 or x.shape[1] != len(NAMES) or len(x) < 10
            or not np.isfinite(x).all() or (x < 0).any()):
        raise ValueError("Need at least 10 finite nonnegative 15D references")
    anchored = x[:, METAL.start] > 0
    profiles = {}
    for dense in (False, True):
        group = np.log1p(x[anchored == dense])
        if len(group) >= 10:
            median = np.median(group, axis=0)
            scale = 1.4826 * np.median(np.abs(group - median), axis=0)
            profiles[dense] = (median, np.maximum(scale, .05))
    if not profiles:
        raise ValueError("Need >=10 references within at least one density group")
    return profiles


def embed(raw, reference):
    """Signed reference-relative embedding. No test-batch statistics."""
    raw = np.asarray(raw, dtype=float)
    if raw.shape[-1:] != (len(NAMES),) or not np.isfinite(raw).all() or (raw < 0).any():
        raise ValueError("Expected finite nonnegative 15D features")
    rows = raw.reshape(-1, len(NAMES))
    z = np.empty_like(rows)
    for dense in (False, True):
        selected = (rows[:, METAL.start] > 0) == dense
        if not selected.any():
            continue
        if dense not in reference:
            raise ValueError(f"Need >=10 matched references (dense anchor={dense})")
        median, scale = reference[dense]
        z[selected] = (np.log1p(rows[selected]) - median) / scale
    return z.reshape(raw.shape)


def scores(vector):
    """One-sided group evidence, not probabilities. Supports batches."""
    v = np.asarray(vector)
    return np.maximum(0., np.median(v.reshape(*v.shape[:-1], len(GROUPS), 3), axis=-1))


def retrieve(query, gallery, k=5):
    """Return gallery indices and cosine similarities for a single 15D vector."""
    q, g = np.asarray(query, dtype=float), np.asarray(gallery, dtype=float)
    if (q.shape != (len(NAMES),) or g.ndim != 2 or g.shape[1] != len(NAMES)
            or not 1 <= k <= len(g) or not np.isfinite(g).all() or not np.isfinite(q).all()):
        raise ValueError("Expected a finite vector and gallery with >= k entries")
    denom = np.linalg.norm(q) * np.linalg.norm(g, axis=1)
    if np.any(denom == 0):
        raise ValueError("Cosine is undefined for zero vectors")
    similarity = (g @ q) / denom
    idx = np.argsort(-similarity, kind="stable")[:k]
    return idx, similarity[idx]


def read_ct(path):
    """Conventional single-frame CT only. Do not apply a display window."""
    import pydicom
    from pydicom.uid import CTImageStorage
    ds = pydicom.dcmread(path)
    if (ds.Modality != "CT" or ds.SOPClassUID != CTImageStorage
            or int(ds.get("NumberOfFrames", 1)) != 1
            or "LOCALIZER" in ds.get("ImageType", [])
            or ds.get("RescaleType", "HU").strip().upper() != "HU"
            or "ModalityLUTSequence" in ds):
        raise ValueError("Expected single-frame conventional HU CT")
    stored = ds.pixel_array.astype(float)
    hu = stored * float(ds.RescaleSlope) + float(ds.RescaleIntercept)
    if "PixelPaddingValue" in ds:
        lo, hi = sorted([ds.PixelPaddingValue, ds.get("PixelPaddingRangeLimit", ds.PixelPaddingValue)])
        hu[(stored >= lo) & (stored <= hi)] = -1024
    return hu, tuple(map(float, ds.PixelSpacing))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dicom")
    parser.add_argument("--center", type=float, nargs=2, metavar=("ROW", "COL"))
    parser.add_argument("--reference", help="Independent clean raw feature matrix (.npy)")
    args = parser.parse_args()
    raw = encode(*read_ct(args.dicom), center=args.center)
    out = {"raw": dict(zip(NAMES, raw.tolist()))}
    if args.reference:
        z = embed(raw, calibrate(np.load(args.reference, allow_pickle=False)))
        out.update(embedding=z.tolist(), scores=dict(zip(GROUPS, scores(z).tolist())))
    print(json.dumps(out, indent=2, allow_nan=False))
