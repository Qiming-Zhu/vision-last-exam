"""Estimate relay-wall occupancy using only the supplied input.mp4.

The parameter choices were explored on this recording. Independent overhead
positions enter the authoring audit and verifier, never this calculation.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d


def read(path, grid=16):
    cap = cv2.VideoCapture(str(path))
    patches, marker = [], []
    step = 128 // grid
    try:
        while True:
            ok, image = cap.read()
            if not ok:
                break
            wall = image[:128].reshape(grid, step, grid, step, 3)
            patches.append(wall.mean(axis=(1, 3, 4)).reshape(-1))
            if len(marker) < 250:
                # OpenCV gives BGR. Both green and red exceed blue on the gauge.
                b, g, r = image[135].astype(float).T
                pixels = np.flatnonzero(np.minimum(g, r) - b > 50)
                if not len(pixels):
                    raise ValueError("Missing calibration marker")
                marker.append(pixels.mean() / (image.shape[1] - 1))
    finally:
        cap.release()
    if len(patches) != 730:
        raise ValueError("Unexpected frame count")
    return np.array(patches), np.array(marker)


def features(patches, fast=4, slow=80):
    # Suppress whole-frame exposure changes and slow illumination drift.
    flux = patches / patches.mean(axis=1, keepdims=True)
    local = gaussian_filter1d(flux, fast, axis=0)
    return local - gaussian_filter1d(local, slow, axis=0)


def regress(x, marker, ridge=0.01):
    # Ridge in the dual form. Scale the penalty by the mean kernel diagonal.
    n = len(marker)
    xc = x - x[:n].mean(axis=0)
    gram = (xc @ xc[:n].T) / x.shape[1]
    penalty = ridge * np.trace(gram[:n]) / n
    intercept = marker.mean()
    if penalty == 0:
        return np.full(len(x), intercept)
    alpha = np.linalg.solve(gram[:n] + penalty * np.eye(n), marker - intercept)
    return intercept + gram @ alpha


def answer(u):
    return {"counts": (u[250:] >= 0.5).reshape(8, 60).sum(axis=1).tolist()}


if __name__ == "__main__":
    out = Path(sys.argv[1])
    wall, marker = read(out.with_name("input.mp4"))
    estimate = regress(features(wall), marker)
    out.write_text(json.dumps(answer(estimate)) + "\n", encoding="utf-8")
