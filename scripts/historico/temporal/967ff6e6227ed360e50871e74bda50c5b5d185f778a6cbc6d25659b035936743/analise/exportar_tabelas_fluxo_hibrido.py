"""Write the classical summary/ranking CSV schema from hybrid aggregates."""
import argparse
import csv
from pathlib import Path
from scripts.hibridos.rounds_limiarizacao import read
from scripts.limiarizacao.reavaliar_selecao import _colunas_metricas,construir_ranking


def export(directory):
    directory=Path(directory);data=read(directory/'resumo.json');totals=[];videos=[]
    for row in data['results']:
        totals.append({'configuracao_id':row['id'],'quantidade_quadros':row['aggregate']['quantidade_quadros'],**_colunas_metricas(row['aggregate'])})
        for video,summary in row['by_video'].items():
            videos.append({'configuracao_id':row['id'],'video_id':video,'quantidade_quadros':summary['quantidade_quadros'],**_colunas_metricas(summary)})
    for name,rows in [('resumo_configuracoes',totals),('resumo_por_video',videos),('ranking',construir_ranking(totals))]:
        with (directory/f'{name}.csv').open('x',encoding='utf-8-sig',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    print(directory)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('directory',type=Path);export(parser.parse_args().directory)
