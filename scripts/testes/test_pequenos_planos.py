"""Round-zero guardrails before any inference is scheduled."""
import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts.temporais.planos import ROOT,read

from scripts.pequenos.planos import validate_plan


class PlanTests(unittest.TestCase):
    def test_frozen_bindings_reject_valid_files_with_wrong_assignment(self):
        original=read(ROOT/'analise/planos_pequenos_20261019/blobs_hibrido_round0.json')
        for mutation in ('models','samples','conditions','missing_model'):
            plan=copy.deepcopy(original)
            if mutation=='models':
                keys=list(plan['models']);plan['models'][keys[0]],plan['models'][keys[1]]=plan['models'][keys[1]],plan['models'][keys[0]]
            elif mutation=='samples':
                sample=plan['samples'][0];sample['frame_index']+=1;sample['id']=f"{sample['participant']}:{sample['frame_index']}"
            elif mutation=='conditions':plan['conditions'][0]['k']=3
            else:plan['models'].pop(next(iter(plan['models'])))
            with self.subTest(mutation=mutation),self.assertRaisesRegex(ValueError,'frozen binding'):
                validate_plan(plan)

    def test_changed_aggregation_rejected(self):
        plan=read(ROOT/'analise/planos_pequenos_20261019/blobs_hibrido_round0.json')
        from scripts.pequenos.planos import file_digest
        def changed(path):
            return '0'*64 if str(path).replace('\\','/').endswith('algoritmos/temporal/agregacao.py') else file_digest(path)
        with patch('scripts.pequenos.planos.file_digest',side_effect=changed),self.assertRaisesRegex(ValueError,'aggregation'):
            validate_plan(plan)

    def setUp(self):
        self.plan = dict(cycle_id='pequenos_20261019', round=0,
                         family='blobs', variant='classico',
                         reference=dict(family='blobs'),
                         conditions=[dict(id='k1', k=1, method='mean', family='blobs',
                                          variant='classico', reference_id='test')],
                         samples=[dict(id='11:0',participant='11',split='train',frame_index=0)],
                         budget=dict(max_conditions=2,max_samples=133), sources={})

    def test_valid_structure(self):
        validate_plan(self.plan, verify_files=False)

    def test_reserved_participant_rejected(self):
        self.plan['samples'][0]['participant']='82'
        with self.assertRaises(ValueError): validate_plan(self.plan, verify_files=False)

    def test_mixed_family_rejected(self):
        self.plan['conditions'][0]['family']='watershed'
        with self.assertRaises(ValueError): validate_plan(self.plan, verify_files=False)

    def test_duplicate_and_budget_rejected(self):
        self.plan['conditions']*=3
        with self.assertRaises(ValueError): validate_plan(self.plan, verify_files=False)

    def test_incomplete_config_rejected(self):
        del self.plan['conditions'][0]['k']
        with self.assertRaises(ValueError): validate_plan(self.plan, verify_files=False)

    def test_modified_source_rejected(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()/'tmp') as folder:
            p=Path(folder)/'source.txt';p.write_text('changed')
            self.plan['sources']={str(p):'0'*64}
            with self.assertRaises(ValueError): validate_plan(self.plan)


if __name__=='__main__': unittest.main()
