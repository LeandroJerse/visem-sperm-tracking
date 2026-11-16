import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
import numpy as np
from scripts.temporais.treinamento import validate_nested,TrainingContext
from algoritmos.hibridos.individuos_temporal import TRAIN_GROUPS
from scripts.temporais.treinamento import fit_development


class FoldTests(unittest.TestCase):
    def test_real_synthetic_fit_cache_and_nested_validation(self):
        import contextlib,io
        records=[]
        for group in sorted(TRAIN_GROUPS):
            features=np.zeros((4,308));features[:,0]=[2,-2,3,-3]
            boxes=np.array([[i*20,0,10,10] for i in range(4)],float)
            records.append(dict(id=group+':0',group=group,participant=group,frame=0,split='train',fingerprint='fit-fixture',
                                features=features,boxes=boxes,labels=np.array([0,1,2,3]),annotations=np.column_stack([np.array([0,1,2]),boxes[:3]]),
                                image_path='unused',source_indices=[0],target_index=0))
        Path('tmp').mkdir(exist_ok=True)
        with TemporaryDirectory(dir='tmp') as directory,contextlib.redirect_stdout(io.StringIO()):
            plan=dict(reference=dict(family='blobs',config={'family':'blobs'},loader='algoritmos.hibridos.blobs'),
                      options=dict(features='compact',kernel='linear',C=1.,classify=False),model_directory=directory,
                      conditions=[dict(id='k1',k=1)],budget=300)
            development=fit_development({'k1':records},plan)
            self.assertEqual(development['fits'],28)
            nested=validate_nested({'k1':records},plan)
            self.assertEqual(len(nested['rows']),9);self.assertLessEqual(nested['fits'],108)
            self.assertGreater(nested['cache_hits'],0)
            for row in nested['rows']:self.assertEqual(len(row['boxes']),2)

    def test_outer_participant_never_enters_inner_fit_or_cut(self):
        records={'k1':[dict(id=g+':0',group=g,participant=g,frame=0,split='train',fingerprint='synthetic',
                           annotations=np.array([[0,0,0,10,10]]),boxes=np.array([[0,0,10,10]]),
                           features=np.zeros((1,308)),image_path='unused',source_indices=[0],target_index=0) for g in sorted(TRAIN_GROUPS)]}
        events=[]
        def score(ctx,cid,c,groups,held):
            self.assertFalse(set(groups)&set(held));events.append((tuple(groups),tuple(held)))
            return [dict(record=r,boxes=r['boxes'],labels=np.array([0]),scores=np.array([1.]),label_semantics='individual_only') for r in ctx.records[cid] if r['group'] in held]
        Path('tmp').mkdir(exist_ok=True)
        with TemporaryDirectory(dir='tmp') as directory,patch.object(TrainingContext,'score',score):
            result=validate_nested(records,dict(reference={'family':'blobs'},options={},model_directory=directory,conditions=[dict(id='k1',k=1)]))
        self.assertEqual(len(result['rows']),9)
        per_outer=3*8+2
        for i,fold in enumerate(result['folds']):
            events_fold=events[i*per_outer:(i+1)*per_outer]
            for train,held in events_fold[:-2]:
                self.assertNotIn(fold['held'],train);self.assertNotIn(fold['held'],held)
            self.assertEqual(events_fold[-1][1],(fold['held'],))

if __name__=='__main__':unittest.main()
