"""Final-stage contract and synthetic integration; never detects research data."""

from contextlib import ExitStack, redirect_stdout, redirect_stderr
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.watershed import executar_videos as runner
from scripts.watershed import planejamento_videos as selection
from scripts.watershed.planejamento import bytes_json
from scripts.testes.test_videos_watershed import criar_dados
from scripts.testes.test_relatorio_videos_watershed import criar_fixture
from scripts.analise import relatorio_videos_watershed as report

ROOT = Path(__file__).resolve().parents[2]


class FinalPlanTest(unittest.TestCase):
    def setUp(self):
        from scripts.watershed import planejamento_videos_final
        self.plan_module = planejamento_videos_final
        self.plan = self.plan_module.construir_plano()

    def test_frozen_candidates_and_final_videos(self):
        source = json.loads(selection.PLANO.read_bytes())
        self.assertEqual(self.plan['configuracoes'], source['configuracoes'])
        self.assertEqual(self.plan['criterios'], source['criterios'])
        self.assertEqual([v['video_id'] for v in self.plan['videos']], ['14','24','38','82'])
        self.assertEqual(sum(v['quantidade_quadros'] for v in self.plan['videos']), 5910)
        self.assertEqual(bytes_json(self.plan), self.plan_module.PLANO.read_bytes())

    def test_rejects_changes(self):
        for field in ('parameters','order','criteria','annotation','partition','origin','alignment','rules'):
            with self.subTest(field=field):
                value = deepcopy(self.plan)
                if field == 'parameters': value['configuracoes'][0]['parametros']['deslocamento_otsu'] += 1
                elif field == 'order': value['configuracoes'].reverse()
                elif field == 'criteria': value['criterios'] = {}
                elif field == 'annotation': value['videos'][0]['anotacoes'].pop()
                elif field == 'partition': value['particao'] = 'selecao'
                elif field == 'alignment': value['alinhamento'] = {}
                elif field == 'rules': value['regras'] = []
                else: value['proveniencia']['fontes']['execucao_videos_selecao']['sha256'] = '0' * 64
                with self.assertRaises(ValueError): self.plan_module.validar_plano(value)

    def test_archived_provenance_rejects_tampering(self):
        docs = self.plan_module.conferir_origens(self.plan, ROOT)
        docs['execucao_videos_selecao'] = b'{}'
        with self.assertRaises(ValueError): self.plan_module.conferir_documentos(self.plan, docs)

    def test_partitions_cannot_mix(self):
        with self.assertRaises(ValueError): runner.conferir_etapa(self.plan, runner.especificacao_etapa('selecao'))
        runner.conferir_etapa(self.plan, runner.especificacao_etapa('final'))


class FinalExecutionTest(unittest.TestCase):
    def test_final_synthetic_twenty_videos_and_preserved_inputs(self):
        with tempfile.TemporaryDirectory() as temp, ExitStack() as stack:
            root = Path(temp)
            data, _ = criar_dados(root, etapa='final')
            before = {name: (root / name).read_bytes() for name in data['hashes']}
            for module in (runner, runner.rodada, runner.video_base):
                stack.enter_context(patch.object(module, 'RAIZ', root))
            stack.enter_context(patch.object(runner, 'SAIDA_FINAL', root/'resultados/videos/watershed/final'))
            stack.enter_context(patch.object(runner, 'atualizar_relatorio', return_value=root/'fake.pdf'))
            with redirect_stdout(StringIO()):
                result = runner.processar(data, {'dependencias': runner.rodada.dependencias()}, 'final')
            manifest = json.loads((result/'execucao.json').read_bytes())
            self.assertEqual(manifest['particao'], 'final')
            self.assertEqual(manifest['situacao'], 'concluida')
            self.assertEqual(manifest['avaliacoes_concluidas'], 60)
            self.assertEqual(manifest['videos_concluidos'], 20)
            self.assertFalse((root/'resultados/videos/watershed/selecao').exists())
            for name, blob in before.items(): self.assertEqual((root/name).read_bytes(), blob)

    def test_final_check_does_not_execute(self):
        with patch.object(runner, 'congelar_entradas', return_value={'plano': {'configuracoes': [1]*5, 'videos':[{'quantidade_quadros':5910}]}}) as load, \
             patch.object(runner, 'conferir_ambiente'), patch.object(runner, 'executar') as execute, redirect_stdout(StringIO()):
            self.assertEqual(runner.main(['--etapa','final','--conferir']), 0)
            self.assertEqual(load.call_args.args[1], 'final')
            execute.assert_not_called()


class FinalReportTest(unittest.TestCase):
    def test_final_report_29550_rows_and_four_pages(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            batch = criar_fixture(root, etapa='final')
            with patch.object(report, 'RAIZ', root), patch.object(report, 'SAIDA_FINAL', batch.parent):
                data = report.carregar(batch)
                self.assertEqual(data['manifesto']['avaliacoes_concluidas'], 29550)
                pdf = report.gerar_relatorio(batch)
                from pypdf import PdfReader
                pages = PdfReader(pdf).pages
                self.assertEqual(len(pages), 4)
                text = '\n'.join(p.extract_text() for p in pages)
                self.assertIn('14, 24, 38 e 82', text)
                self.assertIn('29.550', text)
                self.assertNotIn('etapa anterior à avaliação final', text)
                self.assertIn('histórico', text)


if __name__ == '__main__':
    unittest.main()
