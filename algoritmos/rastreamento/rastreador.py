"""Online tracking-by-detection for small objects; receives boxes and scores only.

One configurable tracker covers the planned contrasts: association by IoU or
centre distance, optional constant-velocity Kalman motion, track memory,
confirmation delay and BYTE-style two-stage association. No annotations here.
"""
from math import isfinite

import numpy as np
from scipy.optimize import linear_sum_assignment


def validate_config(config: dict) -> dict:
    association = config['association']
    if association not in ('iou', 'centre'):
        raise ValueError('association must be iou or centre')
    threshold = float(config['threshold'])
    if not isfinite(threshold) or threshold <= 0 or (association == 'iou' and threshold >= 1):
        raise ValueError('invalid association threshold')
    motion = config['motion']
    if motion not in ('none', 'kalman'):
        raise ValueError('motion must be none or kalman')
    max_age, min_hits = int(config['max_age']), int(config['min_hits'])
    if max_age < 1 or min_hits < 1:
        raise ValueError('max_age and min_hits must be at least 1')
    high = config.get('high_score')
    if high is not None and not isfinite(float(high)):
        raise ValueError('invalid high_score')
    return dict(association=association, threshold=threshold, motion=motion, max_age=max_age,
                min_hits=min_hits, high_score=None if high is None else float(high),
                process_noise=float(config.get('process_noise', 1.0)),
                measurement_noise=float(config.get('measurement_noise', 1.0)))


def iou_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """IoU between boxes [x, y, w, h]; shape len(a) x len(b)."""
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)))
    ax2, ay2 = a[:, 0] + a[:, 2], a[:, 1] + a[:, 3]
    bx2, by2 = b[:, 0] + b[:, 2], b[:, 1] + b[:, 3]
    iw = np.clip(np.minimum(ax2[:, None], bx2[None]) - np.maximum(a[:, 0][:, None], b[:, 0][None]), 0, None)
    ih = np.clip(np.minimum(ay2[:, None], by2[None]) - np.maximum(a[:, 1][:, None], b[:, 1][None]), 0, None)
    inter = iw * ih
    return inter / ((a[:, 2] * a[:, 3])[:, None] + (b[:, 2] * b[:, 3])[None] - inter)


def centre_distance(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)))
    ax, ay = a[:, 0] + a[:, 2] / 2, a[:, 1] + a[:, 3] / 2
    bx, by = b[:, 0] + b[:, 2] / 2, b[:, 1] + b[:, 3] / 2
    return np.hypot(ax[:, None] - bx[None], ay[:, None] - by[None])


def assign(tracks: np.ndarray, detections: np.ndarray, config: dict) -> list:
    """Exclusive pairs (track, detection): maximum cardinality, then best quality."""
    if len(tracks) == 0 or len(detections) == 0:
        return []
    if config['association'] == 'iou':
        quality = iou_matrix(tracks, detections)
        valid = quality >= config['threshold']
    else:
        distance = centre_distance(tracks, detections)
        valid = distance <= config['threshold']
        quality = 1.0 - distance / (config['threshold'] + 1.0)
    bonus = min(valid.shape) + 1
    rows, cols = linear_sum_assignment(np.where(valid, bonus + quality, 0.0), maximize=True)
    return [(int(i), int(j)) for i, j in zip(rows, cols) if valid[i, j]]


class _Track:
    F = np.array([[1, 0, 1, 0], [0, 1, 0, 1], [0, 0, 1, 0], [0, 0, 0, 1]], dtype=float)
    H = np.array([[1, 0, 0, 0], [0, 1, 0, 0]], dtype=float)

    def __init__(self, identity: int, box: np.ndarray, config: dict):
        self.identity, self.box, self.config = identity, box.copy(), config
        self.hits, self.misses = 1, 0
        self.state = np.array([box[0] + box[2] / 2, box[1] + box[3] / 2, 0.0, 0.0])
        self.covariance = np.diag([config['measurement_noise'], config['measurement_noise'], 100.0, 100.0])

    def predicted_box(self) -> np.ndarray:
        """Advance one frame and return the expected box (last size, predicted centre)."""
        if self.config['motion'] == 'kalman':
            q = self.config['process_noise']
            self.state = self.F @ self.state
            self.covariance = self.F @ self.covariance @ self.F.T + np.diag([q / 4, q / 4, q, q])
        return np.array([self.state[0] - self.box[2] / 2, self.state[1] - self.box[3] / 2, self.box[2], self.box[3]])

    def update(self, box: np.ndarray):
        measurement = np.array([box[0] + box[2] / 2, box[1] + box[3] / 2])
        if self.config['motion'] == 'kalman':
            innovation = measurement - self.H @ self.state
            s = self.H @ self.covariance @ self.H.T + np.eye(2) * self.config['measurement_noise']
            gain = self.covariance @ self.H.T @ np.linalg.inv(s)
            self.state = self.state + gain @ innovation
            self.covariance = (np.eye(4) - gain @ self.H) @ self.covariance
        else:
            self.state[:2] = measurement
        self.box, self.hits, self.misses = box.copy(), self.hits + 1, 0


class Tracker:
    """Call update once per frame, in order; returns confirmed (identity, box) pairs."""

    def __init__(self, config: dict):
        self.config = validate_config(config)
        self.tracks, self.next_identity = [], 1

    def update(self, boxes: list, scores: list) -> list:
        boxes = np.asarray(boxes, dtype=float).reshape(-1, 4)
        scores = np.asarray(scores, dtype=float).reshape(-1)
        if len(boxes) != len(scores):
            raise ValueError('box/score length mismatch')
        if len(boxes) and (not np.isfinite(boxes).all() or (boxes[:, 2:] <= 0).any()):
            raise ValueError('boxes must be finite with positive size')
        high = self.config['high_score']
        first = np.arange(len(boxes)) if high is None else np.flatnonzero(scores >= high)
        second = np.array([], dtype=int) if high is None else np.flatnonzero(scores < high)
        predicted = np.array([t.predicted_box() for t in self.tracks]).reshape(-1, 4)
        matched_tracks, matched_detections, output = set(), set(), []

        def associate(track_indices, detection_indices):
            pairs = assign(predicted[track_indices], boxes[detection_indices], self.config)
            for i, j in pairs:
                track, detection = self.tracks[track_indices[i]], int(detection_indices[j])
                track.update(boxes[detection])
                matched_tracks.add(track_indices[i])
                matched_detections.add(detection)
                if track.hits >= self.config['min_hits']:
                    output.append((track.identity, boxes[detection].tolist()))

        associate(list(range(len(self.tracks))), first)
        if len(second):
            associate([i for i in range(len(self.tracks)) if i not in matched_tracks], second)
        for i, track in enumerate(self.tracks):
            if i not in matched_tracks:
                track.misses += 1
        self.tracks = [t for t in self.tracks if t.misses <= self.config['max_age']]
        for detection in first:
            if int(detection) not in matched_detections:
                track = _Track(self.next_identity, boxes[detection], self.config)
                self.next_identity += 1
                self.tracks.append(track)
                if self.config['min_hits'] == 1:
                    output.append((track.identity, boxes[detection].tolist()))
        return sorted(output)
