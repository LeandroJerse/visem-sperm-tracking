import unittest
from scripts.pequenos.selecao import shortlist

class SelectionTests(unittest.TestCase):
    def test_distinct_small_leader_and_deterministic_ties(self):
        rows=[dict(id='k1',covered=100,small=20,proposals=10),dict(id='a',covered=40,small=2,proposals=20),dict(id='b',covered=30,small=5,proposals=20),dict(id='c',covered=40,small=2,proposals=20)]
        self.assertEqual(shortlist(rows,2),['a','b'])
        self.assertEqual(shortlist(list(reversed(rows)),3),['a','b','c'])
        self.assertEqual(shortlist(rows[:1],2),[])

if __name__=='__main__':unittest.main()
