"""Frozen round4 probe: rectangle 3 and cross 5 closing; other parameters fixed."""

from dataclasses import asdict, replace

from pathlib import Path

import hashlib

import json

from algoritmos.classicos.limiarizacao_hibrida import SegmentationConfig

from scripts.limiarizacao.hibrido import main as pipeline, write_json

def main():

    directory = Path(__file__).resolve().parent

    root = directory.parents[2]

    output = root/'resultados/frame-to-frame/limiarizacao_svm/round4'

    output.mkdir(parents=True, exist_ok=False)

    base = SegmentationConfig.from_dict(json.loads((directory/'h02.json').read_text(encoding='utf-8')))

    configurations = {name: replace(base, gaussian_size=3, offset=-5.0, base=replace(base.base, area_minima=24, fechamento=replace(base.base.fechamento, forma=shape, tamanho=size, iteracoes=1))) for name, shape, size in [('g3_a24_c5_fr3', 'retangulo', 3), ('g3_a24_c5_fc5', 'cruz', 5)]}
    manifest = directory/'manifest.json'

    write_json(output/'plan.json', {

        'scope': 'Two train-derived hypotheses; evaluate all viable models, no automatic winner or final-test access.',

        'rationale': 'Round3 training: ellipse 5 closing recovered 71 cluster pairs but reduced small pairs from 42 to 27. Test rectangle 3 and cross 5 closing to investigate the tradeoff. Offset -5 fixed; no validation-driven changes within this round.',

        'manifest_sha256': hashlib.sha256(manifest.read_bytes()).hexdigest(),

        'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),

        'configurations': {k: asdict(v) for k,v in configurations.items()},

        'svm': {'C': 1, 'gamma': .1, 'folds': 2, 'seed': 42},

        'exposure': 'Development validation already evaluated in round0; not an unseen test.'})

    summaries = {}

    for name, config in configurations.items():

        config_path = output/f'{name}.json'

        write_json(config_path, asdict(config))

        common = ['--manifest', str(manifest), '--config', str(config_path)]

        cache = output/name/'extraction'

        print(f'{name}: extraction', flush=True)

        assert pipeline(['extract', *common, '--out', str(cache)]) == 0

        metadata = json.loads((cache/'cache.json').read_text(encoding='utf-8'))

        summaries[name] = {'assignments': metadata['assignment_counts'],

                           'matched_by_group_class': metadata['matched_by_group_class']}

        training = output/name/'training'

        print(f'{name}: training', flush=True)

        status = pipeline(['train', *common, '--cache', str(cache), '--c', '1', '--gamma', '.1',

                           '--folds', '2', '--seed', '42', '--out', str(training)])

        if status:

            error = json.loads((training/'execution.json').read_text(encoding='utf-8'))['error']

            if 'each train/validation fold must contain all three classes' not in error:

                raise RuntimeError(error)

            summaries[name]['training_blocked'] = error

        else:

            summaries[name]['training'] = json.loads((training/'report.json').read_text(encoding='utf-8'))

            print(f'{name}: validation', flush=True)

            validation = output/name/'validation'

            assert pipeline(['compare', *common, '--baseline', str(directory/'baseline.json'),

                             '--model', str(training/'model'), '--split', 'validation', '--out', str(validation)]) == 0

            summaries[name]['validation'] = json.loads((validation/'report.json').read_text(encoding='utf-8'))

        write_json(output/'progress.json', summaries)

    write_json(output/'report.json', summaries)

    write_json(output/'completion.json', {'status': 'completed', 'output_sha256': {

        p.relative_to(output).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()

        for p in output.rglob('*') if p.is_file()}})

    from scripts.analise.relatorio_limiarizacao_svm import generate_report
    print(f"PDF: {generate_report(output)}", flush=True)


if __name__ == '__main__':

    main()

