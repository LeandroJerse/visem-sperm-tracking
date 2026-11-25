"""Raw detections of a fold's chosen candidate, cached per (system, fold, k, participant, frame set).

Raw = boxes (XYWH px), native labels and scores before the threshold:
classic -> all detections, no score; hybrid -> all proposals with SVM margin
(threshold and NMS applied later); network -> detections at floor 0.01.
Networks run in `.venv-yolo` (GPU); classic/hybrid in `.venv` (CPU, parallel).
Annotations are never read here.
"""
import argparse
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import joblib
import numpy as np

from scripts.comparacao_justa import dados, plano

ROOT = dados.ROOT
TRAINING = plano.OUTPUT / 'treino'
RAW = dados.CACHE / 'brutos'
NETWORK_FLOOR = 0.01
NETWORK_MODULES = {'yolo11s': 'algoritmos.modernos.yolo.detector', 'faster_rcnn': 'algoritmos.modernos.faster_rcnn.detector',
                   'ssdlite_mobilenet': 'algoritmos.modernos.ssdlite_mobilenet.detector'}


def selection(system: str, fold: int) -> dict:
    return json.loads((TRAINING / system / f'fold{fold}' / 'selecao.json').read_text(encoding='utf-8'))


def frame_list(participant: str, frame_set: str) -> list:
    return dados.sampled_frames(participant) if frame_set == 'sampled' else dados.annotated_frames(participant)


def raw_path(system: str, fold: int, k: int, participant: str, frame_set: str) -> Path:
    return RAW / system / f'fold{fold}' / f'k{k}' / f'{participant}__{frame_set}.joblib'


class Runner:
    def __init__(self, system: str, fold: int):
        plan = plano.load()
        self.system, self.fold, self.spec = system, fold, plan['systems'][system]
        self.kind = self.spec['kind']
        chosen = selection(system, fold)['chosen']
        if self.kind == 'classic':
            from algoritmos.comparacao_justa import classico
            config = next(c for c in self.spec['candidates'] if c['id'] == chosen['candidate'])['config']
            self.detect = lambda image: (*classico.detect(image, config), None)
        elif self.kind == 'hybrid':
            from algoritmos.comparacao_justa import hibrido
            model = joblib.load(ROOT / chosen['model'])
            proposal = self.spec['proposal']

            def detect(image):
                record = hibrido.make_record(image, proposal)
                return record['boxes'], np.zeros(len(record['boxes']), int), hibrido.scores(record, model)
            self.detect = detect
        else:
            import importlib
            module = importlib.import_module(NETWORK_MODULES[system])
            detector = module.Detector(ROOT / chosen['weights'])

            def detect(image):
                output = detector.predict(image, NETWORK_FLOOR)
                return (np.asarray(output['boxes'], float).reshape(-1, 4), np.zeros(len(output['boxes']), int),
                        np.asarray(output['scores'], float))
            self.detect = detect

    def run(self, k: int, participant: str, frame_set: str) -> str:
        target = raw_path(self.system, self.fold, k, participant, frame_set)
        if target.is_file():
            return 'cached'
        plan = plano.load()
        if frame_set == 'all' and participant not in plan['folds'][self.fold]['test'] + plan['folds'][self.fold]['validation']:
            raise ValueError('full-video detection only for validation/test participants of the fold')
        images = dados.frames(participant, k)
        output, started = [], time.perf_counter()
        for frame in frame_list(participant, frame_set):
            boxes, labels, scores = self.detect(np.ascontiguousarray(images[frame]))
            output.append(dict(frame=frame, boxes=np.asarray(boxes, np.float32), labels=np.asarray(labels, np.int8),
                               scores=None if scores is None else np.asarray(scores, np.float32)))
        seconds = time.perf_counter() - started
        target.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(dict(system=self.system, fold=self.fold, k=k, participant=participant, frame_set=frame_set,
                         seconds=seconds, frames=output), target.with_suffix('.tmp'))
        target.with_suffix('.tmp').replace(target)
        return f'built {len(output)} frames {seconds:.0f}s'


def _cpu_job(arguments):
    system, fold, k, participant, frame_set = arguments
    return Runner(system, fold).run(k, participant, frame_set)


def run_jobs(jobs: list, workers: int):
    """jobs: (system, fold, k, participant, frame_set). Networks sequential on GPU, others in a process pool."""
    plan = plano.load()
    gpu = [j for j in jobs if plan['systems'][j[0]]['kind'] == 'network']
    cpu = [j for j in jobs if plan['systems'][j[0]]['kind'] != 'network']
    if cpu:
        with ProcessPoolExecutor(workers) as pool:
            for job, status in zip(cpu, pool.map(_cpu_job, cpu)):
                print('raw', job, status, flush=True)
    runners = {}
    for job in gpu:
        system, fold, k, participant, frame_set = job
        if raw_path(*job).is_file():
            continue
        runner = runners.get((system, fold)) or Runner(system, fold)
        runners = {(system, fold): runner}
        print('raw', job, runner.run(k, participant, frame_set), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', required=True, help='JSON file with a list of [system, fold, k, participant, frame_set]')
    parser.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2) - 4))
    args = parser.parse_args()
    run_jobs([tuple(j) for j in json.loads(Path(args.jobs).read_text(encoding='utf-8'))], args.workers)


if __name__ == '__main__':
    main()
