"""Saved-case completion must not silently accept missing frames."""
import unittest
from scripts.pequenos.executar import validate_predictions


class ExecutionTests(unittest.TestCase):
    def test_missing_case_rejected(self):
        with self.assertRaises(ValueError):
            validate_predictions({'samples':[{'id':'11:0'},{'id':'11:1'}],
                                  'conditions':[{'id':'k1'}]}, {'k1':[{'id':'11:0'}]})

    def test_duplicate_case_rejected(self):
        with self.assertRaises(ValueError):
            validate_predictions({'samples':[{'id':'11:0'},{'id':'11:1'}],
                                  'conditions':[{'id':'k1'}]}, {'k1':[{'id':'11:0'},{'id':'11:0'}]})

    def test_extra_condition_rejected(self):
        with self.assertRaises(ValueError):
            validate_predictions({'samples':[{'id':'11:0'}], 'conditions':[{'id':'k1'}]},
                                 {'k1':[{'id':'11:0'}],'extra':[{'id':'11:0'}]})

if __name__=='__main__':unittest.main()
