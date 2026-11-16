"""Round1 flow after training: selection panels, round freeze, final panels, report.

Each panel runs in its own process. The round freeze is written from selection
videos before any final inference; it is never overwritten.
"""
import argparse
import subprocess
import sys
from pathlib import Path

from scripts.modernos.yolo.avaliar_round1 import FREEZE
from scripts.modernos.yolo.dataset import ROOT, digest, read, save
from scripts.modernos.yolo.round1 import CONDITIONS, CONTROL, MODELS, RESULTS, decide

INDEX = RESULTS / 'indice.json'
ROUND0_INDEX = ROOT / 'resultados/modernos/yolo/indice.json'


def trained_conditions() -> dict:
    """Latest training attempt per condition; failures are recorded, not hidden."""
    result = {}
    for condition, spec in CONDITIONS.items():
        if not spec['trained']:
            continue
        attempts = sorted((MODELS / condition).glob('batch__*'))
        if not attempts:
            result[condition] = dict(status='not_trained')
            continue
        execution = read(attempts[-1] / 'execucao.json') if (attempts[-1] / 'execucao.json').exists() else dict(status='incomplete')
        entry = dict(status=execution['status'], training=str(attempts[-1]), attempts=len(attempts))
        if execution['status'] == 'trained_pending_project_selection':
            weights = Path(execution['weights'])
            if digest(weights) != execution['weights_sha256']:
                raise ValueError('trained weights changed: ' + condition)
            entry.update(weights=str(weights), weights_sha256=execution['weights_sha256'])
        result[condition] = entry
    return result


def panel(condition: str, weights: str, phase: str, freeze: str | None) -> str:
    command = [sys.executable, '-m', 'scripts.modernos.yolo.avaliar_round1', '--condition', condition,
               '--weights', weights, '--phase', phase]
    if freeze:
        command += ['--freeze', freeze]
    output = subprocess.run(command, check=True, capture_output=True, text=True, cwd=ROOT).stdout
    batch = output.strip().splitlines()[-1]
    if read(Path(batch) / 'execucao.json')['status'] != 'computed_pending_visual_audit':
        raise ValueError('panel did not complete: ' + batch)
    return batch


def grouped_f1(batch: str) -> float:
    return read(Path(batch) / 'resumo.json')['aggregate']['por_grupo']['individuos']['f1']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=('selection', 'final', 'all'), default='all')
    args = parser.parse_args()
    index = read(INDEX) if INDEX.exists() else dict(round='round1', conditions={}, freeze=None)
    control = {p['phase']: p['batch'] for p in read(ROUND0_INDEX)['panels']}
    index['control'] = dict(condition=CONTROL, panels=control, weights='round0, no new training')
    for condition, entry in trained_conditions().items():
        index['conditions'].setdefault(condition, {}).update(entry)
        index['conditions'][condition].setdefault('panels', {})
    save(INDEX, index)
    ready = {c: e for c, e in index['conditions'].items() if e.get('weights')}
    if args.stage in ('selection', 'all'):
        for condition, entry in ready.items():
            panels = entry['panels']
            if 'selection_images' not in panels:
                panels['selection_images'] = panel(condition, entry['weights'], 'selection_images', None)
                save(INDEX, index)
            if 'selection' not in panels:
                panels['selection'] = panel(condition, entry['weights'], 'selection',
                                            str(Path(panels['selection_images']) / 'congelamento.json'))
                save(INDEX, index)
        if not FREEZE.exists():
            selection = {CONTROL: grouped_f1(control['selection'])}
            selection.update({c: grouped_f1(e['panels']['selection']) for c, e in ready.items()})
            missing = sorted(set(index['conditions']) - set(ready))
            save(FREEZE, dict(decide(selection), not_evaluated=missing,
                              selection_batches={CONTROL: control['selection'],
                                                 **{c: e['panels']['selection'] for c, e in ready.items()}}))
        index['freeze'] = dict(path=str(FREEZE), sha256=digest(FREEZE), **read(FREEZE))
        save(INDEX, index)
    if args.stage in ('final', 'all'):
        if not FREEZE.exists():
            raise ValueError('round freeze missing; run the selection stage first')
        for condition, entry in ready.items():
            panels = entry['panels']
            if 'final' not in panels:
                panels['final'] = panel(condition, entry['weights'], 'final',
                                        str(Path(panels['selection']) / 'congelamento.json'))
                save(INDEX, index)
        from scripts.analise.relatorio_yolo_round1 import report
        report(INDEX)
    print(INDEX, flush=True)


if __name__ == '__main__':
    main()
