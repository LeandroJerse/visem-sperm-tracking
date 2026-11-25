"""End-to-end latency per frame of every system's pipeline track (fold 1 models), same machine.

Boundary: frame window already in memory -> temporal aggregation (computed live
when k > 1) -> detection -> threshold/NMS -> geometry calibration. Disk reads
excluded. 60 frames (stride-10 frames of the fold-1 test videos, first 15 per
participant), 10 warm-up frames, 3 timed repetitions, batch 1, single process.
Networks measured on GPU (CUDA synchronized) and on CPU; classic/hybrid on CPU.
"""
import argparse
import json
import platform
import time
from datetime import datetime, timezone

import numpy as np

from scripts.comparacao_justa import dados, deteccao, estagio2, plano

OUTPUT = plano.OUTPUT / 'custo'
FOLD = 1


def frames_for_benchmark() -> list:
    fold = plano.load()['folds'][FOLD]
    return [(p, f) for p in fold['test'] for f in dados.sampled_frames(p)[:15]]


def build(system: str, device: str):
    runner = deteccao.Runner(system, FOLD)
    if runner.kind == 'network' and device == 'cpu':
        import importlib
        module = importlib.import_module(deteccao.NETWORK_MODULES[system])
        chosen = deteccao.selection(system, FOLD)['chosen']
        detector = module.Detector(dados.ROOT / chosen['weights'], device='cpu')

        def detect(image):
            output = detector.predict(image, deteccao.NETWORK_FLOOR)
            return np.asarray(output['boxes'], float).reshape(-1, 4), np.zeros(len(output['boxes']), int), np.asarray(output['scores'])
        runner.detect = detect
    return runner


def measure(system: str, device: str) -> dict:
    from algoritmos.temporal.agregacao import aggregate
    context = estagio2.system_context(system, FOLD)
    chosen = estagio2.read_json(estagio2.SELECTION_DIR / system / f'fold{FOLD}.json')
    setting = chosen['tracks']['pipeline']
    runner = build(system, device)
    synchronize = (lambda: __import__('torch').cuda.synchronize()) if device == 'cuda' else (lambda: None)
    items = []
    for participant, frame in frames_for_benchmark():
        raw = dados.frames(participant, 1)
        indices = dados.window_indices(frame, raw.shape[0], setting['k']) if setting['k'] > 1 else [frame]
        items.append(([np.ascontiguousarray(raw[i]) for i in indices], indices.index(frame)))

    def once(window, target):
        image = window[0] if len(window) == 1 else aggregate(window, target, dados.temporal_config(len(window)))[0]
        boxes, labels, scores = runner.detect(image)
        item = dict(frame=0, boxes=np.asarray(boxes, np.float32), labels=np.asarray(labels, np.int8),
                    scores=None if scores is None else np.asarray(scores, np.float32))
        return estagio2.finalize(context['kind'], item, setting['threshold'], context['nms'], setting['alpha'],
                                 chosen['reference_size'])
    for window, target in items[:10]:
        once(window, target)
    times = []
    for _ in range(3):
        for window, target in items:
            synchronize()
            started = time.perf_counter()
            once(window, target)
            synchronize()
            times.append((time.perf_counter() - started) * 1000)
    times = np.asarray(times)
    return dict(system=system, device=device, setting=setting, frames=len(items), repetitions=3,
                median_ms=float(np.median(times)), p95_ms=float(np.quantile(times, .95)), mean_ms=float(times.mean()),
                fps=float(1000 / times.mean()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--systems', required=True)
    parser.add_argument('--devices', default='cpu')
    args = parser.parse_args()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    environment = dict(python=platform.python_version(), processor=platform.processor(), machine=platform.machine())
    try:
        import torch
        environment.update(torch=torch.__version__, gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
                           cpu_threads=torch.get_num_threads())
    except ImportError:
        pass
    for system in args.systems.split(','):
        for device in args.devices.split(','):
            result = measure(system, device)
            result.update(environment=environment, created_at=datetime.now(timezone.utc).isoformat())
            (OUTPUT / f'{system}__{device}.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
            print(system, device, f"median {result['median_ms']:.1f} ms p95 {result['p95_ms']:.1f} ms", flush=True)


if __name__ == '__main__':
    main()
