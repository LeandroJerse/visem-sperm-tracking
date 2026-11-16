import unittest
import subprocess
import sys
import json
import numpy as np
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
from scripts.modernos.yolo.dataset import convert_labels, validate_partition, verify_artifacts, annotated_indices
from algoritmos.modernos.yolo.detector import xyxy_to_xywh
from scripts.analise.avaliacao_temporal import evaluate_predictions


class YoloIndividualsTests(unittest.TestCase):
    def test_selection_end_to_end_without_training(self):
        from scripts.modernos.yolo import avaliar
        from scripts.modernos.yolo.dataset import digest
        with TemporaryDirectory() as folder:
            root=Path(folder);weights=root/'weights.pt';weights.write_bytes(b'test-only')
            annotation=root/'labels.txt';annotation.write_text('2 0.5 0.5 0.1 0.1')
            sample=dict(id='13:0',participant='13',split='selection',frame_index=0,
                annotation_path=str(annotation),annotation_sha256=digest(annotation),width=640,height=480)
            inventory=root/'inventory.json';inventory.write_text(json.dumps(dict(samples=[sample],videos=[])))
            truth=[[2,288.,216.,64.,48.]]
            control=root/'control';control.mkdir()
            (control/'predicoes_frozen.json').write_text(json.dumps([dict(id='13:0',participant='13',
                annotations=truth,boxes=[[288,216,64,48]],labels=[0],label_semantics='individual_only')]))
            index=root/'resultados/paineis_pequenos_20261020.json';index.parent.mkdir()
            index.write_text(json.dumps(dict(plans={'control':{}},panels={'control/selection_images':str(control)},
                freezes={'control':{'winner':'frozen'}})))
            prediction=dict(boxes=[[288,216,64,48]],labels=[0],scores=[.9],label_semantics='individual_only')
            with patch.object(avaliar,'ROOT',root),patch.object(avaliar,'INVENTORY',inventory), \
                 patch.object(avaliar,'runtime_contract',return_value={'synthetic':True}), \
                 patch.object(avaliar,'Detector') as detector, \
                 patch.object(avaliar,'read_window',return_value=([np.zeros((480,640,3),dtype=np.uint8)],0,[0])), \
                 patch.object(sys,'argv',['avaliar','--weights',str(weights),'--phase','selection_images']):
                detector.return_value.predict.return_value=prediction
                avaliar.main()
            batch=next((root/'resultados/modernos/yolo/selection_images').iterdir())
            freeze=json.loads((batch/'congelamento.json').read_text())
            self.assertEqual(freeze['confidence'],.25)
            self.assertTrue((batch/'relatorio.pdf').is_file())
            self.assertTrue((batch/'imagens/index.html').is_file())
            self.assertEqual(json.loads((batch/'resumo.json').read_text())['aggregate']['por_grupo']['individuos']['f1'],1.)

    def test_freeze_rejects_changed_inference_contract(self):
        from scripts.modernos.yolo.avaliar import verify_freeze
        with patch('scripts.modernos.yolo.avaliar.digest',return_value='same'), patch('scripts.modernos.yolo.avaliar.verify_artifacts'):
            with self.assertRaises(ValueError):
                verify_freeze(dict(phase='selection',weights_sha256='same',inventory_sha256='same',
                    confidence=.25,sources={},runtime={'changed':True}),Path('weights.pt'),'final')

    def test_resume_without_provenance_is_not_supported(self):
        result=subprocess.run([sys.executable,'-m','scripts.modernos.yolo.treinar','--resume','unknown.pt'],capture_output=True,text=True)
        self.assertIn('unrecognized arguments',result.stderr)

    def test_missing_annotation_never_becomes_empty_background(self):
        with TemporaryDirectory() as folder:
            root=Path(folder)
            (root/'11_frame_0.txt').write_text('')
            selected,missing=annotated_indices(root,'11',21)
            self.assertEqual(selected,[0])
            self.assertEqual(missing,[10,20])

    def test_conversion_preserves_geometry_and_source(self):
        rows = [[0,.5,.5,.1,.1],[1,.4,.4,.2,.2],[2,.7,.7,.04,.04]]
        self.assertEqual(convert_labels(rows), [[0,.5,.5,.1,.1],[0,.7,.7,.04,.04]])
        self.assertEqual(rows[-1][0],2)

    def test_invalid_labels_rejected(self):
        for row in [[3,.5,.5,.1,.1],[0,float('nan'),.5,.1,.1],[0,.99,.5,.5,.1]]:
            with self.assertRaises(ValueError): convert_labels([row])

    def test_partition_leakage(self):
        validate_partition('11','train')
        with self.assertRaises(ValueError): validate_partition('14','train')

    def test_integrity_tampering(self):
        with TemporaryDirectory() as folder:
            path=Path(folder)/'labels.txt';path.write_text('changed')
            with self.assertRaises(ValueError):verify_artifacts({str(path):'incorrect'})

    def test_coordinates_and_grouped_class_two(self):
        boxes=xyxy_to_xywh([[10,20,14,26]])
        self.assertEqual(boxes,[[10.,20.,4.,6.]])
        row=dict(id='x',participant='11',boxes=boxes,labels=[0],label_semantics='individual_only')
        summary=evaluate_predictions([row],{'x':[[2,10,20,4,6]]})
        self.assertEqual(summary['aggregate']['por_grupo']['individuos']['tp'],1)
        self.assertIsNone(summary['per_class'])

    def test_cluster_is_not_individual(self):
        row=dict(id='x',participant='11',boxes=[[0,0,10,10]],labels=[0],label_semantics='individual_only')
        metric=evaluate_predictions([row],{'x':[[1,0,0,10,10]]})['aggregate']['por_grupo']['individuos']
        self.assertEqual(metric['fp'],1)


if __name__=='__main__': unittest.main()
