import unittest

import numpy as np

from relicario.faces import ARCFACE, _nms, _similarity


class FaceMath(unittest.TestCase):
    def test_alignment_recovers_transform(self):
        ang, k, t = np.radians(20), 2.5, np.array([300.0, 120.0])
        a = k * np.array([[np.cos(ang), -np.sin(ang)], [np.sin(ang), np.cos(ang)]])
        kps = (ARCFACE - t) @ np.linalg.inv(a).T  # rosto girado, maior e deslocado na foto
        a2, t2 = _similarity(kps, ARCFACE)
        np.testing.assert_allclose(kps @ a2.T + t2, ARCFACE, atol=1e-3)

    def test_nms_drops_overlaps(self):
        boxes = np.array([[0, 0, 10, 10], [1, 1, 11, 11], [50, 50, 60, 60]], np.float32)
        self.assertEqual(sorted(_nms(boxes, np.array([0.9, 0.8, 0.7]))), [0, 2])


if __name__ == '__main__':
    unittest.main()
