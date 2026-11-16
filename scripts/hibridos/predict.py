"""File I/O executor; independent algorithms live in algoritmos/hibridos."""
import argparse
import json
import hashlib
from pathlib import Path
import cv2
import numpy as np
from algoritmos.hibridos import limiarizacao, blobs, watershed

ALGORITHMS = {'limiarizacao': limiarizacao, 'blobs': blobs, 'watershed': watershed}


def load_model(directory):
    directory = Path(directory)
    if (directory/'fusion.json').exists():
        raise ValueError('Fusion is historical; select one independent algorithm')
    metadata = json.loads((directory/'model.json').read_text(encoding='utf-8'))
    if hashlib.sha256((directory/'model.joblib').read_bytes()).hexdigest() != metadata['sha256']:
        raise ValueError('model artifact hash mismatch')
    return ALGORITHMS[metadata['config']['family']].load_model(directory)


def predict(image, model):
    return ALGORITHMS[model['config']['family']].predict(image, model)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--algorithm', choices=tuple(ALGORITHMS), required=True)
    parser.add_argument('--model', type=Path, required=True)
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists(): raise FileExistsError(args.out)
    image = cv2.imdecode(np.frombuffer(args.image.read_bytes(), np.uint8), cv2.IMREAD_COLOR)
    if image is None: raise ValueError('image decode failed')
    algorithm = ALGORITHMS[args.algorithm]
    boxes, labels, scores = algorithm.predict(image, algorithm.load_model(args.model))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({'algorithm': args.algorithm, 'boxes': boxes.tolist(),
        'classes': labels.tolist(), 'scores': scores.tolist(), 'score_kind': 'svm_margin'}, indent=2), encoding='utf-8')


if __name__ == '__main__': main()
