import tempfile,unittest,shutil
from pathlib import Path
from unittest.mock import patch
from scripts.temporais.planos import ROOT,read,save
from scripts.analise.relatorio_pequenos_ciclo import report_batch

class CycleReportTests(unittest.TestCase):
    def test_report_from_saved_outputs_only(self):
        index=read(ROOT/'resultados/ciclo_pequenos_20261019.json');source=Path(index['rounds']['blobs_hibrido/round0'])
        with tempfile.TemporaryDirectory(dir=ROOT/'tmp') as folder:
            batch=Path(folder)
            for name in ('plano.json','resumo.json','predicoes_k1.json'):shutil.copy2(source/name,batch/name)
            plan=read(batch/'plano.json');plan.update(round=3,hypothesis='Synthetic layout fixture',evaluation_scope='OOF_apparent_C_and_cut_selection');save(batch/'plano.json',plan)
            summary=read(batch/'resumo.json');summary['trials']=summary['trials'][:1]
            for trial in summary['trials']:trial.update(proposal_totals=dict(covered=10,small=2,proposals=20))
            summary.update(fits=0,invalid={});save(batch/'resumo.json',summary)
            (batch/'imagens').mkdir();cards=read(source/'imagens/manifesto.json');card=next(c for c in cards if c['config']=='k1')
            target=batch/'imagens'/card['src'];target.parent.mkdir(exist_ok=True);shutil.copy2(source/'imagens'/card['src'],target);save(batch/'imagens/manifesto.json',[card])
            with patch('scripts.pequenos.treinamento.run_training',side_effect=AssertionError('no training')):
                before=(batch/'resumo.json').read_bytes();result=report_batch(batch);self.assertEqual(before,(batch/'resumo.json').read_bytes())
            self.assertEqual(result['pages'],6)

if __name__=='__main__':unittest.main()
