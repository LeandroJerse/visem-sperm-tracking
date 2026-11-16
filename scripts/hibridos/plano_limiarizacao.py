"""Bounded, training-driven contrasts for rounds1-5."""
from copy import deepcopy

PURPOSES = {
    1: 'Geometria: variar somente a margem das caixas para melhorar o pareamento IoU.',
    2: 'Segmentação: testar área mínima, fechamento e método separadamente; preservar geometria selecionada.',
    3: 'Aparência: comparar atributos compactos/HOG e kernels linear/RBF com o mesmo gerador.',
    4: 'Aceitação: refinar o corte da margem SVM mantendo gerador, atributos e kernel.',
    5: 'Congelamento: refazer o ajuste selecionado e reproduzir caixas/classes sem nova busca.',
}


def candidates(number, previous):
    if number not in PURPOSES:raise ValueError('expected round1 through round5')
    base = deepcopy(previous)
    items = [base]
    if number == 1:
        for margin in (0,1,2,3,4,5):
            if margin != base['config'].get('margin',3):
                item=deepcopy(base);item['config']['margin']=margin;items.append(item)
    elif number == 2:
        for key,value in [('min_area',6),('min_area',24),('closing',0),('closing',5),('method','adaptive'),('method','otsu')]:
            item=deepcopy(base);item['config'][key]=value;items.append(item)
    elif number == 3:
        for features,kernel,c in [('compact','linear',1.),('compact','rbf',1.),('compact','rbf',10.),('hog','linear',.1),('hog','rbf',1.),('hog','rbf',10.)]:
            item=deepcopy(base);item['options']={'features':features,'kernel':kernel,'C':c};items.append(item)
    elif number == 4:
        for offset in (-.75,-.5,-.25,.25,.5,.75,1.):
            item=deepcopy(base);item['threshold']=base['threshold']+offset;items.append(item)
    for i,item in enumerate(items,1):item['id']=f'r{number}c{i:02d}'
    return items


def choose(rows):
    """Never consume external-panel scores; retain the control on exact ties."""
    if not rows or any(r.get('selection_split')!='train_oof' for r in rows):
        raise ValueError('selection requires train_oof evidence')
    return max(rows,key=lambda r:r['oof']['aggregate']['por_grupo']['individuos']['f1'])
