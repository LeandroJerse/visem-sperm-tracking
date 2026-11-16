import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import numpy as np
from scripts.temporais.cache_imagens import prepared_image
from algoritmos.temporal.agregacao import aggregate

class CacheTests(unittest.TestCase):
    def test_lossless_identity_and_invalidation(self):
        Path('tmp').mkdir(exist_ok=True)
        frames=[np.full((20,20,3),v,np.uint8) for v in (10,20,90)];cfg=dict(k=3,method='mean',family='blobs')
        with TemporaryDirectory(dir='tmp') as directory:
            first,meta=prepared_image(frames,1,cfg,{'video':'abc'},directory)
            np.testing.assert_array_equal(first,aggregate(frames,1,cfg)[0]);self.assertFalse(meta['cache_hit'])
            with patch('scripts.temporais.cache_imagens.aggregate',side_effect=AssertionError('must reuse')):
                second,again=prepared_image(frames,1,{**cfg,'family':'watershed'},{'video':'abc'},directory)
            self.assertTrue(again['cache_hit']);np.testing.assert_array_equal(first,second)
            _,changed=prepared_image(frames,1,cfg,{'video':'different'},directory);self.assertNotEqual(meta['key'],changed['key'])
            frames[0][0,0]=15
            _,changed=prepared_image(frames,1,cfg,{'video':'abc'},directory);self.assertNotEqual(meta['key'],changed['key'])

if __name__=='__main__':unittest.main()
