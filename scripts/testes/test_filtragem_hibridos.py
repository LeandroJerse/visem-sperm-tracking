"""Filtering must preserve original proposals and use image-only evidence."""
import unittest
import numpy as np
from algoritmos.hibridos import limiarizacao, blobs, watershed
from algoritmos.hibridos.filtragem import filter_candidates, contrast_scores
from scripts.hibridos.avaliar_filtragem import choose_training


class FilteringTests(unittest.TestCase):
    def test_integral_contrast_matches_direct_measurement(self):
        image=np.arange(100,dtype=np.uint8).reshape(10,10)
        score=contrast_scores(image,np.array([[2,3,4,5]],float))[0]
        self.assertAlmostEqual(score,float(image[3:8,2:6].std()/255),places=12)

    def test_training_choice_rejects_validation_and_any_lost_individual(self):
        def row(profile,boxes,iou):
            return {'profile':profile,'split':'train','candidates':boxes,
                    'generation_seconds':0.,'filter_seconds':0.,
                    'annotations':[{'class':2,'iou':iou,'raw_iou':.8}]}
        rows=[row('raw',100,.8),row('dedup95',70,.8),row('contrast04',5,.49)]
        self.assertEqual(choose_training(rows),'dedup95')
        rows[0]['split']='validation'
        with self.assertRaises(ValueError):
            choose_training(rows)

    def test_baseline_survives_even_when_low_contrast(self):
        image = np.full((60,60),128,np.uint8)
        original = np.array([[1,1,3,3],[10,10,15,15]],float)
        extra = np.array([[30,30,12,12]],float)
        result = filter_candidates(image,np.vstack((original,extra)),original,
                                   {'min_contrast':.02,'min_side':6,'max_aspect':3,'iou':.85})
        np.testing.assert_array_equal(result,original)

    def test_duplicates_removed_but_distinct_targets_retained(self):
        image = np.full((80,80),128,np.uint8)
        image[15:25,15:25]=40; image[50:60,50:60]=230
        boxes = np.array([[10,10,20,20],[10,10,20,20],[45,45,20,20]],float)
        result = filter_candidates(image,boxes,np.empty((0,4)),{'iou':.85})
        self.assertEqual(len(result),2)
        self.assertTrue(any(np.array_equal(r,boxes[0]) for r in result))
        self.assertTrue(any(np.array_equal(r,boxes[2]) for r in result))

    def test_rejects_invalid_parameters(self):
        for config in ({'iou':-1},{'min_contrast':float('nan')},{'min_side':-2},{'unknown':1}):
            with self.assertRaises(ValueError):
                filter_candidates(np.zeros((10,10),np.uint8),np.empty((0,4)),np.empty((0,4)),config)

    def test_public_entrypoints_apply_filter(self):
        image=np.full((80,80),128,np.uint8)
        image[30:46,30:46]=30
        for module in (limiarizacao,blobs,watershed):
            config={'family':module.FAMILY,'recovery':'local_geometry'}
            original=module.generate_candidates(image,{**config,'recovery':'none'})
            filtered=module.generate_candidates(image,{**config,'recovery_filter':{'min_contrast':1.}})
            np.testing.assert_array_equal(filtered,original)


if __name__=='__main__':
    unittest.main()
