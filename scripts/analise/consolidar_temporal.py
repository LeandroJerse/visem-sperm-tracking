"""Consolidate audited temporal experiments without training or inference."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / "tmp/matplotlib"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pypdfium2 as pdfium
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
from xml.sax.saxutils import escape

STEM = ROOT / "analise/conclusao_ciclo_temporal_20261018"
LABELS = {
    "limiarizacao_classico": "Limiarização clássica",
    "limiarizacao_hibrido": "Limiarização híbrida",
    "blobs_classico": "Blobs clássico",
    "blobs_hibrido": "Blobs híbrido",
    "watershed_classico": "Watershed clássico",
    "watershed_hibrido": "Watershed híbrido",
}
METHODS = {"k1": "1 frame", "nlm_k7": "NLM / 7", "aligned_median_k7": "Mediana alinhada / 7",
           "aligned_median_k9": "Mediana alinhada / 9", "extreme_k3": "Máximo / 3", "nlm_k9": "NLM / 9"}

def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def metrics(trial):
    a = trial["summary"]["aggregate"]
    m = a["por_grupo"]["individuos"]
    assert abs(m["f1"] - 2*m["tp"]/(2*m["tp"]+m["fp"]+m["fn"])) < 1e-12
    assert a["quantidade_quadros"] == 5910
    assert set(trial["summary"]["by_participant"]) == {"14", "24", "38", "82"}
    assert m["tp"] + m["fn"] == 159452
    assert a["cobertura_por_classe"]["2"]["anotacoes"] == 2936
    return {"id": trial["id"], **m, "coverage": a["cobertura_por_classe"],
            "seconds": trial["seconds"],
            "by_participant_f1": {k: v["por_grupo"]["individuos"]["f1"]
                                  for k, v in trial["summary"]["by_participant"].items()}}

def collect():
    index_path = ROOT / "resultados/ciclo_temporal_20261018.json"
    index = read(index_path)
    audits = read(ROOT / "analise/auditoria_ciclo_temporal.json")
    batches = {**index["rounds"], **index["panels"]}
    assert len(batches) == 60 and len(index["rounds"]) == 36
    assert all(audits[k]["status"] == "complete" for k in batches)
    provenance = {str(index_path): sha(index_path)}
    records = []
    for key, label in LABELS.items():
        batch = Path(index["panels"][key + "/final"])
        plan_path, summary_path = batch / "plano.json", batch / "resumo.json"
        plan, summary = read(plan_path), read(summary_path)
        winner = plan["freeze"]["winner"]
        selection_path = Path(index["panels"][key + "/selection"]) / "resumo.json"
        selection = read(selection_path)
        freeze_path = selection_path.parent / "congelamento.json"
        assert read(freeze_path)["winner"] == winner
        trials = {t["id"]: t for t in summary["trials"]}
        assert len(trials) == 2 and "k1" in trials and winner in trials
        alternative = next(k for k in trials if k != "k1")
        control, temporal = metrics(trials["k1"]), metrics(trials[alternative])
        sm = {t["id"]: t["summary"]["aggregate"]["por_grupo"]["individuos"]["f1"]
              for t in selection["trials"]}
        for path in (plan_path, summary_path, selection_path, freeze_path):
            provenance[str(path)] = sha(path)
        records.append({"track": key, "label": label, "batch": str(batch),
                        "frozen": winner, "control": control, "temporal": temporal,
                        "selected": metrics(trials[winner]),
                        "delta_final": temporal["f1"]-control["f1"],
                        "delta_selection": sm[alternative]-sm["k1"],
                        "selection_f1": sm,
                        "cost_ratio": temporal["seconds"]/control["seconds"],
                        "interval_95": summary["bootstrap"][alternative]["interval_95"]})
    galleries = read(ROOT / "analise/conferencia_links_galerias_temporais.json")
    assert set(batches) <= set(galleries)
    image_count = sum(galleries[key]["cards"] for key in batches)
    media = [p for key, b in index["panels"].items() for p in Path(b).glob("*.mp4")]
    assert len(media) == 96
    assert not [p for b in batches.values() for p in Path(b).glob("*.partial.mp4")]
    pages = sum(read(Path(batch) / "verificacao_pdf.json")["pages"] for batch in batches.values())
    return {"records": records, "batch_count": len(batches), "round_count": len(index["rounds"]),
            "video_count": len(media), "comparison_images": image_count, "batch_pdf_pages": pages,
            "training_fits": index["training_fits"], "source_sha256": provenance,
            "generator_sha256": sha(__file__), "metric": "grouped_individuals_0_2_iou_0.5",
            "interpretation": "Exploratory, historically exposed participants; frozen choices unchanged."}

def chart(records, destination, kind):
    fig, ax = plt.subplots(figsize=(10.5, 3.4))
    positions = np.arange(6)
    labels = ["Limiar\nclássico", "Limiar\nhíbrido", "Blobs\nclássico",
              "Blobs\nhíbrido", "Watershed\nclássico", "Watershed\nhíbrido"]
    if kind == "f1":
        for offset, field, name, color in [(-.18, "control", "Controle k=1", "#173e50"),
                                          (.18, "temporal", "Alternativa temporal", "#198b83")]:
            bars = ax.bar(positions+offset, [r[field]["f1"] for r in records], .34, label=name, color=color)
            ax.bar_label(bars, fmt="%.3f", fontsize=9, padding=3)
        ax.set_ylim(0,1)
        ax.set_ylabel("F1 de localização 0+2")
    elif kind == "small":
        bars = ax.bar(positions, [100*r["selected"]["coverage"]["2"]["recall"] for r in records], color="#198b83")
        ax.bar_label(bars, labels=[f'{r["selected"]["coverage"]["2"]["localizadas"]}/2.936' for r in records], fontsize=9, padding=4)
        ax.set_ylim(0, max(20, max(b.get_height() for b in bars)*1.3))
        ax.set_ylabel("Recall dos pequenos (%)")
    else:
        for offset, field, name, color in [(-.18, "delta_selection", "Seleção", "#173e50"),
                                          (.18, "delta_final", "Final", "#198b83")]:
            bars = ax.bar(positions+offset, [100*r[field] for r in records], .34, label=name, color=color)
            ax.bar_label(bars, fmt="%+.2f", fontsize=9, padding=3)
        ax.axhline(0, color="#687984", linewidth=.8)
        ax.set_ylabel("Delta F1 temporal - controle (p.p.)")
        ax.margins(y=.25)
    ax.set_xticks(positions, labels)
    ax.spines[["top","right"]].set_visible(False)
    ax.grid(axis="y", alpha=.18)
    ax.set_axisbelow(True)
    if kind != "small":
        ax.legend(loc="upper left", bbox_to_anchor=(0,1.18), ncol=2, frameon=False)
    fig.tight_layout()
    fig.savefig(destination, dpi=170)
    plt.close(fig)

def build_report(data):
    folder = Path(str(STEM))
    folder.mkdir(exist_ok=True)
    records = data["records"]
    for kind in ("f1", "small", "delta"):
        chart(records, folder / f"{kind}.png", kind)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="BodySmall", fontName="Helvetica", fontSize=9, leading=12,
                              textColor=colors.HexColor("#173e50"), spaceAfter=7))
    styles["Title"].textColor = colors.HexColor("#173e50")
    styles["Title"].fontSize = 22
    styles["Title"].leading = 26
    story = []
    def p(text):
        return Paragraph(text, styles["BodySmall"])
    def title(text, subtitle):
        story.extend([Paragraph(text, styles["Title"]), p(subtitle), Spacer(1,8)])
    def table(rows, widths):
        t = Table([[p(escape(str(c))) for c in row] for row in rows], colWidths=widths, repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#dbe9ed")),
                               ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f3f6f7")]),
                               ("VALIGN",(0,0),(-1,-1),"TOP"),("BOTTOMPADDING",(0,0),(-1,-1),3)]))
        story.append(t)
    title("Agregação temporal: conclusão do ciclo", "18-19/10/2026 | Três famílias, clássico e híbrido separados | round0 a round5")
    story.append(Image(str(folder/"f1.png"), width=700, height=227))
    rows = [["Pipeline", "F1 k=1", "F1 temporal", "Alternativa", "Escolha congelada"]]
    for r in records:
        rows.append([r["label"], f'{r["control"]["f1"]:.4f}', f'{r["temporal"]["f1"]:.4f}',
                     METHODS[r["temporal"]["id"]], METHODS[r["frozen"]]])
    table(rows, [165,85,85,190,190])
    story.append(Spacer(1,8))
    story.append(p("<b>Regra:</b> a escolha vem dos vídeos de seleção e foi congelada antes do painel final. "
                   "Uma alternativa melhor no final não substitui retrospectivamente a escolha. "
                   "Cada condição foi avaliada nos mesmos 5.910 quadros dos participantes 14, 24, 38 e 82."))
    story.append(PageBreak())
    title("Indivíduos pequenos: a limitação principal", "Cobertura da classe anotada 2, usando a escolha congelada de cada pipeline")
    story.append(Image(str(folder/"small.png"), width=700, height=227))
    rows = [["Pipeline", "Localizados classe 0", "Localizados classe 2", "TP / FP / FN (0+2)"]]
    for r in records:
        m=r["selected"]; c=m["coverage"]
        rows.append([r["label"], f'{c["0"]["localizadas"]:,} / 156.516'.replace(",","."),
                     f'{c["2"]["localizadas"]} / 2.936', f'{m["tp"]} / {m["fp"]} / {m["fn"]}'])
    table(rows,[180,170,155,210])
    story.append(Spacer(1,8))
    story.append(p("A classe 2 representa <b>1,84% das 159.452 ocorrências anotadas de indivíduos</b> e aparece "
                   "somente no participante 82 neste painel. São ocorrências por quadro, não indivíduos únicos. "
                   "O F1 agrupado alto pode coexistir com recall quase nulo dos pequenos."))
    story.append(p("Localização não exige acertar o subtipo 0/2: uma troca conta como TP de indivíduo e erro "
                   "de classificação. O Blobs híbrido tem saída binária de indivíduos, sem cabeça de subtipo; "
                   "não interpretar seu F1 agrupado como F1 de classificação da classe 0."))
    story.append(PageBreak())
    title("Ganho, estabilidade e custo", "Comparação pareada dentro de cada conjunto; seleção e final têm participantes diferentes")
    story.append(Image(str(folder/"delta.png"), width=700, height=227))
    rows = [["Pipeline", "Delta final (p.p.)", "IC exploratório 95% (p.p.)", "Custo temporal / k=1"]]
    for r in records:
        lo,hi=r["interval_95"]
        rows.append([r["label"], f'{100*r["delta_final"]:+.2f}',f'[{100*lo:+.2f}; {100*hi:+.2f}]',f'{r["cost_ratio"]:.1f}x'])
    table(rows,[180,150,235,150])
    story.append(Spacer(1,8))
    story.append(p("Intervalos: bootstrap de quatro participantes, 2.000 réplicas, seed 42. "
                   "São exploratórios e não comprovam generalização. Tempos incluem agregação e detecção, "
                   "medidos sob execução concorrente; excluem leitura/encode/relatórios e não são benchmark isolado."))
    story.append(p("Não atribuir diferenças entre clássico e híbrido exclusivamente ao SVM: são pipelines com "
                   "referências e propostas diferentes. Nos híbridos, a comparação também inclui modelos "
                   "treinados por condição sob o mesmo protocolo."))
    story.append(PageBreak())
    title("Método, validação e próximos experimentos", "Conclusão técnica do ciclo; avaliação científica permanece com o pesquisador")
    paragraphs = [
        "<b>Métrica:</b> classes 0+2 agrupadas, IoU >= 0,50, pareamento exclusivo que maximiza o número de pares "
        "e depois a soma de IoUs; F1 calculado das somas de TP/FP/FN. Aglomerados e classificação separados nos PDFs de lote.",
        "<b>Separação:</b> desenvolvimento 11,15,19,21,22,23,35,36,60; histórico 12,30,47; seleção 13,29,52,54; "
        "final 14,24,38,82. Normalização aprendida dentro de cada fold. Avaliação aninhada por participante, "
        "com shortlist previamente obtida no desenvolvimento: estimativa exploratória.",
        "<b>Treino:</b> 252 ajustes de pipeline no round4 e 972 no round5, total 1.224. "
        "K=1 reproduz o detector de referência na integração. Após o round4, o controle híbrido usa um frame "
        "com pesos treinados pelo protocolo do ciclo, não necessariamente os pesos históricos.",
        f'<b>Artefatos:</b> {data["round_count"]} rounds e {data["batch_count"]} lotes auditados; '
        f'{data["video_count"]} MP4, {data["comparison_images"]} imagens comparativas e {data["batch_pdf_pages"]} páginas dos PDFs de lote. '
        "Imagens e vídeos usam as predições salvas. Os originais não foram reanotados.",
        "<b>Verificação:</b> 59 testes de implementação aprovados; 720 casos comuns imagem/vídeo de seleção "
        "iguais; 1.650 controles repetidos k=1 iguais. Vídeos decodificados para conferir quantidade/FPS e "
        "amostras visuais inspecionadas. Galerias verificadas por manifesto/arquivos; interação no navegador não verificada.",
        "<b>Interpretação:</b> a limiarização clássica falha fortemente no final. O melhor F1 global não resolve "
        "a detecção dos pequenos. Alterações de contraste, escala das propostas e geometria das caixas são "
        "hipóteses para um próximo ciclo, não configurações ajustadas sobre este painel final.",
        "<b>Limites:</b> dados historicamente expostos, apenas quatro participantes finais, frames correlacionados, "
        "agregação offline que pode usar frames futuros; não há rastreamento nem prova de desempenho em dados inéditos.",
        "<b>Consulta:</b> resultados/ciclo_temporal_20261018.html reúne os PDFs, imagens e vídeos de todas as etapas. "
        "O JSON desta síntese registra métricas completas, caminhos e hashes das fontes. Metodologia e análise "
        "detalhada ficam em analise/metodologia_ciclo_temporal_20261018.md e analise/analise_temporal_round5_20261018.md.",
    ]
    for text in paragraphs:
        story.append(p(text))
        story.append(Spacer(1,5))
    def footer(canvas, doc):
        canvas.setFont("Helvetica",8)
        canvas.setFillColor(colors.HexColor("#526978"))
        canvas.drawString(40,20,"TCC | Ciclo temporal | F1 de localização de indivíduos 0+2")
        canvas.drawRightString(802,20,str(doc.page))
    SimpleDocTemplate(str(STEM.with_suffix(".pdf")), pagesize=landscape(A4),
                      rightMargin=40,leftMargin=40,topMargin=30,bottomMargin=35).build(story,onFirstPage=footer,onLaterPages=footer)
    document=pdfium.PdfDocument(str(STEM.with_suffix(".pdf")))
    assert len(document)==4, len(document)
    pages=[]
    for i,page in enumerate(document):
        path=folder/f"pagina_{i+1:02d}.png"
        page.render(scale=1.5).to_pil().save(path)
        pages.append({"path":str(path),"sha256":sha(path)})
    document.close()
    data["pdf_sha256"]=sha(STEM.with_suffix(".pdf"))
    data["rendered_pages"]=pages
    data["visual_review"]="pending"
    STEM.with_suffix(".json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    lines=["# Conclusão do ciclo temporal", "", "F1 de localização agrupada 0+2; escolhas congeladas na seleção.", "",
           "| Pipeline | k=1 | Temporal | Congelado |", "|---|---:|---:|---|"]
    for r in records:
        lines.append(f'| {r["label"]} | {r["control"]["f1"]:.6f} | {r["temporal"]["f1"]:.6f} | {METHODS[r["frozen"]]} |')
    lines.extend(["", "O recall dos pequenos permanece insuficiente. Dados historicamente expostos; "
                  "quatro participantes finais. Não usar o painel final para selecionar novas configurações.", "",
                  "[PDF de síntese](conclusao_ciclo_temporal_20261018.pdf)",
                  "[Índice completo](../resultados/ciclo_temporal_20261018.html)"])
    STEM.with_suffix(".md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    print(json.dumps({"pdf":str(STEM.with_suffix(".pdf")),"pages":len(pages),"records":len(records)}))

if __name__=="__main__":
    build_report(collect())

