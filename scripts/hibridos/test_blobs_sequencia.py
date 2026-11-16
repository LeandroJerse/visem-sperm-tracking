import unittest
from copy import deepcopy
from scripts.hibridos.plano_blobs_sequencia import candidates
from scripts.hibridos.fluxo_blobs import canonical,shortlist,assert_partitions,preflight

class SequenceTests(unittest.TestCase):
    def setUp(self):
        self.base={'config':{'family':'blobs','classic':{'parametros':{'area_minima':32},'caixa':{'pixels':4}}},'options':{'features':'compact','kernel':'linear','C':10.},'threshold':1.}
    def test_isolated_contrasts_and_no_mutation(self):
        original=deepcopy(self.base)
        for n,field,count in [(2,'config',4),(3,'options',6),(4,'threshold',7),(5,None,1)]:
            rows=candidates(n,self.base);self.assertEqual(len(rows),count)
            for row in rows:
                for key in self.base:
                    if key!=field:self.assertEqual(row[key],self.base[key])
        self.assertEqual(self.base,original)
    def test_identity_not_parameter(self):
        other=deepcopy(self.base);other['config']['id']='cosmetic'
        self.assertEqual(canonical(self.base),canonical(other))
        other['threshold']=2;self.assertNotEqual(canonical(self.base),canonical(other))
    def test_tie_and_leakage_rejected(self):
        rows=[{'id':str(i),'aggregate':{'por_grupo':{'individuos':{'f1':.5}}}} for i in range(6)]
        with self.assertRaises(ValueError):shortlist(rows)
        with self.assertRaises(ValueError):assert_partitions(['11'],['11'],['14'])
    def test_sources_and_partitions(self):
        train,images,videos,code,sources=preflight()
        self.assertEqual(len(train),133);self.assertEqual(len(images['quadros']),60)
        self.assertEqual(set(v['video_id'] for v in videos['final']['videos']),{'14','24','38','82'})

if __name__=='__main__':unittest.main()
