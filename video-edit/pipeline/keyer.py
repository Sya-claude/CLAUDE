"""Difference keyer against the static background plate.

matte(frame) -> alpha in [0,1] for everything that is not the pink background
(presenter, b-roll, posters, screenshots...). Works at any resolution.
"""
import os
import numpy as np
import cv2
from timeline import WORK

_plates = {}


def plate(w, h):
    if (w, h) not in _plates:
        p = cv2.cvtColor(cv2.imread(os.path.join(WORK, "plate_1080.png")), cv2.COLOR_BGR2RGB)
        _plates[(w, h)] = cv2.resize(p, (w, h), interpolation=cv2.INTER_AREA).astype(np.int16)
    return _plates[(w, h)]


def matte(fr, lo=7.0, hi=20.0):
    h, w = fr.shape[:2]
    s = w / 1920.0
    d = np.abs(fr.astype(np.int16) - plate(w, h)).max(-1).astype(np.float32)
    d = cv2.GaussianBlur(d, (0, 0), 1.2 * s + 0.3)
    hard = (d > hi).astype(np.uint8)
    # drop specks (compression noise), close small gaps, fill enclosed holes
    k = max(3, int(5 * s) | 1)
    hard = cv2.morphologyEx(hard, cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    hard = cv2.morphologyEx(hard, cv2.MORPH_CLOSE, np.ones((k * 3, k * 3), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(hard, 8)
    keep = np.zeros(n, bool)
    keep[1:] = stats[1:, cv2.CC_STAT_AREA] > (1500 * s * s)
    hard = keep[lab].astype(np.uint8)
    inv = (1 - hard).copy()
    ff = np.zeros((h + 2, w + 2), np.uint8)
    for x in range(0, w, max(1, w // 64)):                 # flood the background from the top & sides only;
        for y in (0,):                                     # anything pink not reachable is a hole -> fill
            if inv[y, x]:
                cv2.floodFill(inv, ff, (x, y), 2)
    for y in range(0, h, max(1, h // 36)):
        for x in (0, w - 1):
            if inv[y, x] == 1:
                cv2.floodFill(inv, ff, (x, y), 2)
    hard = np.where(inv == 2, 0, 1).astype(np.float32)
    soft = np.clip((d - lo) / (hi - lo), 0, 1)
    a = np.maximum(soft * cv2.dilate(hard, np.ones((k, k), np.uint8)), hard)
    a = cv2.GaussianBlur(a, (0, 0), 0.8 * s + 0.2)
    return a
