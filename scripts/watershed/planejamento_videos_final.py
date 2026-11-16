"""Frozen final-video protocol, derived from the audited selection batch."""

from copy import deepcopy
from pathlib import Path
import sys

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from scripts.watershed import planejamento_videos as anterior
from scripts.watershed.planejamento import bytes_json, sha
from scripts.watershed.planejamento_selecao import igual, ler, caminho_interno, ler_configuracao
from scripts.blobs.executar_inspecao import carregar_json, hash_configuracao, colunas_metricas
from scripts.analise.relatorio_inspecao_blobs import _csv, _conferir_metricas

ARQUIVO = 'scripts/watershed/planejamento_videos_final.py'
PLANO = RAIZ / 'scripts/watershed/videos/plano_final.json'
BATCH = 'resultados/videos/watershed/selecao/batch__20260922T025735666411Z'
IDS = anterior.IDS
QUADROS = {'14': 1470, '24': 1470, '38': 1470, '82': 1500}
FPS = {'14': 49, '24': 49, '38': 49, '82': 50}
FIXAS = {
    'origem_videos_final_limiarizacao': ('scripts/limiarizacao/videos/plano_final.json', 'b9e4186f6bad088f3fd676bac150a86cd3359656c5363b09ee393df1d1ba294a'),
    'origem_videos_selecao': ('scripts/watershed/videos/plano_selecao.json', '91d2728a44f09fdeb757624aa7c3f5e7c97372a730a681a906b2c582e01c8def'),
    'execucao_videos_selecao': (BATCH + '/execucao.json', '30be572ac25be710453e510fd48a2bab8bcfdb4e6a5807b4ec96bc4f83c1dd9c'),
    'ranking_videos_selecao': (BATCH + '/ranking.csv', '34d83679f96448cce71a8c3c64beb7d4a6375cd50b6387bfd675d79546ca14ae'),
    'resumo_configuracoes_videos_selecao': (BATCH + '/resumo_configuracoes.csv', 'bae1b46502c2696d1cdb19bdbf2b82545642b2b7b43d2771636669982bcec9e4'),
    'resumo_por_video_videos_selecao': (BATCH + '/resumo_por_video.csv', 'c1d7e69077aa1c2f30f3e53f8441e0a71b77372f1c2c93a30f6646c080bbf3cf'),
}
FIXOS = {**anterior.FIXOS, 'tipo': 'videos_final_watershed', 'etapa': 'final_videos', 'particao': 'final'}
VIDEOS_SHA = '2a4e48021c8d11aa871f3af80408a872a45fa2871fe3fc0da157e41cd51a55d8'
ALINHAMENTO_SHA = 'fac3c06bc0228a7cbc5b06bb10a5d02a61d240f8824b61133b014422b00e0cb9'
DECISAO = 'Após a análise dos vídeos de seleção, o pesquisador autorizou em 03/10/2026 preparar a avaliação final de s063, s064, s061, s062 e s098, sem executar os experimentos nesta preparação.'
GERACAO = {'arquivo': ARQUIVO, 'configuracoes': 5, 'videos': 4,
           'quadros_por_configuracao': 5910, 'avaliacoes': 29550, 'aleatoriedade_utilizada': False}
REGRAS = [
    'Manter as cinco configurações, parâmetros, caixas e critérios das seleções em imagens e vídeos, sem nova busca.',
    'Vídeos finais 14, 24, 38 e 82 completos: 5.910 quadros por configuração, 29.550 avaliações e vinte MP4 comparativos.',
    'O plano de limiarização fornece somente mídias, anotações, metadados e referências de alinhamento; seus resultados e parâmetros não são herdados.',
    'Conferir alinhamento MAE e decodificação completa antes de detectar; usar os mesmos pixels em todas as configurações.',
    'IoU mínimo 0,50; pareamento exclusivo por grupo, indivíduos 0/2 juntos e aglomerados separados; somar contagens antes de calcular F1.',
    'Preservar cobertura por classe, erros 0/2, valores sem casos e empates; não promover automaticamente uma configuração pelo ranking final.',
    'Anotação ausente interrompe; arquivo vazio é válido. Não excluir quadros ou corrigir alinhamento automaticamente.',
    'Índice/FPS é tempo relativo; medidas e índices são locais ao quadro. Não há rastreamento, velocidade ou contagem de indivíduos únicos.',
    'A partição final não significa dados historicamente inéditos: preservar a exposição anterior em master e ../my_tcc_historico_20260914/ na discussão metodológica.',
    'O pesquisador executará a etapa; preparar o plano não executa detectores. Guardar código, quarenta origens, parâmetros, hashes, tabelas e mídias.',
]
# Only orchestration/reporting changed to add the final partition; detector and evaluator stay pinned.
FONTES_ADAPTADAS = ('scripts/watershed/executar_videos.py', 'scripts/analise/relatorio_videos_watershed.py')


def validar_plano(plan):
    igual(set_to_list(plan), sorted(set(FIXOS) | {'configuracoes','videos','alinhamento','proveniencia','geracao','regras'}), 'campos do plano final')
    for key, value in FIXOS.items(): igual(plan[key], value, key)
    igual(plan['regras'], REGRAS, 'regras finais')
    igual(hash_configuracao(plan['videos']), VIDEOS_SHA, 'vídeos finais completos')
    igual(hash_configuracao(plan['alinhamento']), ALINHAMENTO_SHA, 'alinhamento final')
    igual([c['id'] for c in plan['configuracoes']], list(IDS), 'IDs e ordem aprovados')
    for config, digest in zip(plan['configuracoes'], anterior.PARAMETROS):
        igual(config['parametros_sha256'], digest, 'identidade congelada')
        igual(hash_configuracao(config['parametros']), digest, 'parâmetros congelados')
        ler_configuracao(config['parametros'])
    provenance = plan['proveniencia']
    igual(sorted(provenance), ['configuracoes_congeladas','decisao','fontes','ids_aprovados'], 'campos de proveniência')
    igual(provenance['decisao'], DECISAO, 'autorização final')
    igual(provenance['ids_aprovados'], list(IDS), 'IDs aprovados')
    igual(provenance['configuracoes_congeladas'], True, 'congelamento')
    expected = set(anterior.FIXAS) | {f'{kind}_{i}' for i in IDS for kind in ('configuracao','avaliacao')}
    expected |= set(FIXAS) | {f'{kind}_video_{i}' for i in IDS for kind in ('configuracao','avaliacao','execucao')}
    igual(sorted(provenance['fontes']), sorted(expected), 'quarenta fontes')
    for name, source in provenance['fontes'].items():
        igual(sorted(source), ['arquivo','sha256'], 'campos de fonte')
        caminho_interno(source['arquivo'])
        digest = source['sha256']
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
            raise ValueError('SHA256 inválido.')
        fixed = FIXAS.get(name, anterior.FIXAS.get(name))
        if fixed: igual(source, dict(zip(('arquivo','sha256'), fixed)), 'fonte fixa ' + name)
    igual(sorted(plan['geracao']), sorted([*GERACAO, 'sha256']), 'campos de geração')
    for key, value in GERACAO.items(): igual(plan['geracao'][key], value, 'geração final')
    return plan


def set_to_list(value):
    return sorted(value)


def carregar_plano(blob):
    return validar_plano(carregar_json(blob))


def conferir_documentos(plan, documents):
    validar_plano(plan)
    sources = plan['proveniencia']['fontes']
    igual(sorted(documents), sorted(sources), 'cópias de origem final')
    for name, blob in documents.items(): igual(sha(blob), sources[name]['sha256'], 'hash ' + name)
    selected = anterior.carregar_plano(documents['origem_videos_selecao'])
    previous_names = selected['proveniencia']['fontes']
    anterior.conferir_documentos(selected, {n: documents[n] for n in previous_names})
    igual({n: sources[n] for n in previous_names}, previous_names, 'linhagem anterior')
    igual(plan['configuracoes'], selected['configuracoes'], 'configurações completas e linhagem')
    geometry = carregar_json(documents['origem_videos_final_limiarizacao'])
    igual(plan['videos'], geometry['videos'], 'geometria final original')
    igual(plan['alinhamento'], geometry['alinhamento'], 'alinhamento original')
    manifest = carregar_json(documents['execucao_videos_selecao'])
    for key, value in {'tipo':'videos_selecao_watershed','etapa':'selecao_videos','particao':'selecao',
                       'algoritmo':'watershed','situacao':'concluida','configuracoes_concluidas':5,
                       'quadros_por_configuracao':5850,'avaliacoes_concluidas':29250,'videos_concluidos':20,
                       'criterios':FIXOS['criterios'],'alinhamento_conferido':True,
                       'plano_sha256':FIXAS['origem_videos_selecao'][1]}.items():
        igual(manifest[key], value, 'seleção de vídeos concluída')
    folders = {e['configuracao_id']:e['pasta'] for e in manifest['execucoes']}
    totals = {r['configuracao_id']:r for r in _csv(documents['resumo_configuracoes_videos_selecao'])}
    video_rows = _csv(documents['resumo_por_video_videos_selecao'])
    igual(sorted(totals), sorted(IDS), 'resumos das cinco')
    igual(sorted((r['configuracao_id'],r['video_id']) for r in video_rows),
          sorted((i,v) for i in IDS for v in ('13','29','52','54')), 'vinte resumos de seleção')
    from scripts.watershed.executar_rodada import ordenar_por_f1
    ordered = [{k:'' if v is None else str(v) for k,v in row.items()} for row in ordenar_por_f1(list(totals.values()))]
    igual(_csv(documents['ranking_videos_selecao']), ordered, 'ranking de seleção')
    for row in [*totals.values(), *video_rows]: _conferir_metricas(row)
    for name in ('ranking_videos_selecao','resumo_configuracoes_videos_selecao','resumo_por_video_videos_selecao'):
        igual(manifest['saidas_sha256'][sources[name]['arquivo']], sources[name]['sha256'], 'resumo executado')
    for config in plan['configuracoes']:
        ident = config['id']
        for kind in ('configuracao','avaliacao','execucao'):
            name = f'{kind}_video_{ident}'
            igual(sources[name]['arquivo'], folders[ident] + '/' + kind + '.json', 'pasta de seleção de vídeos')
            igual(sources[name]['sha256'], manifest['saidas_sha256'][sources[name]['arquivo']], 'origem da configuração')
        igual(carregar_json(documents[f'configuracao_video_{ident}']), config, 'configuração executada')
        execution = carregar_json(documents[f'execucao_video_{ident}'])
        for key, value in {'situacao':'concluida','particao':'selecao','configuracao_id':ident,
                           'configuracao_sha256':config['parametros_sha256'],'quadros_concluidos':5850,
                           'plano_sha256':manifest['plano_sha256'],'batch':BATCH}.items():
            igual(execution[key], value, 'execução anterior')
        evaluation = carregar_json(documents[f'avaliacao_video_{ident}'])
        igual(evaluation['criterios'], FIXOS['criterios'], 'critérios anteriores')
        for row, metrics in [(totals[ident], evaluation['total']),
                *[(r, evaluation['por_video'][r['video_id']]) for r in video_rows if r['configuracao_id']==ident]]:
            expected = {k:'' if v is None else str(v) for k,v in colunas_metricas(metrics).items()}
            igual({k:row[k] for k in expected}, expected, 'avaliações e resumos anteriores')


def conferir_origens(plan, root):
    documents = {n:ler(root,s['arquivo'],s['sha256']) for n,s in plan['proveniencia']['fontes'].items()}
    conferir_documentos(plan, documents)
    igual(sha(ler(root,ARQUIVO)), plan['geracao']['sha256'], 'gerador final congelado')
    return documents


def construir_plano(raiz=RAIZ):
    documents = {n:ler(raiz,path,digest) for n,(path,digest) in FIXAS.items()}
    selected = anterior.carregar_plano(documents['origem_videos_selecao'])
    sources = deepcopy(selected['proveniencia']['fontes'])
    sources.update({n:dict(zip(('arquivo','sha256'),pair)) for n,pair in FIXAS.items()})
    manifest = carregar_json(documents['execucao_videos_selecao'])
    for entry in manifest['execucoes']:
        for kind in ('configuracao','avaliacao','execucao'):
            path = entry['pasta'] + '/' + kind + '.json'
            sources[f"{kind}_video_{entry['configuracao_id']}"] = {'arquivo':path, 'sha256':manifest['saidas_sha256'][path]}
    documents.update({n:ler(raiz,s['arquivo'],s['sha256']) for n,s in sources.items() if n not in documents})
    geometry = carregar_json(documents['origem_videos_final_limiarizacao'])
    plan = {**deepcopy(FIXOS),'configuracoes':deepcopy(selected['configuracoes']),
            'videos':deepcopy(geometry['videos']),'alinhamento':deepcopy(geometry['alinhamento']),
            'proveniencia':{'decisao':DECISAO,'ids_aprovados':list(IDS),'configuracoes_congeladas':True,'fontes':sources},
            'geracao':{**GERACAO,'sha256':sha(ler(raiz,ARQUIVO))},'regras':list(REGRAS)}
    conferir_documentos(plan, documents)
    return plan


if __name__ == '__main__':
    content = bytes_json(construir_plano())
    if PLANO.exists() and PLANO.read_bytes() != content:
        raise SystemExit('Plano existente diferente; não foi sobrescrito.')
    if not PLANO.exists(): PLANO.write_bytes(content)
    print(PLANO)
