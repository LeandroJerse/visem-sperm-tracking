import unittest
import numpy as np
import cv2
from algoritmos.classicos.pequenos import profiles, generate_proposals, recover_boxes, merge_proposals

class ProposalTests(unittest.TestCase):
    def test_profiles_and_uniform(self):
        for family in ('limiarizacao','blobs','watershed'):
            self.assertEqual(len(profiles(family)),6)
            for config in profiles(family):
                result=generate_proposals(np.zeros((40,40,3),np.uint8),family,config)
                self.assertEqual(result['boxes'].shape,(0,4))

    def test_small_points_and_border(self):
        image=np.zeros((64,64,3),np.uint8)
        for x,y in ((0,16),(20,30),(35,30)):cv2.circle(image,(x,y),2,(255,255,255),-1)
        for family in ('limiarizacao','blobs','watershed'):
            result=generate_proposals(image,family,profiles(family)[0])['boxes']
            self.assertGreaterEqual(len(result),2)
            self.assertTrue(np.all(result>=0))
            self.assertTrue(np.all(result[:,:2]+result[:,2:]<=64))

    def test_geometry_and_dedup(self):
        boxes=np.array([[0.,0,10,10],[5,5,4,4]])
        np.testing.assert_array_equal(recover_boxes(boxes,(20,20),1),boxes)
        smaller=recover_boxes(boxes,(20,20),.75)
        self.assertAlmostEqual(smaller[0,2],7.5)
        self.assertLess((smaller[0,2]*smaller[0,3])/100,1)
        merged=merge_proposals(boxes,boxes,2048)
        self.assertEqual(len(merged),2)
        with self.assertRaises(ValueError):merge_proposals(boxes,[],1)
        with self.assertRaises(ValueError):recover_boxes([[0,0,-1,2]],(20,20),1)

    def test_invalid_config(self):
        with self.assertRaises(ValueError):generate_proposals(np.zeros((20,20,3),np.uint8),'unknown',{})
        with self.assertRaises(ValueError):generate_proposals(np.zeros((20,20,3),np.uint8),'blobs',{'method':'bad'})

if __name__=='__main__':unittest.main()
