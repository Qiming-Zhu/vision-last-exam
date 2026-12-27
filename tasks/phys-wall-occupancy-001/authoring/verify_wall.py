"""Replay the submitted media and independently regenerate GT from NLOS-Track.

Run with Python, NumPy, SciPy and OpenCV. See SOURCE.md for command lines.
No network, external inference, or other solver assets are required.
"""
import argparse
import csv
import hashlib
import importlib.util
import io
import itertools
import json
import zipfile
from pathlib import Path

import cv2
import numpy as np
from scipy.io import loadmat
from scipy.interpolate import interp1d
from scipy.ndimage import gaussian_filter1d


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_module(p):
    spec = importlib.util.spec_from_file_location(p.stem, p)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def originals(base):
    images, positions, provenance = [], [], []
    for k in range(5):
        name = f"{k:04d}"
        if (base / name / "route.mat").is_file():
            route = (base / name / "route.mat").read_bytes()
            wall = (base / name / "video_128.npy").read_bytes()
        else:
            route = (base / f"{name}_route.mat").read_bytes()
            with zipfile.ZipFile(base / f"{name}_video.zip") as f:
                wall = f.read("video_128.npy")
        xy = loadmat(io.BytesIO(route))["route"]
        a = np.load(io.BytesIO(wall), allow_pickle=False).transpose(1, 2, 3, 0)
        assert xy.shape == (250, 2) and a.shape == (250, 128, 128, 3)
        overlap = 130 if k else 0
        if k:
            assert np.array_equal(last_frames[-overlap:], a[:overlap])
            assert np.array_equal(last_xy[-overlap:], xy[:overlap])
        provenance.append(dict(window=name, route_sha256=digest(route),
                               video_npy_sha256=digest(wall), trimmed=overlap))
        images.append(a[overlap:])
        positions.append(xy[overlap:])
        last_frames, last_xy = a, xy
    all_frames = np.concatenate(images)
    assert len({digest(z.tobytes()) for z in all_frames}) == 730
    return all_frames, np.concatenate(positions)[:, 0], provenance


def transitions(u):
    return (np.flatnonzero(np.diff(u >= 0.5)) + 2).tolist()


def from_overhead(u, threshold=0.5):
    return [sum(float(v) >= threshold for v in u[j:j + 60])
            for j in range(250, 730, 60)]


def interpolate_sparse(wall, offset, stride):
    indices = np.r_[np.arange(250), np.arange(250 + offset, 730, stride)]
    # Retain all calibration frames. Use no extra sample at the end.
    model = interp1d(indices, wall[indices], axis=0, bounds_error=False,
                     fill_value=(wall[0], wall[indices[-1]]))
    return model(np.arange(730))


def verify(task, raw, solution, out):
    ref = load_module(solution / "reference.py")
    judge = load_module(task / "tests/evaluate.py")
    video = task / "environment/assets/input.mp4"
    gt = json.loads((task / "tests/gt.json").read_text())
    report = {"input_sha256": digest(video.read_bytes())}
    orig, u, prov = originals(raw)
    assert from_overhead(u) == gt["counts"]
    # Verify every decoded wall pixel, including all calibration frames.
    cap = cv2.VideoCapture(str(video))
    gauge = None
    for j, frame in enumerate(orig):
        ok, decoded = cap.read()
        assert ok and decoded.shape == (144, 128, 3)
        assert np.array_equal(decoded[:128], frame)
        if j >= 250:
            if gauge is None:
                gauge = decoded[128:].copy()
            assert np.array_equal(decoded[128:], gauge)
    assert not cap.read()[0]
    cap.release()
    wall, marker = ref.read(video)
    assert np.array_equal(marker * 127, np.rint(u[:250] * 127))
    report.update(raw_windows=prov, matching_wall_frames=len(orig), gt=gt,
                  constant_gauge_frames=480, marker_match=250,
                  overhead_transitions_1based=transitions(u),
                  gt_threshold_sweep={str(t):from_overhead(u, t)
                                      for t in (0.49, 0.5 - 0.5/127, 0.5, 0.5 + 0.5/127, 0.51)})

    def grade(pred):
        a = ref.answer(pred)
        s = judge.score(a, gt)
        return dict(counts=a["counts"], reward=s["reward"],
                    largest_error=max(s["absolute_errors"]))

    def predict(w=wall, m=marker):
        return ref.regress(ref.features(w), m)

    pred = predict()
    report.update(estimate=grade(pred), predicted_transitions_1based=transitions(pred),
                  correct_side_frames=int(((pred[250:] >= .5) == (u[250:] >= .5)).sum()),
                  threshold_half_pixel=[grade(pred+d/127) for d in (-.5, 0, .5)])
    # Simulate the marker's half-pixel quantization. This is a sensitivity
    # check with independent uniform within-pixel offsets, not a worst-case bound.
    xx = ref.features(wall)
    n = len(marker)
    xc = xx - xx[:n].mean(0)
    gram = xc @ xc[:n].T / xx.shape[1]
    weight = 0.01 * np.trace(gram[:n]) / n
    influence = np.linalg.solve(gram[:n] + weight * np.eye(n), gram.T).T
    influence += (1 - influence.sum(axis=1, keepdims=True)) / n
    assert np.allclose(influence @ marker, pred)
    rng = np.random.default_rng(87001)
    jitter = rng.uniform(-0.5, 0.5, (n,1000)) / 127
    delta = influence @ (marker[:,None] + jitter)
    errors = [grade(p)["largest_error"] for p in delta.T]
    report["jitter_half_pixel"] = dict(tested=len(errors), passed=sum(e<=5 for e in errors),
        largest_error=max(errors), median_error=float(np.median(errors)), p95_error=float(np.percentile(errors,95)))
    # These grids are diagnostics on the development clip, not blind trials.
    runs = []
    predictions = []
    for grid in (8, 16):
        patches = ref.read(video, grid=grid)[0]
        for fast, slow in itertools.product((2, 3, 4, 5, 6), (50, 60, 70, 80, 90, 100)):
            x = ref.features(patches, fast, slow)
            for ridge in (.001, .003, .005, .01, .02, .03, .1, .2):
                p = ref.regress(x, marker, ridge)
                predictions.append(p)
                runs.append(dict(grid=grid, fast=fast, slow=slow, ridge=ridge,
                                 **grade(p)))
    near = [r for r in runs if r["grid"] == 16 and r["fast"] in (3,4,5)
            and r["slow"] in (60,70,80) and r["ridge"] in (.005,.01,.02)]
    for label, rows in (("nearby", near), ("extended", runs)):
        values = np.array([r["counts"] for r in rows])
        report[label] = dict(tested=len(rows), passed=sum(r["reward"] for r in rows),
                             min_counts=values.min(0).tolist(), max_counts=values.max(0).tolist(),
                             largest_error=max(r["largest_error"] for r in rows))
    # Take a pointwise median without comparing predictions to GT.
    report["median_16x16"] = grade(np.median([p for p,r in zip(predictions,runs) if r["grid"] == 16], axis=0))
    report["median_all"] = grade(np.median(predictions, axis=0))
    out.mkdir(exist_ok=True, parents=True)
    (out / "parameter_checks.json").write_text(json.dumps(runs, separators=(",",":")) + "\n")

    # Controls preserve the supplied calibration unless a label shuffle is specified.
    brightness = gaussian_filter1d(wall.mean(axis=1, keepdims=True), 4, axis=0)
    ctrls = dict(
        wall_held_after_calibration=grade(predict(np.vstack([wall[:250], np.tile(wall[249], (480, 1))]))),
        mean_brightness_only=grade(ref.regress(brightness, marker)),
        mean_brightness_detrended=grade(ref.regress(brightness - gaussian_filter1d(brightness,80,axis=0),marker)),
        periodic_marker_only=grade(np.resize(marker, 730)),
        marker_only_constant_last=grade(np.pad(marker, (0, 480), mode="edge")),
        reversed_test_wall=grade(predict(np.vstack([wall[:250], wall[250:][::-1]]))))
    rng = np.random.default_rng(87001)
    x = ref.features(wall)
    ctrls["shuffle_marker"] = [grade(ref.regress(x, rng.permutation(marker))) for _ in range(25)]
    ctrls["shuffle_test_wall"] = [grade(predict(np.vstack([wall[:250], rng.permutation(wall[250:])])))
                                    for _ in range(25)]
    ctrls["one_frame_per_test_block"] = [
        dict(offset=off, **grade(predict(interpolate_sparse(wall, off, 60)))) for off in range(60)]
    # A simple family of fixed-period label-only replays. The tail is held for long periods.
    periods = []
    for period in range(125, 376):
        predicted = marker[np.minimum(np.arange(len(wall)) % period, len(marker)-1)]
        predicted[:250] = marker
        periods.append(dict(period=period, **grade(predicted)))
    ctrls["marker_period_sweep"] = periods
    report["controls"] = {}
    for label, rows in ctrls.items():
        if isinstance(rows, list):
            report["controls"][label] = dict(tested=len(rows), passed=sum(r["reward"] for r in rows),
                                               min_largest_error=min(r["largest_error"] for r in rows))
        else:
            report["controls"][label] = rows
    (out / "controls.json").write_text(json.dumps(ctrls, indent=1) + "\n")
    # Independently check score boundaries and the constant-output baseline.
    checks=[]
    for i, target in enumerate(gt["counts"]):
        for change in (-6,-5,5,6):
            value = target + change
            if 0 <= value <= 60:
                item = gt["counts"].copy()
                item[i]=value
                reward=judge.score({"counts":item},gt)["reward"]
                assert reward==int(abs(change)<=5)
                checks.append(reward)
    report["boundary_cases_checked"]=len(checks)
    report["constant_count_passes"]=[k for k in range(61) if judge.score({"counts":[k]*8},gt)["reward"]]
    with (out / "trace.csv").open("w", newline="") as f:
        wr=csv.writer(f)
        wr.writerow(["frame_1based","block_1based","marker","overhead","estimated","overhead_right","estimated_right"])
        for i in range(730):
            wr.writerow([i+1,(i-250)//60+1 if i>=250 else "", marker[i] if i<250 else "",
                         u[i],pred[i],int(u[i]>=.5),int(pred[i]>=.5)])
    (out / "audit.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("task",type=Path)
    parser.add_argument("raw",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--solution",type=Path)
    a=parser.parse_args()
    result=verify(a.task,a.raw,a.solution or a.task/"solution",a.out)
    print(json.dumps(result,ensure_ascii=False,indent=1))
