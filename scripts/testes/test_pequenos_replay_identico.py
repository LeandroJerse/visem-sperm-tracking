import copy
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import cv2,numpy as np
from scripts.pequenos.paineis.reuso.identidade import identical_conditions
from scripts.temporais.planos import read,save
from scripts.temporais.frames import file_digest


class Identical(unittest.TestCase):
    def test_only_unchanged_classic_can_reuse(self):
        anchor=dict(id='frozen',k=9,method='aligned_median')
        candidate=dict(id='r4c01',k=9,method='aligned_median',
                       profile=None,box_scale=1.0,small_weight=1)
        plan=dict(variant='classico',conditions=[anchor,candidate])
        self.assertEqual(identical_conditions(plan),['r4c01'])
        for field,value in [('profile',{'method':'dog'}),('box_scale',.75),
                            ('k',1),('method','mean'),('polarity','dark')]:
            changed=copy.deepcopy(plan);changed['conditions'][1][field]=value
            self.assertEqual(identical_conditions(changed),[])
        plan['variant']='hibrido'
        self.assertEqual(identical_conditions(plan),[])

    def test_reexport_keeps_boxes_and_only_infers_k1(self):
        from scripts.pequenos.paineis.reuso import executor as module
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);video=root/'source.mp4'
            writer=cv2.VideoWriter(str(video),cv2.VideoWriter_fourcc(*'mp4v'),5,(64,48))
            for _ in range(4):writer.write(np.full((48,64,3),100,np.uint8))
            writer.release()
            truth={f'13:{i}':[[0,2,3,8,9]] for i in range(4)}
            anchor={key:dict(boxes=[[2.,3.,8.,9.]],labels=[0],scores=None,label_semantics='native_classes') for key in truth}
            conditions=[dict(id='frozen',k=9),dict(id='k1',k=1),dict(id='r4c01',k=9)]
            plan=dict(key='blobs_classico',conditions=conditions,code={},sources={})
            items=[dict(participant='13',video_path=str(video),video_sha256=file_digest(video))]
            calls=[]
            def infer(frames,index,cfg):
                calls.append(cfg['id'])
                return np.array([[2.,3.,8.,9.]]),np.array([0]),None,'native_classes'
            origin=dict(path=str(video),sha256=file_digest(video),plan=str(video),plan_sha256=file_digest(video))
            proof=dict(aliases={'r4c01':'frozen'})
            with patch.object(module,'ROOT',root),patch.object(Path,'glob',return_value=[]), \
                 patch.object(module,'validate_inputs',return_value=truth), \
                 patch.object(module,'replay',return_value=(anchor,origin)), \
                 patch.object(module,'certify',return_value=proof), \
                 patch.object(module,'Predictor',return_value=infer),patch.object(module,'finish'):
                batch=Path(module.run_identical_panel(plan,items,'selection'))
            self.assertEqual(calls,['k1']*4)
            frozen=read(batch/'predicoes_frozen.json')
            self.assertEqual(frozen,read(batch/'predicoes_r4c01.json'))
            self.assertEqual(len(read(batch/'midias.json')),3)
            self.assertTrue(all(m['frames']==4 for m in read(batch/'midias.json')))

    def test_certificate_rejects_changed_native_source(self):
        from scripts.pequenos.paineis.reuso import identidade as module
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            names=['algoritmos/temporal/agregacao.py','algoritmos/classicos/temporal.py',
                   'algoritmos/hibridos/comum.py','algoritmos/classicos/blobs.py']
            for name in names:
                path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text('# fixture')
            previous=dict(reference={'config':'fixed'},provenance=dict(hashes={n:file_digest(root/n) for n in names}))
            origin=root/'old.json';save(origin,previous)
            plan=dict(variant='classico',reference=previous['reference'],conditions=[
                dict(id='frozen',k=9,method='aligned_median'),
                dict(id='r4c01',k=9,method='aligned_median',profile=None,box_scale=1)])
            with patch.object(module,'ROOT',root):
                self.assertEqual(module.certify(plan,{'plan':str(origin)})['aliases'],{'r4c01':'frozen'})
                (root/names[-1]).write_text('# changed')
                with self.assertRaisesRegex(ValueError,'source changed'):
                    module.certify(plan,{'plan':str(origin)})


if __name__=='__main__':unittest.main()
