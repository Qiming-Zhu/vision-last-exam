"""Perturb manual measurements. Run from the task root with NumPy and SciPy."""

from pathlib import Path
import datetime as dt
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from sun_rays import CROP, HEAD, POINTS, YEAR, estimate  # noqa: E402

rng = np.random.default_rng(2025)
for sigma in (0.25, 0.5, 1.0):
    days, minutes = [], []
    for _ in range(100):
        prediction = estimate(
            CROP,
            np.arange(4),
            HEAD + sigma * rng.normal(size=HEAD.shape),
            POINTS + sigma * rng.normal(size=POINTS.shape),
        )
        days.append((prediction - YEAR).days)
        minutes.append(prediction.hour * 60 + prediction.minute)
    print(f"Noise SD {sigma} px. Marginal 5th / 50th / 95th percentiles")
    print(
        "Dates",
        [
            (YEAR + dt.timedelta(days=int(round(x)))).date().isoformat()
            for x in np.percentile(days, [5, 50, 95])
        ],
    )
    print("Minutes from midnight", np.percentile(minutes, [5, 50, 95]))
