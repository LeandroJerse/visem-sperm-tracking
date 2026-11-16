"""Source isolation and stage coverage tests."""
import unittest
from pathlib import Path
from types import SimpleNamespace
import sys
from unittest.mock import patch
from scripts.pequenos.controle_historico import verify_imports, verify_snapshot, verify_environment, validate_external_boxes
from scripts.pequenos.diagnostico import stage_coverage, case_audit


class ControlTests(unittest.TestCase):
    def test_transfer_boxes_reject_outside_or_degenerate(self):
        import numpy as np
        np.testing.assert_array_equal(validate_external_boxes([[0,0,4,4]],(20,20)),[[0,0,4,4]])
        for boxes in ([[0,0,-1,3]],[[19,0,3,3]],[[float('nan'),0,2,2]]):
            with self.assertRaises(ValueError):validate_external_boxes(boxes,(20,20))
    def test_binary_audit_has_no_subtype_errors(self):
        result=case_audit([[2,0,0,10,10]],{'proposals':[[0,0,10,10]]},[[0,0,10,10]],[0],'individual_only')
        self.assertIsNone(result['matching']['classificacao_individuos'])
        self.assertIsNone(result['matching']['pares'][0]['classe_correta'])
        self.assertEqual(result['matching']['por_grupo']['individuos']['tp'],1)

    def test_environment_mismatch_rejected_for_any_variant(self):
        with patch('scripts.pequenos.controle_historico.version',return_value='new'):
            with self.assertRaises(ValueError):
                verify_environment(dict(python=sys.version,packages={'numpy':'old'}))

    def test_coverage_conflict_preserves_gt_identity_and_exclusive_matching(self):
        truth=[[0,0,0,10,10],[2,0,0,10,10]]
        result=case_audit(truth,{'proposals':[[0,0,10,10]]},[[0,0,10,10]],[0])
        self.assertEqual(result['covered_annotation_indices']['proposals'],[0,1])
        self.assertEqual(result['matching']['por_grupo']['individuos']['tp'],1)
        self.assertEqual(result['matching']['por_grupo']['individuos']['fn'],1)
    def test_foreign_import_rejected(self):
        with self.assertRaises(ValueError):
            verify_imports(Path.cwd()/'tmp/runtime', {'algoritmos.fake':SimpleNamespace(__file__=__file__)})

    def test_missing_snapshot_rejected(self):
        with self.assertRaises((ValueError,FileNotFoundError)):
            verify_snapshot({'root':str(Path.cwd()/'tmp/absent'),'hashes':{'algoritmos/missing.py':'0'*64}})

    def test_namespace_inside_runtime_is_valid(self):
        root=Path.cwd()/'tmp/runtime'
        verify_imports(root,{'algoritmos.hibridos':SimpleNamespace(__file__=None,__path__=[str(root/'algoritmos/hibridos')])})

    def test_namespace_with_external_path_rejected(self):
        root=Path.cwd()/'tmp/runtime'
        with self.assertRaises(ValueError):
            verify_imports(root,{'algoritmos.hibridos':SimpleNamespace(__file__=None,__path__=[str(root/'algoritmos/hibridos'),str(Path.cwd()/'algoritmos/hibridos')])})

    def test_stage_coverage_is_nonexclusive_and_not_final_recall(self):
        truth=[[0,0,0,10,10],[2,0,0,10,10]]
        result=stage_coverage(truth,{'proposals':[[0,0,10,10]],'accepted':[]})
        self.assertEqual(result['proposals']['0']['covered'],1)
        self.assertEqual(result['proposals']['2']['covered'],1)
        self.assertEqual(result['accepted']['2']['covered'],0)

    def test_empty_annotations_supported(self):
        self.assertEqual(stage_coverage([],{'proposals':[]})['proposals']['2']['annotations'],0)

if __name__=='__main__':unittest.main()
