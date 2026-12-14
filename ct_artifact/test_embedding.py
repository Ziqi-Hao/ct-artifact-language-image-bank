import unittest

import numpy as np
import pydicom
from pydicom.data import get_testdata_file

from benchmark import auc, phantom
from embedding import NAMES, calibrate, embed, encode, read_ct, retrieve, scores


class EmbeddingTests(unittest.TestCase):
    def test_dicom_hu(self):
        path = get_testdata_file("CT_small.dcm", download=False)
        ds = pydicom.dcmread(path)
        image, spacing = read_ct(path)
        np.testing.assert_allclose(image, ds.pixel_array.astype(float) * ds.RescaleSlope
                                   + ds.RescaleIntercept)
        v = encode(image, spacing)
        self.assertEqual(len(v), len(NAMES))
        self.assertTrue(np.isfinite(v).all())

    def test_invalid_inputs(self):
        for image in [np.zeros((2, 100, 100)), np.full((80, 80), -1000),
                      np.full((80, 80), np.nan)]:
            with self.assertRaises(ValueError):
                encode(image, (1, 1))
        with self.assertRaises(ValueError):
            encode(np.zeros((80, 80)), (0, 1))

    def test_uniform_and_ring(self):
        y, x = np.mgrid[-50:51, -50:51]
        base = np.zeros_like(y)
        np.testing.assert_allclose(encode(base, (1, 1)), 0.)
        ring = 45 * (np.abs(np.hypot(y, x) - 26) < 1)
        self.assertGreater(encode(ring, (1, 1))[6], encode(ring, (1, 1), (40, 40))[6])

    def test_profiles_and_batch_independence(self):
        clean = np.zeros((10, len(NAMES)))
        dense = np.ones_like(clean)
        with self.assertRaises(ValueError):
            embed(dense[0], calibrate(clean))
        ref = calibrate(np.vstack((clean, dense)))
        query = dense[0] * 2
        z = embed(query, ref)
        np.testing.assert_allclose(z, embed([query, clean[0]], ref)[0])
        np.testing.assert_allclose(scores(embed(dense[0], ref)), np.zeros(5))
        self.assertTrue((scores(z) > 0).all())

    def test_simulator(self):
        base, noise, streak, ring, metal, motion, control = list(phantom(100))
        self.assertGreater(noise[0], base[0])
        self.assertGreater(motion[13], base[13])
        self.assertEqual(base[9], 0)
        self.assertGreater(control[9], 0)
        self.assertGreater(metal[9], 0)

    def test_retrieval_and_auc(self):
        g = np.eye(len(NAMES))
        idx, sim = retrieve(3*g[2], g, k=1)
        self.assertEqual(idx[0], 2)
        self.assertAlmostEqual(sim[0], 1.)
        self.assertEqual(auc([1, 1], [1, 1]), .5)
        self.assertEqual(auc([2], [0, 1]), 1.)


if __name__ == "__main__":
    unittest.main()
