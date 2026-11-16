"""Recovery must preserve legacy proposals and find both polarities."""
import unittest
import cv2
import numpy as np
from algoritmos.hibridos import limiarizacao, blobs, watershed
from algoritmos.hibridos.proposals import overlap


class RecoveryTests(unittest.TestCase):
    def test_both_polarities_and_legacy_preservation(self):
        image = np.full((100, 140), 128, np.uint8)
        cv2.circle(image, (35, 50), 8, 35, -1)
        cv2.circle(image, (100, 50), 8, 220, -1)
        targets = np.array([[27, 42, 17, 17], [92, 42, 17, 17]])
        for module in (limiarizacao, blobs, watershed):
            config = {'family': module.FAMILY, 'method': 'otsu', 'margin': 0}
            if module is blobs:
                config['method'] = 'log'
            baseline = module.generate_candidates(image, config)
            result = module.generate_candidates(image, {**config, 'recovery': 'local_geometry'})
            with self.subTest(family=module.FAMILY):
                self.assertTrue((overlap(result, targets).max(axis=0) >= .5).all())
                self.assertTrue(all(any(np.array_equal(b, r) for r in result) for b in baseline))
                self.assertTrue((result[:, :2] >= 0).all())
                self.assertTrue((result[:, :2] + result[:, 2:] <= [140, 100]).all())

    def test_invalid_recovery_rejected(self):
        for module in (limiarizacao, blobs, watershed):
            with self.assertRaises(ValueError):
                module.generate_candidates(np.zeros((20,20),np.uint8),
                                           {'family':module.FAMILY,'recovery':'invalid'})

    def test_uniform_images_remain_empty(self):
        for module in (limiarizacao, blobs, watershed):
            self.assertEqual(module.generate_candidates(np.full((50,50),128,np.uint8),
                {'family':module.FAMILY,'recovery':'local_geometry'}).shape,(0,4))


if __name__ == '__main__':
    unittest.main()
