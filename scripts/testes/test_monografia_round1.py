"""Do not publish thesis round1 tables from an unfinished experimental cycle."""
import unittest
from scripts.monografia import gerar_tabelas


class Round1ThesisTests(unittest.TestCase):
    def test_unfinished_cycle_is_rejected_before_reading_results(self):
        for index in [dict(conditions={}, freeze=None),
                      dict(conditions={'r1c02': {'panels': {}}}, freeze={'winner': 'r1c02'})]:
            with self.assertRaises(ValueError):
                gerar_tabelas.round1(index)


if __name__ == '__main__':
    unittest.main()
