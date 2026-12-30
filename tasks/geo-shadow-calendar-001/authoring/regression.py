"""Check published boundaries and regrade the recorded raw pilot timestamp."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
pilot = json.loads((root / "authoring/pilot.json").read_text())
target = json.loads((root / "tests/gt.json").read_text())["timestamp"]


def wrap(value):
    return json.dumps({"timestamp": value}).encode()


cases = [
    (wrap(target), 1),
    (wrap("2025-09-26 13:00"), 1),
    (wrap("2025-10-02 15:00"), 1),
    (wrap("2025-09-25 14:00"), 0),
    (wrap("2025-10-03 14:00"), 0),
    (wrap("2025-09-29 12:59"), 0),
    (wrap("2025-09-29 15:01"), 0),
    (wrap("2025-09-31 14:00"), 0),
    (wrap("2025-09-29 14:00:00"), 0),
    (wrap(target).ljust(4096), 1),
    (wrap(target).ljust(4097), 0),
    (wrap(2025), 0),
    (b'{"timestamp":"2025-09-29 14:00"," timestamp ":null}', 0),
    (b'{"timestamp":"2025-09-29 14:00","timestamp":"2025-09-29 14:00"}', 0),
    (b'{"timestamp":"2025-09-29 14:00","x":0}', 0),
    (b'{"timestamp":"' + bytes([255]) + b'"}', 0),
    (None, 0),
    (wrap(pilot["text_only_control"]["prediction"]), 0),
    (wrap(pilot["visual_pilot"]["submitted"]), 0),
]
for raw, expected in cases:
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        pred = t / "answer.json"
        if raw is not None:
            pred.write_bytes(raw)
        subprocess.run(
            [
                sys.executable,
                root / "tests/evaluate.py",
                "--gt",
                root / "tests/gt.json",
                "--pred",
                pred,
                "--report",
                t / "report.json",
                "--reward",
                t / "reward.txt",
            ],
            check=True,
        )
        report = json.loads((t / "report.json").read_text())
        assert report["reward"] == int((t / "reward.txt").read_text()) == expected, (
            report
        )
print(len(cases), "checks passed. Pilot regrade", report)
