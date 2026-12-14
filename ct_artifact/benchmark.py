"""Parallel-beam simulation for feature sanity checks, not clinical validation."""
import argparse

import numpy as np
from scipy.ndimage import map_coordinates
from scipy.stats import rankdata
from skimage.transform import iradon

from embedding import GROUPS, calibrate, embed, encode, scores, retrieve


def phantom(seed, all_variants=True):
    """Analytical ellipse projections (HU above air times mm), 1 mm bins."""
    rng = np.random.default_rng(seed)
    n, views = 161, 240
    u = np.arange(n)[:, None] - n // 2
    theta = np.arange(views) * np.pi / views
    sino = np.zeros((n, views))

    def ellipse(x, y, a, b, tilt, density):
        width = np.hypot(a * np.cos(theta - tilt), b * np.sin(theta - tilt))
        d = (u - x * np.cos(theta) - y * np.sin(theta)) / width
        return density * (2 * a * b / width) * np.sqrt(np.maximum(0, 1 - d*d))

    sino += ellipse(*rng.uniform(-4, 4, 2), rng.uniform(61, 70), rng.uniform(51, 59),
            rng.uniform(-.3, .3), 1035)
    for _ in range(8):
        sino += ellipse(*rng.uniform(-26, 26, 2), *rng.uniform(4, 14, 2),
                rng.uniform(0, np.pi), rng.uniform(-85, 70))
    sino += ellipse(*rng.uniform(-16, 16, 2), 7, 5, 0, 850)
    sigma = rng.uniform(90, 175)
    sino += rng.normal(0, sigma, sino.shape)

    def recon(s):
        img = iradon(s, circle=True, filter_name="hann") - 1000
        return encode(img, (1, 1))

    yield recon(sino)
    angle = rng.uniform(0, np.pi)
    dx, dy = rng.uniform(18, 28) * np.array([np.cos(angle), np.sin(angle)])
    x, y = rng.uniform(-5, 5, 2)
    size = rng.uniform(3, 5)
    metal = (ellipse(x-dx, y-dy, size, size, 0, 3300)
             + ellipse(x+dx, y+dy, size, size, 0, 3300))
    implanted = sino + metal
    if not all_variants:
        yield recon(implanted)
        return
    # Isolated bad rays, one biased detector channel, extra projection noise.
    rays = np.zeros_like(sino)
    views_bad = rng.choice(views, 5, replace=False)
    rays[rng.integers(55, 106, 5), views_bad] = rng.uniform(3000, 15000, 5)
    channel = np.zeros_like(sino)
    channel[n // 2 + rng.integers(14, 42)] = rng.uniform(130, 800)
    extra = rng.normal(0, rng.uniform(100, 400), sino.shape)
    for delta in (extra, rays, channel):
        yield recon(sino + delta)
    # Nonlinear underestimation of large metal paths, not a spectral CT model.
    yield recon(implanted - rng.uniform(.08, .4) * metal**2 / metal.max())
    # One abrupt in-plane translation during a portion of the acquisition.
    shift = rng.uniform(1.5, 6.) * np.cos(theta - rng.uniform(0, 2*np.pi))
    shift[:rng.integers(60, 181)] = 0.
    row, col = np.indices(sino.shape)
    yield recon(map_coordinates(sino, [row - shift, col], order=1))
    yield recon(implanted)  # high-density control: identical objects, linear data


def auc(positive, negative):
    m = len(positive)
    ranks = rankdata(np.r_[positive, negative])
    return (ranks[:m].sum() - m * (m + 1) / 2) / (m * len(negative))


def evaluate(start, count):
    if start < 44 or count < 1:
        raise ValueError("Use seeds >=44 and a positive count")
    ref = calibrate([v for i in range(32) for v in phantom(i, False)])
    raw = np.array([list(phantom(i)) for i in range(start, start + count)])
    z = embed(raw, ref)
    evidence = scores(z)
    print("32 reference phantoms | %d test phantoms x 7 variants" % count)
    print("AUROC       vs clean   vs rest   paired increase")
    for i, name in enumerate(GROUPS):
        s = evidence[:, :, i]
        pos = s[:, i + 1]
        rest = np.delete(s, i + 1, axis=1).ravel()
        control = s[:, -1 if name == "metal" else 0]
        print(f"{name:9}   {auc(pos, control):.3f}      {auc(pos, rest):.3f}"
              f"     {(pos > control).sum()}/{count}")
    for name, s in [("max group", evidence.max(axis=2)), ("MAD only", raw[:, :, 0]),
                    ("matched MAD", z[:, :, 0]), ("raw max", raw.max(axis=2))]:
        print(f"Any vs clean ({name}) AUROC: {auc(s[:, 1:-1].ravel(), s[:, [0,-1]].ravel()):.3f}")
    # Separate reference, gallery and query anatomy. Labels never enter encoding.
    gallery = np.array([list(phantom(i))[1:-1] for i in range(32, 44)]).reshape(-1, 15)
    queries = raw[:, 1:-1].reshape(-1, 15)
    for name, q, g in [("raw", queries, gallery),
                       ("calibrated", embed(queries, ref), embed(gallery, ref))]:
        hits = sum(retrieve(row, g, k=1)[0][0] % 5 == i % 5 for i, row in enumerate(q))
        print(f"Same corruption cosine top-1 ({name}): {hits}/{len(q)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=int, default=2000)
    parser.add_argument("--count", type=int, default=40)
    args = parser.parse_args()
    evaluate(args.start, args.count)
