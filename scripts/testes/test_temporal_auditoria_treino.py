import unittest
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC


class TrainingAuditTests(unittest.TestCase):
    def model(self):
        x=np.arange(160,dtype=float).reshape(8,20);y=np.array([0]*4+[1]*4)
        pipe=make_pipeline(StandardScaler(),LinearSVC(C=.1,dual='auto',max_iter=20000,random_state=42)).fit(x,y)
        return dict(groups=['11'],dimensions=20,acceptance=pipe,classification=None,counts=dict(positive0=4,positive2=0,negative=4))

    def test_scaler_count_and_group_identity(self):
        from scripts.analise.auditoria_treino_temporal import inspect_model
        model=self.model();self.assertEqual(inspect_model(model,['11'])['training_samples'],8)
        with self.assertRaises(ValueError):inspect_model(model,['12'])
        model['acceptance'].steps[0][1].n_samples_seen_=9
        with self.assertRaises(ValueError):inspect_model(model,['11'])

    def test_unconverged_model_is_rejected(self):
        from scripts.analise.auditoria_treino_temporal import inspect_model
        model=self.model();classifier=model['acceptance'].steps[-1][1];classifier.n_iter_=classifier.max_iter
        with self.assertRaises(ValueError):inspect_model(model,['11'])


if __name__=='__main__':unittest.main()
