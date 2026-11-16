"""Shared SVM utilities; no dependency on experiment executors or fusion."""
import hashlib
import json
from pathlib import Path
import joblib
import numpy as np
import cv2
from .features import describe
from .learning import fit_model, predict_record
from .proposals import generate

ROOT = Path(__file__).resolve().parents[2]


def validate_family(config, family):
    if config.get('family') != family:
        raise ValueError(f'Expected {family} configuration')


def propose(image, config, family):
    validate_family(config, family)
    if 'classic' not in config:
        return generate(image, config)
    result = classic_result(image, config, family)
    return np.array([[d.caixa.x, d.caixa.y, d.caixa.largura, d.caixa.altura]
                     for d in result.deteccoes], float).reshape(-1, 4)


def classic_result(image, config, family):
    """Return the native classical control without importing any executor."""
    validate_family(config, family)
    item = config['classic']
    if family == 'limiarizacao':
        from algoritmos.classicos.limiarizacao import ConfiguracaoLimiarizacao, ConfiguracaoMorfologia, detectar
        from algoritmos.classicos.classificacao import ConfiguracaoArea
        parameters = dict(item['parametros'])
        for key in ('abertura', 'fechamento'):
            parameters[key] = ConfiguracaoMorfologia(**parameters[key])
        parameters['classificacao'] = ConfiguracaoArea(**parameters['classificacao'])
        result = detectar(image, ConfiguracaoLimiarizacao(**parameters))
    elif family == 'blobs':
        from algoritmos.classicos.blobs import configuracao_de_dict, detectar
        from algoritmos.classicos.variantes_blobs import aplicar_preprocessamento, configuracao_escala_de_dict, detectar_escala
        from algoritmos.classicos.caixas_blobs import adaptar_caixas, configuracao_caixa_de_dict
        source = aplicar_preprocessamento(image, item['preprocessamento'])
        if item.get('metodo', 'simpleblob') == 'simpleblob':
            result = detectar(source, configuracao_de_dict(item['parametros']))
        else:
            result = detectar_escala(source, configuracao_escala_de_dict(item['metodo'], item['parametros']))
        result = adaptar_caixas(result, configuracao_caixa_de_dict(item['caixa']))
    else:
        from algoritmos.classicos.variantes_watershed import configuracao_de_dict, inspecionar
        result = inspecionar(image, configuracao_de_dict(item['parametros']))[0].resultado
    return result


def load_model(directory, family):
    import sklearn, skimage
    directory = Path(directory)
    metadata = json.loads((directory/'model.json').read_text(encoding='utf-8'))
    artifact = directory/'model.joblib'
    if hashlib.sha256(artifact.read_bytes()).hexdigest() != metadata['sha256']:
        raise ValueError('model artifact hash mismatch')
    validate_family(metadata['config'], family)
    versions = {'numpy': np.__version__, 'sklearn': sklearn.__version__,
                'skimage': skimage.__version__, 'opencv': cv2.__version__}
    if 'versions' in metadata and metadata['versions'] != versions:
        raise ValueError('model dependency versions differ')
    for name, expected in metadata['code'].items():
        name = name.replace('\\', '/')
        if name.startswith('algoritmos/'):
            from .proveniencia import verify_source
            verify_source(name, expected)
    # Only trusted local joblib artifacts are supported.
    model = joblib.load(artifact)
    if model['config'] != metadata['config'] or model['groups'] != metadata['groups']:
        raise ValueError('model metadata mismatch')
    return model


def train(records, options, config, threshold, family):
    validate_family(config, family)
    if any(record.get('split') != 'train' for record in records):
        raise ValueError('only training records are accepted')
    if not np.isfinite(threshold):
        raise ValueError('threshold must be finite')
    model = fit_model(records, options)
    return {**model, 'config': dict(config), 'threshold': float(threshold)}


def classify(image, boxes, model):
    return predict_record({'boxes': boxes, 'features': describe(image, boxes)}, model, model['threshold'])
