"""Build defense evidence and report from frozen experimental outputs."""
import json
from pathlib import Path
from html import escape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
import fitz

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'analise/defesa_20261123'
OUT.mkdir(exist_ok=True)
rows = json.loads((ROOT/'analise/sintese_global_20261028/evidencias.json').read_text(encoding='utf-8'))['rows']
final = sorted([r for r in rows if r['phase']=='final'], key=lambda r:r['metric']['f1'], reverse=True)
for r in final:
    m=r['metric']
    assert abs(m['f1']-2*m['tp']/(2*m['tp']+m['fp']+m['fn']))<1e-12
fmt=lambda n:f'{n:.3f}'.replace('.',',')
sources = ['analise/sintese_global_20261028/analise_global.md', 'analise/sintese_global_20261028/evidencias.json', 'analise/analise_geometria_20261116.md', 'analise/analise_rastreamento_20261116.md', 'analise/analise_yolo_round1_20261122.md', 'analise/conferencia_trackeval_20261122.md']
slides=[]
def add(title, body, note, source=0, chart=None):
    slides.append(dict(title=title,body=body,note=note,source=sources[source],chart=chart))
add('Detecção e rastreamento de espermatozoides', ['Comparação de métodos clássicos, híbridos e YOLO11s','Leandro Marques Gontijo Jersé, UFU','Material de apoio à defesa • 23/11/2026'], 'Apresentação do recorte experimental. Título acadêmico definitivo sujeito à confirmação do orientador.')
add('Sete sistemas, três famílias', ['Clássicos: limiarização, Blobs e Watershed','Híbridos: cada método clássico com filtro SVM próprio','Moderno: YOLO11s, com controle e duas variantes no round1'], 'Os três híbridos são independentes. Não há fusão entre famílias. A comparação principal usa as escolhas congeladas de cada sistema.')
add('Protocolo comum de avaliação', ['Indivíduos: classes 0 e 2 agrupadas','Pareamento exclusivo, IoU ≥ 0,50','Mesmos quadros, anotações e avaliador','Escolha na seleção, congelamento antes do painel final'], 'Uma troca de subtipo 0/2 com localização correta conta como acerto de indivíduo. Classe 1 é diagnóstico separado. F1 = 2TP/(2TP+FP+FN).')
add('Participantes e alcance do estudo', ['Treino: 9 participantes. Validação YOLO: 3','Seleção: 4 participantes. Painel final: outros 4','Todos os vídeos têm exposição histórica','Resultados finais descritivos, sem teste independente'], 'Treino: 11,15,19,21,22,23,35,36,60. Validação: 12,30,47. Seleção: 13,29,52,54. Final: 14,24,38,82. Quadros consecutivos não são amostras independentes.')
add('YOLO lidera o F1 agregado final', [], 'Painel comum antes da calibração geométrica. Não escolher retrospectivamente a melhor candidata pelo final. A limiarização clássica teve forte queda fora da seleção.', chart={'categories':[r['system'] for r in final],'series':[{'name':'F1 micro','values':[r['metric']['f1'] for r in final],'fill':'#176B87'}]})
add('A média por participante muda a liderança', ['F1 micro: YOLO 0,812 e Blobs híbrido 0,782','F1 macro: YOLO 0,708 e Blobs híbrido 0,767','YOLO supera Blobs híbrido em 2 dos 4 participantes','IC95% exploratório da diferença micro: [−0,200; 0,081]'], 'Micro soma contagens; macro calcula a média dos F1 por participante. O intervalo inclui zero. Não afirmar superioridade estatística ou estabilidade universal.')
add('O ranking também muda entre painéis', ['Seleção: Blobs clássico 0,669, YOLO 0,639','Final: YOLO 0,812, Blobs clássico 0,497','Limiarização clássica: 0,257 na seleção e 0,020 no final','A escolha congelada permanece mesmo quando falha'], 'A mudança de ranking evidencia heterogeneidade entre participantes. Seleção é usada na escolha, portanto não é teste independente. Não substituir a escolha por máximos históricos do final.')
add('Pequenos continuam sendo a principal lacuna', ['Watershed clássico: 445/2.936 ocorrências localizadas','Blobs clássico: 27/2.936. Blobs híbrido: 2/2.936','YOLO: 0/2.936, apesar do F1 agregado alto','Todos os pequenos finais pertencem ao participante 82'], 'Ocorrências por quadro, não células únicas. 445/2936 corresponde a aproximadamente 15,2%. Cobertura de subtipo não equivale a F1 de subtipo. Não atribuir FP binários a classes que o detector não prevê.')
add('Calibração melhora a concordância das caixas', ['Etapa separada, aplicada às predições salvas','YOLO: F1 final 0,812 para 0,866','Blobs híbrido: 0,782 para 0,805','A cobertura final dos pequenos permanece igual'], 'Condições a=1,0, 0,5 e 0,0. Regra anterior exigia aumento de F1 sem reduzir pequenos na seleção. YOLO e Blobs adotaram a=0,5. Não adiciona detecções e não integra o ranking original dos sete sistemas.',2)
add('Round1 não promoveu novas candidatas', ['Seleção: controle 0,639, aumento 0,524, duas classes 0,592','Final: controle 0,812, aumento 0,712, duas classes 0,762','r1c02: 115 épocas. r1c03: 120 épocas','Uma execução por condição, sem novos parâmetros'], 'Melhores épocas 65 e 70. Os contrastes alteram blocos de fatores, não isolam cada componente. O controle foi mantido antes de avaliar as candidatas no final. As três condições têm zero pequenos localizados no final.',4)
add('Rastreamento com configurações congeladas', ['YOLO calibrado + t06: HOTA 0,577, IDF1 0,770','Blobs híbrido calibrado + t05: HOTA 0,495, IDF1 0,642','Oráculo de caixas anotadas + t03: HOTA 0,992','O contraste aponta forte restrição associada à detecção'], 'Oráculo é teto diagnóstico e não concorrente implantável. Há falhas de associação: YOLO produz 369 trajetórias para 232 identidades anotadas. TrackEval conferiu 48 casos, com uma diferença numérica CLEAR na seleção e coincidência no final.',3)
add('Comparação justa exige limites explícitos', ['Clássicos usam parâmetros selecionados','Híbridos usam SVM e 133 quadros de 9 participantes no ciclo recente','YOLO usa pré-treino, 1.312 imagens e 444 de validação','Comparamos sistemas completos, com orçamentos distintos'], 'Não atribuir causalmente a diferença só à arquitetura. Não há benchmark uniforme de tempo, memória ou energia para declarar melhor eficiência. A validação cruzada do YOLO não foi executada.')
add('Conclusões sustentadas pelos dados', ['YOLO tem o maior F1 agregado no painel final','Blobs híbrido tem a maior média por participante','Geometria explica parte do erro, sem resolver perdas','Pequenos e generalização permanecem em aberto'], 'Não reivindicar uso clínico. A contribuição é a comparação rastreável, a decomposição de erros e a análise conjunta de detecção e rastreamento. Novos dados e medidas cinemáticas são trabalhos futuros.')
add('Evidências para a banca', ['Predições, contagens e escolhas congeladas preservadas','Round1 com PDF, galeria e inspeção visual documentados','Monografia com método, resultados e limitações','Relatório complementar reúne tabelas e respostas à banca'], 'Fontes locais: '+ '; '.join(sources)+'. Escopo experimental concluído não equivale a aceite acadêmico. Galeria teve teste interativo bloqueado no ambiente, sem impedir inspeção das imagens salvas.')
(OUT/'slides.json').write_text(json.dumps(slides,ensure_ascii=False,indent=2),encoding='utf-8')
styles=getSampleStyleSheet()
styles['BodyText'].fontSize=10
styles['BodyText'].leading=15
story=[]
md=['# Relatório comparativo para a defesa do TCC','23/11/2026. Síntese de evidências existentes, sem novos experimentos.']
def paragraph(text,style='BodyText'):
    story.append(Paragraph(escape(text),styles[style])); story.append(Spacer(1,8))
paragraph('Relatório comparativo para a defesa do TCC','Title')
paragraph(md[1])
paragraph('Parecer: há base para comparar os sete sistemas no protocolo comum. YOLO lidera o F1 micro final e Blobs híbrido lidera o macro. Essa diferença não demonstra superioridade geral, e nenhum dos dois resolve a cobertura dos pequenos.')
for index in [1,2,3]:
    s=slides[index]; paragraph(s['title'],'Heading2')
    txt='. '.join(s['body'])+'. '+s['note']; paragraph(txt); md.extend(['## '+s['title'],txt])
story.append(PageBreak())
paragraph('Resultados do painel comum','Heading1')
data=[['Sistema','Precisão','Revocação','F1 micro','F1 macro','Pequenos']]
for r in final:
    m=r['metric']; c=r['coverage']['2']; data.append([r['system'],fmt(m['precisao']),fmt(m['recall']),fmt(m['f1']),fmt(r['macro_f1']),f"{c['localizadas']}/{c['anotacoes']}"])
table=Table(data,colWidths=[125,64,68,61,61,74],repeatRows=1)
table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#17324D')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTSIZE',(0,0),(-1,-1),9),('BOTTOMPADDING',(0,0),(-1,-1),9),('TOPPADDING',(0,0),(-1,-1),9),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.whitesmoke,colors.white])]))
story.append(table)
md.extend(['## Resultados do painel comum','|'+'|'.join(data[0])+'|','|'+'|'.join(['---']*6)+'|']+['|'+'|'.join(r)+'|' for r in data[1:]])
for index in [5,6,7]:
    s=slides[index]; paragraph(s['title'],'Heading2'); txt='. '.join(s['body'])+'. '+s['note']; paragraph(txt); md.extend(['## '+s['title'],txt])
story.append(PageBreak())
for index in [8,9,10,11,12]:
    s=slides[index]; paragraph(s['title'],'Heading2'); txt='. '.join(s['body'])+'. '+s['note']; paragraph(txt); md.extend(['## '+s['title'],txt])
story.append(PageBreak())
paragraph('Perguntas prováveis da banca','Heading1')
qa=[('Qual algoritmo foi melhor?','No F1 agregado do painel comum, YOLO11s. Na média por participante, Blobs híbrido. Após calibração, YOLO alcança 0,866, em uma etapa distinta. Não há vencedor universal demonstrado.'),('Por que incluir um clássico com F1 de 0,020?','Porque a configuração foi escolhida antes do painel final. Substituí-la pelo máximo observado no final esconderia a falha de transferência e favoreceria retrospectivamente o método.'),('A comparação é justa com pré-treino no YOLO?','É comparável quanto aos dados de avaliação e métricas. Os orçamentos e formas de supervisão diferem, portanto a conclusão se refere a sistemas completos, não ao efeito isolado da arquitetura.'),('Os resultados mostram generalização?','Não. Os vídeos têm exposição histórica e o painel final possui quatro participantes. A diferença micro YOLO versus Blobs híbrido tem intervalo exploratório que inclui zero.'),('Podemos usar isso clinicamente?','O estudo não valida uso clínico nem calcula medidas cinemáticas. Cobertura dos pequenos e preservação de identidades ainda limitam a aplicação.'),('Todos os testes foram feitos?','O ciclo autorizado foi encerrado e auditado, incluindo inspeção visual e conferência TrackEval. Validação cruzada do YOLO e teste em participantes inéditos não foram executados. O teste interativo da galeria foi bloqueado pelo ambiente.')]
for q,a in qa: paragraph(q,'Heading3'); paragraph(a); md.extend(['### '+q,a])
paragraph('Fontes e rastreabilidade','Heading2')
for source in sources: paragraph(source); md.append('- '+source)
paragraph('Uso na defesa: apresentação sugerida de 12 a 15 minutos para o recorte comparativo. Confirmar título, duração e exigências de formato com o orientador. A redação final também mantém pendências bibliográficas Urbano/SVIA e decisão sobre declaração de IA.')
def footer(canvas,doc):
    canvas.setFont('Helvetica',9); canvas.drawString(42,25,'TCC - Comparação de sistemas - 23/11/2026'); canvas.drawRightString(553,25,str(doc.page))
SimpleDocTemplate(str(OUT/'relatorio_comparativo.pdf'),rightMargin=42,leftMargin=42,topMargin=42,bottomMargin=45).build(story,onFirstPage=footer,onLaterPages=footer)
(OUT/'relatorio_comparativo.md').write_text('\n\n'.join(md),encoding='utf-8')
doc=fitz.open(OUT/'relatorio_comparativo.pdf')
renders=ROOT/'tmp/pdfs/defesa_20261123'; renders.mkdir(parents=True,exist_ok=True)
for i,p in enumerate(doc): p.get_pixmap(matrix=fitz.Matrix(1,1)).save(renders/f'report_{i+1}.png')
print(json.dumps({'report_pages':len(doc),'slides':len(slides),'output':str(OUT)}))
