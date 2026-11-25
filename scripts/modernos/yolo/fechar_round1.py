"""Close the existing round only after both planned trainings finish."""
import argparse
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


def require_ready(entries: dict):
    for condition in ('r1c02', 'r1c03'):
        if entries.get(condition, {}).get('status') != 'trained_pending_project_selection':
            raise ValueError('training is not complete: ' + condition)


def require_same_training(existing: dict, current: dict):
    for condition, entry in existing.items():
        if entry.get('panels') and entry.get('weights_sha256') != current.get(condition, {}).get('weights_sha256'):
            raise ValueError('existing panels belong to different weights: ' + condition)


def require_current_freeze(frozen: dict, f1: dict, batches: dict):
    from scripts.modernos.yolo.round1 import decide
    if (frozen.get('f1') != f1 or frozen.get('selection_batches') != batches
            or frozen.get('not_evaluated') or frozen.get('winner') != decide(f1)['winner']):
        raise ValueError('partial or stale round freeze; final evaluation refused')


def require_media(media: list, expected: dict):
    actual = {str(Path(m['path'])): m['frames'] for m in media}
    if len(actual) != len(media) or actual != expected:
        raise ValueError('missing, duplicated or incomplete planned video')


def preflight_index(index: dict, entries: dict):
    from scripts.modernos.yolo.dataset import read, digest
    require_same_training(index['conditions'], entries)
    for condition, entry in index['conditions'].items():
        for phase, location in entry.get('panels', {}).items():
            plan = read(Path(location) / 'plano.json')
            if (plan['weights_sha256'] != entries[condition]['weights_sha256']
                    or plan['condition'] != condition or plan['phase'] != phase):
                raise ValueError('existing panel provenance mismatch')
            if digest(Path(entries[condition]['weights'])) != entries[condition]['weights_sha256']:
                raise ValueError('training weights changed')


def preflight_freeze(index: dict, frozen: dict):
    from scripts.modernos.yolo.dataset import read
    from scripts.modernos.yolo.round1 import CONTROL
    batches = {CONTROL: index['control']['panels']['selection']}
    batches.update({c: index['conditions'][c]['panels']['selection'] for c in ('r1c02', 'r1c03')})
    f1 = {c: read(Path(b) / 'resumo.json')['aggregate']['por_grupo']['individuos']['f1'] for c, b in batches.items()}
    require_current_freeze(frozen, f1, batches)


def audit(index_path: Path) -> dict:
    from scripts.modernos.yolo.dataset import INVENTORY, digest, read, verify_artifacts
    from scripts.modernos.yolo.round1 import CONTROL, decide
    from scripts.analise.avaliacao_temporal import evaluate_predictions
    from scripts.temporais.videos import probe_video
    import cv2

    index, inventory = read(index_path), read(INVENTORY)
    require_ready(index['conditions'])
    frozen = read(Path(index['freeze']['path']))
    if digest(Path(index['freeze']['path'])) != index['freeze']['sha256']:
        raise ValueError('round freeze changed')
    expected = {'selection_images': {s['id'] for s in inventory['samples'] if s['split'] == 'selection'}}
    for phase in ('selection', 'final'):
        expected[phase] = {f'{v["participant"]}:{i}' for v in inventory['videos'] if v['split'] == phase
                           for i in range(v['frame_count'])}
    result = dict(status='computed_pending_visual_review', panels={}, freeze=frozen,
                  limitations=['Recount uses the project evaluator, not an independent implementation.',
                               'PDF and representative images/videos still require visual review.'])
    for condition in ('r1c02', 'r1c03'):
        entry = index['conditions'][condition]
        for phase in expected:
            batch = Path(entry['panels'][phase])
            plan, locked = read(batch / 'plano.json'), read(batch / 'congelamento.json')
            rows = read(batch / 'predicoes_yolo.json')
            if len(rows) != len(expected[phase]) or {r['id'] for r in rows} != expected[phase]:
                raise ValueError('missing or duplicate samples: ' + str(batch))
            verify_artifacts(locked['sources'])
            if plan['weights_sha256'] != entry['weights_sha256']:
                raise ValueError('wrong training weights')
            if phase == 'final' and plan['round_freeze_sha256'] != index['freeze']['sha256']:
                raise ValueError('final does not bind the round freeze')
            truth = {r['id']: r['annotations'] for r in rows}
            recomputed = evaluate_predictions(rows, truth)
            if recomputed != read(batch / 'resumo.json'):
                raise ValueError('saved metrics differ from recount')
            control_rows = read(Path(index['control']['panels'][phase]) / 'predicoes_yolo.json')
            if truth != {r['id']: r['annotations'] for r in control_rows}:
                raise ValueError('control population differs')
            videos = []
            media_records = read(batch / 'midias.json')
            expected_media = {str(batch / f'yolo__video_{v["participant"]}.mp4'): v['frame_count']
                              for v in inventory['videos'] if phase != 'selection_images' and v['split'] == phase}
            require_media(media_records, expected_media)
            for media in media_records:
                path = Path(media['path'])
                if digest(path) != media['sha256']:
                    raise ValueError('video hash changed')
                metadata = probe_video(path)
                capture = cv2.VideoCapture(str(path))
                decoded = 0
                while capture.read()[0]:
                    decoded += 1
                capture.release()
                if decoded != media['frames'] or metadata['frame_count'] != decoded:
                    raise ValueError('video frame mismatch')
                videos.append(dict(path=str(path), frames=decoded))
            result['panels'][condition + '/' + phase] = dict(batch=str(batch), samples=len(rows),
                prediction_sha256=digest(batch / 'predicoes_yolo.json'),
                metrics=recomputed['aggregate']['por_grupo']['individuos'], videos=videos)
    f1 = {CONTROL: read(Path(index['control']['panels']['selection']) / 'resumo.json')['aggregate']['por_grupo']['individuos']['f1']}
    f1.update({c: result['panels'][c + '/selection']['metrics']['f1'] for c in ('r1c02', 'r1c03')})
    if frozen['f1'] != f1 or frozen['winner'] != decide(f1)['winner']:
        raise ValueError('decision differs from selection rule')
    result['pdf'] = read(index_path.parent / 'verificacao_pdf.json')
    return result


def run(training: Path):
    from scripts.modernos.yolo.dataset import ROOT, read, save
    from scripts.modernos.yolo.executar_round1 import INDEX, trained_conditions
    from scripts.modernos.yolo.round1 import RESULTS
    training = training.resolve(strict=True)
    RESULTS.mkdir(parents=True, exist_ok=True)
    state = RESULTS / 'fechamento_20261122.json'
    lock = RESULTS / 'fechamento_20261122.lock'
    # Exclusive marker remains on abnormal termination, preventing duplicate controllers.
    with lock.open('x', encoding='utf-8') as stream:
        stream.write(str(training))
    progress = dict(status='waiting_for_training', training=str(training),
                    started=datetime.now(timezone.utc).isoformat())
    save(state, progress)
    try:
        deadline = time.monotonic() + 12 * 3600
        while not (training / 'execucao.json').exists():
            if time.monotonic() >= deadline:
                raise TimeoutError('training wait exceeded 12 hours; training was not terminated')
            time.sleep(15)
        entries = trained_conditions()
        require_ready(entries)
        if Path(entries['r1c03']['training']).resolve() != training:
            raise ValueError('another training attempt appeared')
        from scripts.modernos.yolo.avaliar_round1 import FREEZE
        if INDEX.exists():
            preflight_index(read(INDEX), entries)
        if FREEZE.exists():
            preflight_freeze(read(INDEX), read(FREEZE))
        progress['status'] = 'evaluating_selection_then_final'
        save(state, progress)
        print(progress['status'], flush=True)
        subprocess.run([sys.executable, '-u', '-m', 'scripts.modernos.yolo.executar_round1', '--stage', 'selection'],
                       cwd=ROOT, check=True)
        preflight_index(read(INDEX), entries)
        preflight_freeze(read(INDEX), read(FREEZE))
        subprocess.run([sys.executable, '-u', '-m', 'scripts.modernos.yolo.executar_round1', '--stage', 'final'],
                       cwd=ROOT, check=True)
        progress['status'] = 'auditing_saved_outputs'
        save(state, progress)
        print(progress['status'], flush=True)
        save(RESULTS / 'auditoria_20261122.json', audit(INDEX))
        progress.update(status='computed_pending_visual_review', finished=datetime.now(timezone.utc).isoformat())
        save(state, progress)
        print(progress['status'], flush=True)
    except Exception as error:
        progress.update(status='failed', error=repr(error))
        save(state, progress)
        raise
    finally:
        lock.unlink()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--training', type=Path, required=True)
    args = parser.parse_args()
    run(args.training)
