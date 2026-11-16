"""Cuts share fits, while groups, labels and training regimes remain isolated."""
import unittest
from copy import deepcopy
from scripts.hibridos.cache_ajustes_cortes import CutFitCache


class CutCacheTests(unittest.TestCase):
    def test_cut_reuse_and_group_isolation(self):
        calls=[]
        def fit(records,options,config,threshold,mining):
            calls.append(records)
            return {'config':config},{'rounds':mining['rounds']}
        cache=CutFitCache(fit);rows=[{'split':'train'},{'split':'train'}]
        cfg={'recovery_threshold':0};mine={'rounds':0}
        first,_=cache(rows,{},cfg,1.5,mine)
        second,_=cache(rows,{},dict(recovery_threshold=3),1.5,mine)
        self.assertEqual(len(calls),1);self.assertEqual(first['config']['recovery_threshold'],0)
        self.assertEqual(second['config']['recovery_threshold'],3)
        cache(rows[:1],{},cfg,1.5,mine);cache(deepcopy(rows),{},cfg,1.5,mine)
        cache(rows,{},cfg,1.5,{'rounds':1})
        self.assertEqual(len(calls),4);self.assertEqual(cache.actual_fits,5)

    def test_external_rejected(self):
        cache=CutFitCache(None)
        with self.assertRaises(ValueError):cache([{'split':'validation'}],{},{},0,{})
