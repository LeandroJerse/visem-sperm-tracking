"""Reevaluate stored Blobs predictions without inference or training."""
from pathlib import Path
from scripts.hibridos.ciclo_blobs_escalas import ROOT,read,save,digest,stamp
from scripts.analise.metricas_classe0 import reconstruct,summarize
from scripts.analise.relatorio_classe0 import report


def run():
    base=ROOT/'resultados/frame-to-frame/blobs_hibrido';index=base/'reavaliacao_classe0.json'
    if index.exists():raise FileExistsError(index)
    names=['ciclo_recuperacao_aninhada','round1_negativos_revisados','round2_cortes_recuperacao','round3_preservacao_base','round4_rbf','round5_rbf']
    batches=[ROOT/read(base/(n+'.json'))['batch'] for n in names]
    directory=base/'reavaliacao_classe0'/stamp();directory.mkdir(parents=True)
    sections=[];inputs={};summary_rows=[]
    for number,batch in enumerate(batches):
        paths=sorted(batch.glob('predicoes_oof_*.json'))
        if not paths:
            for trial in read(batch/'selecao_interna.json').get('final_trials',[]):
                pass
        results=[]
        for path in paths:
            rows=reconstruct(read(path));summary=summarize(rows);identity=path.stem.removeprefix('predicoes_oof_')
            save(directory/f'round{number}_{identity}.json',rows);inputs[str(path.relative_to(ROOT))]=digest(path)
            results.append({'id':identity,'summary':summary})
        if results:sections.append({'title':f'Round{number} histórico — reavaliação OOF','description':'Predições já salvas; nova métrica, sem novos treinos. Comparar somente dentro do mesmo painel de 133 quadros.', 'results':results})
    external=[];reference=None
    for path in [batches[-1]/'predicoes_r5c01.json',*sorted(batches[0].glob('predicoes_s*.json'))]:
        raw=read(path);identity={(r['video_id'],r['frame']):r['annotations'] for r in raw}
        if reference is not None:assert identity==reference
        reference=identity;rows=reconstruct(raw);label=path.stem.removeprefix('predicoes_')
        save(directory/f'externo_{label}.json',rows);inputs[str(path.relative_to(ROOT))]=digest(path)
        external.append({'id':label,'summary':summarize(rows)})
    sections.append({'title':'Mesmo painel externo: híbrido e clássicos','description':'45 quadros de 12/30/47; dados historicamente observados, sem escolha de parâmetros pelo painel.','results':external})
    result={'title':'Blobs — reavaliação estrita da classe 0','sections':sections,'decision_text':'Mudança de objetivo aprovada pelo pesquisador. Não comparar estes F1 diretamente com o antigo F1 agrupado 0/2.', 'notes':['Mesmas caixas e classes originais; pareamento refeito pelo avaliador clássico. Base, resultados e modelos antigos preservados.','Saídas antigas sem arquivo de predições OOF não foram reconstruídas por treinamento. A lista de fontes em plano.json delimita a cobertura.'],'participant_result':external[0]['summary']}
    save(directory/'plano.json',{'inputs':inputs,'inference_executed':False,'training_executed':False});save(directory/'resumo.json',result);report(directory)
    assert all(digest(ROOT/p)==h for p,h in inputs.items())
    save(index,{'batch':str(directory.relative_to(ROOT))});save(directory/'verificacao.json',{'sources_unchanged':True,'external_samples_identical':45})
    print('REEVALUATION',directory,flush=True)
    for r in external:print(r['id'],r['summary']['aggregate']['principal']['por_classe']['0'],flush=True)
    return directory


if __name__=='__main__':run()
