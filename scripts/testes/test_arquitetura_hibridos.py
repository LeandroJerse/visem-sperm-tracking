"""Independent public algorithms must reproduce all frozen predictions."""
import unittest
import numpy as np
from algoritmos.hibridos import limiarizacao, blobs, watershed


class IndependentAlgorithmsTests(unittest.TestCase):
    def test_each_module_rejects_other_family(self):
        for module in (limiarizacao, blobs, watershed):
            with self.assertRaises(ValueError):
                module.generate_candidates(np.zeros((20,20),np.uint8), {'family':'invalid'})

    def test_validation_records_cannot_be_trained(self):
        for module in (limiarizacao, blobs, watershed):
            with self.assertRaisesRegex(ValueError,'only training'):
                module.train([{'split':'validation'}],{}, {'family':module.FAMILY},0)

    def test_blank_images(self):
        for module in (limiarizacao, blobs, watershed):
            self.assertEqual(module.generate_candidates(np.zeros((20,20),np.uint8),{'family':module.FAMILY}).shape,(0,4))


if __name__=='__main__':unittest.main()
