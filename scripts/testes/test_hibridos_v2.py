"""Behavioral contracts for the second hybrid experiment."""
import unittest
import numpy as np
import cv2
from algoritmos.hibridos.proposals import generate, suppress
from algoritmos.hibridos.features import describe, assign


class ProposalTests(unittest.TestCase):
    def test_blank_and_input_preserved(self):
        image = np.zeros((80, 80), np.uint8)
        for family in ('limiarizacao', 'blobs', 'watershed'):
            with self.subTest(family=family):
                self.assertEqual(generate(image, {'family': family}).shape, (0, 4))
                self.assertFalse(image.any())

    def test_objects_and_borders(self):
        image = np.full((100, 100), 30, np.uint8)
        cv2.circle(image, (45, 45), 7, 230, -1)
        cv2.circle(image, (2, 2), 5, 230, -1)
        original = image.copy()
        for family in ('limiarizacao', 'blobs', 'watershed'):
            boxes = generate(image, {'family': family})
            self.assertGreater(len(boxes), 0)
            self.assertTrue((boxes[:, :2] >= 0).all())
            self.assertTrue((boxes[:, 2:] > 0).all())
            self.assertTrue((boxes[:, :2] + boxes[:, 2:] <= 100).all())
        np.testing.assert_array_equal(image, original)

    def test_suppression_keeps_neighbor(self):
        boxes = np.array([[0, 0, 10, 10], [1, 1, 10, 10], [8, 0, 10, 10]])
        np.testing.assert_array_equal(suppress(boxes, np.array([3, 2, 1]), .5), [0, 2])

    def test_features_edges_and_empty(self):
        image = np.zeros((20, 20), np.uint8)
        f = describe(image, np.array([[0, 0, 4, 4]]))
        self.assertTrue(np.isfinite(f).all())
        self.assertEqual(describe(image, np.empty((0, 4))).shape[1], f.shape[1])

    def test_labels_ignore_partial_overlap(self):
        boxes = np.array([[10, 10, 10, 10], [15, 15, 10, 10], [60, 60, 10, 10]])
        annotations = np.array([[2, 10, 10, 10, 10]])
        np.testing.assert_array_equal(assign(boxes, annotations), [2, -1, 3])

    def test_labels_ignore_multiple_objects(self):
        boxes = np.array([[10, 10, 10, 10]])
        annotations = np.array([[0, 10, 10, 10, 10], [2, 11, 10, 10, 10]])
        np.testing.assert_array_equal(assign(boxes, annotations), [-1])


class LearningTests(unittest.TestCase):
    def test_group_folds_are_fixed(self):
        from algoritmos.hibridos.learning import group_folds
        records = [{'group': g} for g in ['11','15','19','21','22','23','35','36','60']]
        for train, validation in group_folds(records):
            self.assertFalse(set(train) & set(validation))
            self.assertEqual(set(train) | set(validation), {r['group'] for r in records})
        with self.assertRaises(ValueError):
            list(group_folds(records+[{'group':'12'}]))

    def test_background_rejection(self):
        from algoritmos.hibridos.learning import fit_model, predict_record
        rng = np.random.default_rng(42)
        features = np.r_[rng.normal(-3,.1,(40,308)),rng.normal(3,.1,(40,308))]
        record = {'group':'11','frame':0,'features':features,'labels':np.array([0]*40+[3]*40),
                  'boxes':np.array([[i*12,0,10,10] for i in range(80)],float)}
        model = fit_model([record], {'kernel':'linear','C':1,'features':'compact'})
        boxes, labels, scores = predict_record(record, model)
        self.assertEqual(len(boxes),40)
        self.assertTrue((labels == 0).all())
        self.assertTrue((scores >= 0).all())

    def test_learning_curve_keeps_assessment_frames(self):
        from scripts.hibridos.run_rounds import tune
        from tempfile import TemporaryDirectory
        from pathlib import Path
        rng=np.random.default_rng(8);assessment=[]
        for group in ('11','15','19','21','22','23','35','36','60'):
            for frame in (0,100):
                assessment.append({'group':group,'video_id':group,'frame':frame,'split':'train',
                  'features':np.r_[rng.normal(-3,.1,(1,308)),rng.normal(3,.1,(1,308))],
                  'labels':np.array([0,3]),'boxes':np.array([[0,0,10,10],[20,0,10,10]],float),
                  'annotations':np.array([[0,0,0,10,10]],float),'seconds':0.})
        training=[r for r in assessment if r['frame']==0]
        with TemporaryDirectory() as directory:
            _,_,trials=tune(training,[{'kernel':'linear','C':1,'features':'compact'}],Path(directory),assessment)
        for trial in trials:
            self.assertEqual(trial['cv']['aggregate']['quantidade_quadros'],18)

    def test_corrupt_model_rejected_before_loading(self):
        from scripts.hibridos.predict import load_model
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as directory:
            path=Path(directory);(path/'model.joblib').write_bytes(b'not a model')
            (path/'model.json').write_text('{"sha256":"invalid"}',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'hash mismatch'):load_model(path)


class StatisticsTests(unittest.TestCase):
    def test_identical_paired_results_have_zero_difference(self):
        from scripts.analise.estatisticas_hibridos_v2 import paired_difference
        counts={'12':{'tp':4,'fp':2,'fn':3},'30':{'tp':7,'fp':4,'fn':1},'47':{'tp':0,'fp':2,'fn':4}}
        result=paired_difference(counts,counts)
        self.assertEqual(result['difference'],0)
        self.assertEqual(result['interval_95'],[0,0])

    def test_different_participants_rejected(self):
        from scripts.analise.estatisticas_hibridos_v2 import paired_difference
        with self.assertRaises(ValueError):
            paired_difference({'12':{'tp':1,'fp':0,'fn':0}}, {'30':{'tp':1,'fp':0,'fn':0}})


class ReportingRegressionTests(unittest.TestCase):
    def test_ablation_does_not_inherit_unmeasured_cv(self):
        from scripts.hibridos.run_rounds import ablation_summary
        from scripts.hibridos.experiment import evaluation_row
        from scripts.analise.avaliacao_deteccao import Objeto
        row=evaluation_row({'video_id':'12','frame':0},[Objeto(0,0,0,0,10,10)],np.array([[0,0,10,10]]),[0])
        result=ablation_summary({'cv':{'not_measured_for_ablation':True}},[row])
        self.assertNotIn('cv',result)

    def test_fusion_accounts_for_source_inference_times(self):
        from scripts.hibridos.run_rounds import fuse_rows
        row={'video_id':'12','frame':0,'boxes':[[0,0,10,10]],'labels':[0],'seconds':2.}
        record={'video_id':'12','frame':0,'annotations':np.array([[0,0,0,10,10]])}
        result=fuse_rows({'a':[row],'b':[row]},[record],['a','b'],1,.5)
        self.assertGreaterEqual(result[0]['seconds'],4.)

    def test_ensemble_requires_distinct_methods(self):
        from scripts.analise.historico_hibridos.fusao_v2 import combine
        boxes=np.array([[0,0,10,10],[1,0,10,10]],float)
        empty=(np.empty((0,4)),np.empty(0,int),np.empty(0))
        outputs={'a':(boxes,np.array([0,0]),np.array([1,1])),'b':empty}
        recipe={'priorities':['a','b'],'minimum_support':2,'nms':.5}
        self.assertEqual(len(combine(outputs,recipe)[0]),0)
        outputs['b']=(boxes[:1],np.array([2]),np.array([1]))
        self.assertEqual(len(combine(outputs,recipe)[0]),1)


if __name__ == '__main__':
    unittest.main()
