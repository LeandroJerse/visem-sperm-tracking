"""Reject tampered reviews and protect uncertain human labels."""
import unittest
from copy import deepcopy
import numpy as np
from scripts.hibridos.importar_revisao_blobs import validate_review, attach_review
from scripts.hibridos import treino_blobs_recuperacao as training


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.image=np.zeros((80,80,3),np.uint8);self.annotations=np.array([[0,65,65,5,5]],float)
        self.record={'split':'train','group':'11','frame':0,'boxes':np.array([[1,1,5,5],[20,20,5,5]],float),'labels':np.array([-1,-1])}
        self.original={'records':[{'id':f'n{i}','participant':'11','frame':0,'box':box.tolist(),'decision':'pending','image_sha256':training.array_hash(self.image,np.uint8),'annotation_sha256':training.array_hash(self.annotations,np.float64)} for i,box in enumerate(self.record['boxes'])]}
        self.submitted=deepcopy(self.original);self.submitted['reviewer']='test'
        self.submitted['records'][0]['decision']='negative';self.submitted['records'][1]['decision']='possible_individual'

    def test_only_confirmed_negative_attached(self):
        data=validate_review(self.original,self.submitted)
        record=attach_review(self.record,self.image,self.annotations,data)
        self.assertEqual(record['reviewed_negative_mask'].tolist(),[True,False])

    def test_tampering_rejected(self):
        self.submitted['records'][0]['box'][0]=3
        with self.assertRaises(ValueError):validate_review(self.original,self.submitted)

    def test_duplicate_rejected(self):
        self.submitted['records'][1]=deepcopy(self.submitted['records'][0])
        with self.assertRaises(ValueError):validate_review(self.original,self.submitted)

    def test_external_and_changed_pixels_rejected(self):
        self.record['split']='validation'
        with self.assertRaises(ValueError):attach_review(self.record,self.image,self.annotations,self.submitted)
        self.record['split']='train';self.image[0,0]=1
        with self.assertRaises(ValueError):attach_review(self.record,self.image,self.annotations,self.submitted)
