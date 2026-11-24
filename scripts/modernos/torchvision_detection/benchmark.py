"""Inference cost of the three frozen modern detectors on the same device (plan section 6).

Protocol: the 60 selection images preloaded in memory (disk read excluded),
batch 1, frozen confidence of each model, 10 warm-up passes and 3 measured
repetitions over the 60 images. Each measurement covers pre-processing,
host->device transfer, forward and post-processing up to project rows, with
CUDA synchronized before and after. Throughput is derived from the total
measured time at batch 1 and is not maximum capacity. No confidence change.

Usage: python -m scripts.modernos.torchvision_detection.benchmark
"""
import importlib
import importlib.metadata
import platform
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from scripts.modernos.yolo.dataset import INVENTORY, ROOT, digest, read, save

WARMUP, REPETITIONS, BATCH = 10, 3, 1
OUTPUT = ROOT / 'resultados/modernos/comparacao_modernos/round0'
YOLO_WEIGHTS = ROOT / 'algoritmos/modernos/yolo/modelos/round0/batch__20261026T190240706779Z/treino/weights/best.pt'


def latency_statistics(seconds: list, total_seconds: float) -> dict:
    values = np.asarray(seconds) * 1000
    return dict(measurements=len(values), median_ms=float(np.median(values)), p95_ms=float(np.percentile(values, 95)),
                mean_ms=float(values.mean()), min_ms=float(values.min()), max_ms=float(values.max()),
                throughput_fps_batch1=len(values) / total_seconds, total_measured_seconds=total_seconds)


def load_images() -> list:
    from scripts.temporais.frames import clear_cache, read_window
    images = []
    for sample in read(INVENTORY)['samples']:
        if sample['split'] == 'selection':
            frames, local, _ = read_window(sample, 1)
            images.append((sample['id'], frames[local].copy()))
    clear_cache()
    if len(images) != 60:
        raise ValueError('benchmark expects the 60 selection images')
    return images


def measure(predict, images: list) -> dict:
    import torch
    for index in range(WARMUP):
        predict(images[index % len(images)][1])
    torch.cuda.synchronize()
    seconds, total = [], 0.
    for _ in range(REPETITIONS):
        for _, image in images:
            torch.cuda.synchronize()
            start = time.perf_counter()
            predict(image)
            torch.cuda.synchronize()
            elapsed = time.perf_counter() - start
            seconds.append(elapsed)
            total += elapsed
    return latency_statistics(seconds, total)


def systems() -> list:
    """(name, weights, confidence, loader) frozen before the benchmark."""
    cycle = read(OUTPUT / 'congelamento_ciclo.json')
    yolo_confidence = read(Path(cycle['control_batch']) / 'congelamento.json')['confidence']
    result = [('yolo11s', YOLO_WEIGHTS, yolo_confidence, 'algoritmos.modernos.yolo.detector')]
    for model, entry in cycle['models'].items():
        plan = read(Path(entry['selection_batch']) / 'plano.json')
        weights = Path(plan['weights'])
        if digest(weights) != entry['weights_sha256']:
            raise ValueError('weights changed after freeze')
        result.append((model, weights, entry['confidence'], f'algoritmos.modernos.{model}.detector'))
    return result


def run() -> Path:
    import torch
    images = load_images()
    results = []
    for name, weights, confidence, module_name in systems():
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
        module = importlib.import_module(module_name)
        detector = module.Detector(weights) if name != 'yolo11s' else module.Detector(weights, device='0')
        stats = measure(lambda image: detector.predict(image, confidence), images)
        model = detector.model.model if name == 'yolo11s' else detector.model
        results.append(dict(model=name, weights=str(weights), weights_sha256=digest(weights),
                            weights_file_mb=weights.stat().st_size / 2**20, confidence=confidence,
                            parameters=sum(p.numel() for p in model.parameters()),
                            peak_cuda_memory_allocated_mb=torch.cuda.max_memory_allocated() / 2**20,
                            precision='float32', inference=getattr(module, 'INFERENCE', None), **stats))
        del detector, model
    versions = {n: importlib.metadata.version(n) for n in ('torch', 'torchvision', 'ultralytics', 'numpy', 'opencv-python')}
    report = dict(protocol=dict(images='60 imagens de selecao em memoria', batch=BATCH, warmup=WARMUP, repetitions=REPETITIONS,
                                boundary='imagem BGR em memoria -> pre-processamento, transferencia, forward, '
                                         'pos-processamento ate linhas do projeto; leitura de disco excluida; CUDA sincronizado',
                                throughput_note='throughput batch 1 derivado do tempo medido; nao e capacidade maxima',
                                environment_note='GPU de desktop com outros processos graficos ativos; medicao nao isolada'),
                  hardware=dict(gpu=torch.cuda.get_device_name(0), cuda=torch.version.cuda,
                                cudnn=torch.backends.cudnn.version(), cpu=platform.processor(), host=platform.node()),
                  versions=versions, results=results, measured_at=datetime.now(timezone.utc).isoformat(),
                  code_sha256=digest(Path(__file__)))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    destination = OUTPUT / f'benchmark_{datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")}.json'
    save(destination, report)
    print(destination)
    return destination


if __name__ == '__main__':
    run()
