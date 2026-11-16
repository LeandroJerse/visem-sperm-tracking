"""Bounded train-only contrasts after independent blobs round1."""
from copy import deepcopy
from scripts.hibridos.plano_limiarizacao import choose

PURPOSES = {
    2: 'Propostas pequenas: reduzir apenas a área mínima, mantendo a margem e o SVM selecionados no round1.',
    3: 'Aparência: comparar atributos compactos/HOG e SVM linear/RBF com o mesmo gerador.',
    4: 'Aceitação: variar apenas o corte da margem de decisão SVM com o gerador e atributos fixos.',
    5: 'Congelamento: reproduzir treinamento, caixas e classes da configuração escolhida, sem nova busca.',
}

def candidates(number, previous):
    if number not in PURPOSES:raise ValueError('expected rounds2-5')
    base=deepcopy(previous);items=[base]
    if number==2:
        for area in (8,16,24):
            if area==base['config']['classic']['parametros']['area_minima']:continue
            item=deepcopy(base);item['config']['classic']['parametros']['area_minima']=area;items.append(item)
    elif number==3:
        for features,kernel,c in [('compact','linear',1.),('compact','rbf',1.),('compact','rbf',10.),('hog','linear',1.),('hog','rbf',1.)]:
            option={'features':features,'kernel':kernel,'C':c}
            if option==base['options']:continue
            item=deepcopy(base);item['options']=option;items.append(item)
    elif number==4:
        for offset in (-.75,-.5,-.25,.25,.5,.75):
            item=deepcopy(base);item['threshold']=base['threshold']+offset;items.append(item)
    for index,item in enumerate(items,1):item['id']=f'r{number}c{index:02d}'
    return items
