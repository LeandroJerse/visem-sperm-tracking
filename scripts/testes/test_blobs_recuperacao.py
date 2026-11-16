"""Behavioral checks for recovery, reviewed mining and grouped selection."""
from copy import deepcopy
import unittest
from unittest.mock import patch
import numpy as np

from algoritmos.hibridos import blobs_escalas as baseline
from algoritmos.hibridos import blobs_recuperacao as recovery
from scripts.hibridos import treino_blobs_recuperacao as training
from scripts.hibridos import selecao_blobs_recuperacao as selection


def base_config():
    return dict(family='blobs', backend='simpleblob', sigma_min=1., sigma_max=8.,
                response=.04, polarity='bright', preprocess='none', scale=1.,
                margin=6., max_candidates=192, repeatability=3)


def config():
    return dict(family='blobs', schema='recovery_v1', base=base_config(),
                recovery={**base_config(), 'polarity':'dark', 'repeatability':2},
                recovery_threshold=0.)


class ProposalTests(unittest.TestCase):
    def test_branch_cut_and_joint_nms(self):
        from types import SimpleNamespace
        acceptance=SimpleNamespace(decision_function=lambda x:x[:,0])
        classification=SimpleNamespace(predict=lambda x:np.zeros(len(x),int))
        model={'config':config(),'threshold':1.5,'dimensions':1,
               'acceptance':acceptance,'classification':classification}
        record={'boxes':np.array([[0,0,10,10],[0,0,10,10],[40,0,10,10]],float),
                'features':np.array([[2.],[.5],[.5]]),'origin':np.array([0,1,1])}
        boxes,_,scores=recovery.predict_record(record,model)
        self.assertEqual(len(boxes),2)
        self.assertEqual(scores.tolist(),[2.,.5])

    def test_disabled_recovery_exactly_preserves_baseline(self):
        y,x=np.mgrid[:100,:140]
        image=np.uint8(100+120*np.exp(-((x-40)**2+(y-50)**2)/18))
        cfg=config();cfg['recovery']=None
        expected=baseline.generate_candidates(image,cfg['base'])
        boxes,detail=recovery.propose(image,cfg)
        np.testing.assert_array_equal(boxes,expected)
        self.assertEqual(detail['origin'].tolist(),[0]*len(boxes))
        self.assertGreater(len(boxes),0)

    def test_bright_and_dark_are_both_retained_and_clipped(self):
        y,x=np.mgrid[:100,:140]
        image=np.uint8(np.clip(128+110*np.exp(-((x-30)**2+(y-40)**2)/18)
                              -110*np.exp(-((x-105)**2+(y-55)**2)/18),0,255))
        boxes,detail=recovery.propose(image,config())
        centers=boxes[:,:2]+boxes[:,2:]/2
        for point in ([30,40],[105,55]):
            self.assertLess(np.linalg.norm(centers-point,axis=1).min(),3)
        self.assertTrue((boxes>=0).all());self.assertTrue((boxes[:,:2]+boxes[:,2:] <= [140,100]).all())
        self.assertEqual(set(detail['origin']),{0,1})

    def test_duplicate_recovery_does_not_remove_base(self):
        cfg=config();cfg['recovery']=deepcopy(cfg['base'])
        image=np.zeros((80,80),np.uint8);image[30:40,30:40]=255
        expected=baseline.generate_candidates(image,cfg['base'])
        boxes,detail=recovery.propose(image,cfg)
        np.testing.assert_array_equal(boxes,expected)
        self.assertEqual(detail['duplicates'],len(expected))

    def test_rejects_nonfinite_cut_and_invalid_repeatability(self):
        for key,value in [('recovery_threshold',float('nan'))]:
            cfg=config();cfg[key]=value
            with self.assertRaises(ValueError):recovery.propose(np.zeros((10,10),np.uint8),cfg)
        cfg=config();cfg['recovery']['repeatability']=0
        with self.assertRaises(ValueError):recovery.propose(np.zeros((10,10),np.uint8),cfg)


def synthetic_record(group):
    features=np.zeros((3,308));features[0,0]=3;features[1,0]=-3;features[2,0]=2
    record={'group':group,'video_id':group,'frame':0,'split':'train',
            'boxes':np.array([[0,0,10,10],[30,0,10,10],[60,0,10,10]],float),
            'features':features,'labels':np.array([0,3,-1]),'origin':np.array([0,0,1]),
            'annotations':np.array([[0,0,0,10,10]],float),'extra_negatives':np.zeros((0,308)),
            'reviewed_negative_mask':np.array([False,False,True])}
    record['review']=training.review_manifest(np.zeros((100,100),np.uint8),record['annotations'],record['boxes'][[2]],'synthetic-fixture')
    record['image_sha256']=record['review']['image_sha256']
    return record


class MiningTests(unittest.TestCase):
    def test_boolean_mask_without_review_is_not_authorization_to_mine(self):
        records=[synthetic_record('1'),synthetic_record('2')]
        records[0]['review']=None
        with self.assertRaises(ValueError):
            training.fit(records,{'features':'compact','kernel':'linear','C':1.},config(),0.,{'rounds':1,'per_frame':1,'score_min':-1.})

    def test_image_to_record_train_save_reload_and_infer(self):
        import json,hashlib,tempfile
        from pathlib import Path
        import joblib
        y,x=np.mgrid[:100,:140]
        image=np.uint8(100+120*np.exp(-((x-40)**2+(y-50)**2)/18))
        cfg=config();cfg['recovery']=None
        boxes=baseline.generate_candidates(image,cfg['base'])
        anns=np.column_stack([np.zeros(len(boxes)),boxes])
        records=[training.prepare(image,anns,{'group_id':str(g),'video_id':str(g),'frame':0,'split':'train'},cfg) for g in (1,2)]
        model,trace=training.fit(records,{'features':'compact','kernel':'linear','C':1.},cfg,0.,{'rounds':1,'per_frame':20,'score_min':-1.})
        self.assertEqual(trace['mined'],0)
        self.assertGreater(len(recovery.predict(image,model)[0]),0)
        with tempfile.TemporaryDirectory() as temporary:
            directory=Path(temporary);joblib.dump(model,directory/'model.joblib')
            metadata={'config':cfg,'groups':model['groups'],'code':{},'sha256':hashlib.sha256((directory/'model.joblib').read_bytes()).hexdigest()}
            (directory/'model.json').write_text(json.dumps(metadata))
            loaded=recovery.load_model(directory)
            for expected,actual in zip(recovery.predict(image,model),recovery.predict(image,loaded)):
                np.testing.assert_array_equal(expected,actual)

    def test_review_requires_matching_pixels_annotations_and_safe_geometry(self):
        image=np.arange(10000,dtype=np.uint8).reshape(100,100)
        anns=np.array([[2,10,10,10,10]],float);boxes=np.array([[10,10,10,10],[70,70,10,10]],float)
        review=training.review_manifest(image,anns,boxes,'test-reviewer')
        mask=training.reviewed_mask(image,anns,boxes,review)
        self.assertEqual(mask.tolist(),[False,True])
        changed=image.copy();changed[0,0]=1
        with self.assertRaises(ValueError):training.reviewed_mask(changed,anns,boxes,review)
        self.assertFalse(training.reviewed_mask(image,anns,boxes,None).any())

    def test_mining_refits_only_reviewed_training_negatives(self):
        records=[synthetic_record('1'),synthetic_record('2')]
        options={'features':'compact','kernel':'linear','C':1.}
        model,trace=training.fit(records,options,config(),0.,{'rounds':1,'per_frame':1,'score_min':-1.})
        self.assertEqual(trace['mined'],2)
        self.assertEqual(model['groups'],['1','2'])
        self.assertEqual(model['counts']['3'],4)
        self.assertEqual(records[0]['labels'][2],-1)
        records[1]['split']='selection'
        with self.assertRaises(ValueError):training.fit(records,options,config(),0.,{'rounds':1,'per_frame':1,'score_min':-1.})


def score(f1,recall,small):
    return {'f1':f1,'recall':recall,'small_recall':small}


class SelectionTests(unittest.TestCase):
    def test_grid_contains_paired_controls_and_skips_identical_mining_without_reviews(self):
        from scripts.hibridos.preparar_blobs_recuperacao import build_conditions
        without=build_conditions(base_config(),reviewed_count=0)
        with_reviews=build_conditions(base_config(),reviewed_count=10)
        self.assertEqual(len(without),4)
        self.assertEqual(len(with_reviews),8)
        self.assertTrue(all(c['mining']['rounds']==0 for c in without))
        self.assertEqual([c['config']['recovery']['margin'] for c in without[1:]],[2.,6.,10.])
        for a,b in zip(with_reviews[:4],with_reviews[4:]):
            self.assertEqual(a['config'],b['config'])
            self.assertEqual(a['options'],b['options'])

    def test_selection_retains_control_on_unresolved_winning_ties(self):
        rows=[{'id':'control',**score(.6,.7,.1)}, {'id':'a',**score(.7,.8,.2)},
              {'id':'b',**score(.7,.8,.2)}]
        result=selection.decide(rows,'control')
        self.assertEqual(result['selected'],'control')
        self.assertEqual(result['ambiguous_best'],['a','b'])

    def test_frontier_keeps_small_recovery_and_ties_without_forcing_promotion(self):
        rows=[{'id':'control',**score(.6,.7,.1)}, {'id':'f1_only',**score(.7,.65,.05)},
              {'id':'small',**score(.5,.8,.8)}, {'id':'dominated',**score(.4,.6,.05)},
              {'id':'tie',**score(.6,.7,.1)}]
        result=selection.decide(rows,'control')
        self.assertEqual(result['selected'],'control')
        self.assertEqual(set(result['frontier']),{'control','tie','f1_only','small'})
        self.assertIn(['control','tie'],result['ties'])

    def test_nested_folds_are_disjoint_and_budget_checked_before_fit(self):
        records=[synthetic_record(str(i)) for i in range(4)]
        condition={'id':'control','config':config(),'options':{'features':'compact','kernel':'linear','C':1.},'threshold':0.,'mining':{'rounds':0,'per_frame':1,'score_min':-1.}}
        with patch.object(training,'fit',side_effect=AssertionError('must not fit')):
            with self.assertRaises(ValueError):selection.nested({'control':records},[condition],'control',max_fits=1)
        result=selection.nested({'control':records},[condition],'control',max_fits=30)
        self.assertEqual(result['outer']['aggregate']['quantidade_quadros'],4)
        for fold in result['folds']:
            self.assertNotIn(fold['held_out'],fold['train'])
            self.assertNotIn(fold['held_out'],fold['inner_groups'])
        self.assertEqual(result['final_decision']['selected'],'control')
        self.assertEqual(result['fits_executed'],10)

    def test_selection_rejects_mismatched_frames_or_external_samples(self):
        records=[synthetic_record(str(i)) for i in range(4)]
        conditions=[{'id':n,'config':config(),'options':{'features':'compact','kernel':'linear','C':1.},'threshold':0.,'mining':{'rounds':0,'per_frame':1,'score_min':-1.}} for n in ('control','candidate')]
        with self.assertRaises(ValueError):selection.nested({'control':records,'candidate':records[:-1]},conditions,'control',100)
        records[0]['split']='final'
        with self.assertRaises(ValueError):selection.nested({'control':records,'candidate':records},conditions,'control',100)


if __name__=='__main__':unittest.main()
