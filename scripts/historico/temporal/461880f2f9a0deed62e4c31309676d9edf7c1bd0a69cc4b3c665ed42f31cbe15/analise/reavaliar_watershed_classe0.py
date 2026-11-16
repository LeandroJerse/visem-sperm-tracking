"""Re-evaluate saved round0 predictions without training or changing originals."""
from scripts.hibridos.ciclo_watershed_classe0 import ROOT,BASE,read,save,digest,stamp
from scripts.analise.metricas_classe0 import reconstruct,summarize,metric
from scripts.analise.relatorio_watershed_classe0 import report
from scripts.analise.imagens_watershed_classe0 import generate

def run():
    previous=BASE/'round0/batch__20261005T192917175282Z'
    target=BASE/'reavaliacao_round0_classe0'/stamp();target.mkdir(parents=True)
    plan=read(previous/'plano.json');inputs={p.name:digest(p) for p in previous.glob('predicoes_*.json')}
    save(target/'plano.json',{'sources':plan['sources'],'inputs':inputs,'previous':str(previous.relative_to(ROOT)),'protocol':'original class 0, same-class IoU0.5'})
    external=[];internal=[]
    for name in inputs:
        rows=reconstruct(read(previous/name));save(target/name,rows)
        item={'id':name.removeprefix('predicoes_').removesuffix('.json'),'summary':summarize(rows)}
        (internal if 'oof' in name else external).append(item)
    save(target/'resumo.json',{'title':'Watershed | round0 reavaliado para classe 0','sections':[
        {'title':'OOF histórico — dois folds por participante','description':'Somente as predições históricas selecionadas estão disponíveis. Não representa nova seleção para classe 0.','results':internal},
        {'title':'Painel externo histórico — 45 quadros','description':'Cinco clássicos e SVM nos mesmos quadros. Nenhum treino executado nesta reavaliação.','results':external}],
        'notes':['Métrica estrita classe 0; classes1/2 separadas. Dados historicamente observados. O novo ciclo usará LOGO, portanto a diferença OOF também envolve protocolo de validação.'],
        'decision_text':'Preservar histórico e iniciar round1 com controle e candidato sob a mesma validação LOGO.',
        'participant_result':next(x['summary'] for x in external if x['id']=='SVM')})
    report(target);generate(target)
    for name,h in inputs.items():assert digest(previous/name)==h
    for path,h in plan['sources'].items():assert digest(path)==h
    save(target/'execucao.json',{'status':'completed','originals_unchanged':True,'training_executed':False})
    save(BASE/'reavaliacao_classe0.json',{'batch':str(target.relative_to(ROOT))})
    print([(x['id'],metric(x['summary'])['f1']) for x in external],flush=True)

if __name__=='__main__':run()
