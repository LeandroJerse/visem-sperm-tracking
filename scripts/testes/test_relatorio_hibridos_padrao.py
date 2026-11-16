"""A shared report must not convert missing or intermediate evidence into F1."""
import unittest
from scripts.analise.relatorio_hibridos_padrao import validate, metrics


class StandardReportTests(unittest.TestCase):
    def test_metrics_use_counts(self):
        m=metrics({'tp':10,'fp':5,'fn':15})
        self.assertAlmostEqual(m['f1'],.5)
        self.assertAlmostEqual(m['recall'],.4)

    def test_empty_is_undefined(self):
        self.assertIsNone(metrics({'tp':0,'fp':0,'fn':0})['f1'])

    def test_proposal_coverage_cannot_replace_detection_counts(self):
        with self.assertRaises(ValueError):
            metrics({'covered':10,'total':20})

    def test_rejects_false_verification_claim(self):
        with self.assertRaises(ValueError):
            validate({'family':'blobs','evidence':'documented','verified':True,
                      'counts':{'tp':10,'fp':5,'fn':15}})


if __name__=='__main__':unittest.main()
