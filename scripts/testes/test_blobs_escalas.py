import unittest
import numpy as np
from algoritmos.hibridos import blobs_escalas as module
from scripts.hibridos import ciclo_blobs_escalas as runner

class GeneratorTests(unittest.TestCase):
 def config(self,**changes):return dict(family='blobs',backend='log',sigma_min=1.,sigma_max=8.,response=.04,polarity='bright',preprocess='none',scale=1.,margin=2.,max_candidates=192,**changes)
 def test_uniform_and_invalid(self):
  b,d=module.propose(np.full((64,64),100,np.uint8),self.config());self.assertEqual(b.shape,(0,4))
  c=self.config();c['sigma_min']=-1
  with self.assertRaises(ValueError):module.propose(np.zeros((64,64),np.uint8),c)
 def test_gaussians_polarity_and_bounds(self):
  y,x=np.mgrid[:64,:64];image=np.uint8(20+220*np.exp(-((x-32)**2+(y-32)**2)/8))
  for backend in ('log','dog','simpleblob'):
   c=self.config();c['backend']=backend;b,_=module.propose(image,c);self.assertGreater(len(b),0)
   self.assertTrue(np.all(b[:,:2]>=0));self.assertTrue(np.all(b[:,:2]+b[:,2:]<=64))
   self.assertLess(np.min(np.linalg.norm(b[:,:2]+b[:,2:]/2-[32,32],axis=1)),2)
  c=self.config();c['polarity']='dark';b,_=module.propose(255-image,c);self.assertGreater(len(b),0)
 def test_limit_and_geometry(self):
  y,x=np.mgrid[:64,:64];image=np.full((64,64),20.)
  for cy,cx in ((10,10),(32,32),(50,50)):image+=150*np.exp(-((x-cx)**2+(y-cy)**2)/8)
  image=np.uint8(image);c=self.config();c['max_candidates']=1;b,d=module.propose(image,c);self.assertEqual(len(b),1);self.assertGreaterEqual(len(d['unlimited_boxes']),3)
  c['margin']=4;expanded,_=module.propose(image,c);self.assertTrue(np.all(expanded[:,2:]>b[:,2:]))
 def test_logo_no_leakage(self):
  rows=[{'group':str(i),'split':'train'} for i in range(9)];folds=list(runner.logo(rows));self.assertEqual(len(folds),9)
  for train,valid in folds:self.assertFalse(set(train)&set(valid));self.assertEqual(len(valid),1)
  rows[0]['split']='validation'
  with self.assertRaises(ValueError):list(runner.logo(rows))
 def test_geometry_keeps_all_backends(self):
  initial=runner.candidates(0);rows=runner.candidates(1,initial[0],alternatives=initial)
  self.assertEqual(len(rows),27);self.assertEqual({r['config']['backend'] for r in rows},{'simpleblob','dog','log'})
  self.assertEqual({r['config']['margin'] for r in rows},{2.,6.,10.})
 def test_no_false_success(self):
  a={'f1':.7,'recall':.8,'small_recall':.2};b={'f1':.6,'recall':.9,'small_recall':.1}
  self.assertFalse(runner.dominates(a,b));b['recall']=.7;self.assertTrue(runner.dominates(a,b))
if __name__=='__main__':unittest.main()
