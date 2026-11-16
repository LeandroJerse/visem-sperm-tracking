"""Recompute frame metrics from saved geometry and check frozen media hashes."""
import argparse
import json
from pathlib import Path
import numpy as np
from scripts.hibridos.executar_rodada import ROOT,save
from scripts.hibridos.rounds_limiarizacao import read,evidence_rows
from scripts.limiarizacao.executar_videos import hash_arquivo
from algoritmos.hibridos.treinamento import summarize
from scripts.analise.avaliacao_individuos import agregar


def audit(selection,stages=('selecao','final')):
    selection=Path(selection);result=read(selection/'resumo.json');count=0
    if 'selecao' in stages:
        for row in result['results']:
            frames=read(selection/f"predicoes_{row['id']}.json")
            assert len(frames)==60
            assert summarize(evidence_rows(frames))['aggregate']==row['aggregate'];count+=len(frames)
    summary={'selection_images':count,'stages':{}}
    for stage in stages:
        directory=ROOT/read(selection/f'videos_{stage}_concluidos.json')['directory'];saved=read(directory/'resumo.json');plan=read(directory/'plano.json')
        expected={v['video_id']:v['quantidade_quadros'] for v in plan['videos']};evaluated=0
        for model in saved['results']:
            all_evaluations=[]
            for video,n in expected.items():
                events=[]
                with (directory/f"predicoes_{model['id']}_video-{video}.jsonl").open(encoding='utf-8') as stream:
                    for index,line in enumerate(stream):
                        row=json.loads(line);assert row['video_id']==video and row['frame']==index
                        checked=evidence_rows([row])[0]['evaluation'];assert checked==row['evaluation'];events.append(checked)
                assert len(events)==n;assert agregar(events)==model['by_video'][video]
                all_evaluations.extend(events);evaluated+=len(events)
            assert agregar(all_evaluations)==model['aggregate']
            print(f'audit {stage} {model["id"]} verified',flush=True)
        media=read(directory/'midia.json')
        assert len(media)==len(saved['results'])*len(expected)
        for row in media:
            assert row['quantidade_quadros']==expected[row['video_id']]
            assert row['decodificacao_conferida']
            assert hash_arquivo(ROOT/row['arquivo'])==row['sha256']
        summary['stages'][stage]={'evaluations':evaluated,'media_files':len(media),'directory':str(directory.relative_to(ROOT)),
                                'verified_geometry_metrics':True,'verified_media_hashes':True}
    suffix='_'+stages[0] if len(stages)==1 else ''
    save(ROOT/f'analise/verificacao_fluxo_limiarizacao_hibrida{suffix}.json',summary)
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('selection',type=Path);parser.add_argument('--stage',choices=('selecao','final'))
    args=parser.parse_args();audit(args.selection,(args.stage,) if args.stage else ('selecao','final'))
