"""Execute the frozen six-frame diagnostic; no parameter search or model fitting."""
from dataclasses import asdict, replace
from pathlib import Path
import json
import hashlib
from time import perf_counter

import cv2
import numpy as np

from algoritmos.classicos.limiarizacao import detectar
from algoritmos.classicos.limiarizacao_hibrida import SegmentationConfig, inspect_image, classify_candidates
from algoritmos.classicos.svm_limiarizacao import label_candidates, load_model
from scripts.analise.avaliacao_deteccao import Objeto, avaliar as evaluate_classes
from scripts.analise.avaliacao_individuos import avaliar, agregar
from scripts.limiarizacao.hibrido import load_sample, read_manifest, write_json, write_inspection, aggregate_classes


def draw(image, boxes, title):
    panel = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR) if image.ndim == 2 else image.copy()
    colors = [(0, 220, 0), (0, 140, 255), (255, 140, 0)]
    for box in boxes:
        x, y, w, h, label = box
        cv2.rectangle(panel, (int(x), int(y)), (int(x+w), int(y+h)), colors[int(label)], 1)
    panel = cv2.copyMakeBorder(panel, 30, 0, 0, 0, cv2.BORDER_CONSTANT)
    cv2.putText(panel, title, (8, 21), cv2.FONT_HERSHEY_SIMPLEX, .5, (255, 255, 255), 1)
    return panel


def main():
    directory = Path(__file__).resolve().parent
    root = directory.parents[2]
    output = root/'resultados/frame-to-frame/limiarizacao_svm/round0/inspecao'
    output.mkdir(parents=True, exist_ok=False)
    _, samples = read_manifest(directory/'manifest.json')
    planned = [('11', 0), ('12', 200), ('19', 0), ('21', 0), ('23', 0), ('36', 1300)]
    configs = {name: SegmentationConfig.from_dict(json.loads((directory/f'{name}.json').read_text()))
               for name in ('h01', 'h02')}
    configs.update(h03=replace(configs['h02'], gaussian_size=3),
                   h04=replace(configs['h02'], background_size=31))
    write_json(output/'plan.json', {'frames': planned, 'configurations': {k: asdict(v) for k, v in configs.items()},
                                  'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                                  'scope': 'Diagnostic only. Includes previously exposed validation frame 12/200. No tuning.'})
    model = load_model(output.parent/'train_h02/model')
    records = []
    for video, frame in planned:
        sample = next(s for s in samples if s['video_id'] == video and s['frame'] == frame)
        image, annotations, source = load_sample(sample)
        baseline = detectar(image, configs['h01'].base)
        for name in ('h00', 'h01', 'h02', 'h03', 'h04', 'h02_svm'):
            started = perf_counter()
            inspection = inspect_image(image, configs['h02' if name == 'h02_svm' else 'h01' if name == 'h00' else name])
            result = baseline if name == 'h00' else classify_candidates(inspection, model if name == 'h02_svm' else None)
            if name == 'h01':
                assert result.deteccoes == baseline.deteccoes, 'h00/h01 differ'
            assert np.isfinite(inspection.features).all()
            folder = output/name/f'{video}_frame_{frame}'
            write_inspection(folder, inspection, result)
            objects = [Objeto(i, int(d.classe), d.caixa.x, d.caixa.y, d.caixa.largura, d.caixa.altura)
                       for i, d in enumerate(result.deteccoes)]
            assignments = label_candidates(inspection, annotations)
            record = {'configuration': name, 'video_id': video, 'frame': frame, 'split': sample['split'],
                      'source': source, 'groups': avaliar(annotations, objects),
                      'classes': evaluate_classes(annotations, objects),
                      'seconds_including_io': perf_counter()-started}
            write_json(folder/'evaluation.json', record)
            write_json(folder/'assignments.json', assignments)
            write_json(folder/'annotations.json', [asdict(a) for a in annotations])
            # Read object geometry from the source boxes to avoid assumptions about Objeto field names.
            from scripts.limiarizacao.inspecionar_imagem import ler_anotacoes
            rows = ler_anotacoes(sample['annotation'].read_bytes())
            height, width = image.shape[:2]
            annotation_boxes = []
            for row in rows:
                w, h = row['caixa_largura_norm']*width, row['caixa_altura_norm']*height
                annotation_boxes.append((row['caixa_centro_x_norm']*width-w/2,
                                         row['caixa_centro_y_norm']*height-h/2, w, h, row['classe']))
            detection_boxes = [(d.caixa.x, d.caixa.y, d.caixa.largura, d.caixa.altura, int(d.classe)) for d in result.deteccoes]
            panels = [draw(image, annotation_boxes, f'{video}/{frame} annotations'),
                      draw(image, detection_boxes, f'{name} predictions'),
                      draw(inspection.masks['final'], [], 'Final mask')]
            success, png = cv2.imencode('.png', np.hstack(panels))
            assert success
            (folder/'comparison.png').write_bytes(png.tobytes())
            records.append(record)
        print(f'Completed {video}/{frame}', flush=True)
    summary = {}
    for name in ('h00', 'h01', 'h02', 'h03', 'h04', 'h02_svm'):
        rows = [r for r in records if r['configuration'] == name]
        summary[name] = {'groups': agregar([r['groups'] for r in rows]),
                         'per_class': aggregate_classes([r['classes'] for r in rows])}
    write_json(output/'report.json', {'frames': 6, 'evaluations': len(records), 'h00_h01_equal': True,
                                     'summary': summary, 'scope': 'Diagnostic, not independent performance estimate'})
    write_json(output/'completion.json', {'status': 'completed', 'files_sha256': {
        p.relative_to(output).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in output.rglob('*') if p.is_file()}})


    from scripts.analise.relatorio_limiarizacao_svm import generate_report
    print(f"PDF: {generate_report(output.parent)}", flush=True)


if __name__ == '__main__':
    main()
