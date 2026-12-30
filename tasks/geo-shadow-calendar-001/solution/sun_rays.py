"""Post-hoc geometric check of the paired photos. Run with Python, NumPy and SciPy.

Coordinates are manual image measurements from the two 2816 x 1584 crops. No target
time, source-site lookup, image EXIF or known street-lamp dimensions are used.
The crop center is a conventional camera prior, not a known optical center.
For transparency a separate diagnostic changes this prior to the uncropped
frame center using author-only crop offsets. It is not needed for the first fit.
"""

import datetime as dt

import numpy as np
from scipy.optimize import least_squares

# Image axes are right and down. Origin for ALL measurements is pixel
# (1060,240) within the supplied crop. Rows are the four poles left to right.
# Head is the center of the horizontal disk. Shadow is the center of its oval.
# The first lamp has a visibly narrower disk and a different central fitting.
# Match the stationary lamp heads in B to A before fitting the second set of
# solar rays. The B heads are about four pixels to the left of the A heads.
FOOT = np.array([[190, 350], [528, 459], [918, 585], [1370, 728]], float)
HEAD = np.array([[194, 92], [538, 171], [930, 276], [1386, 398]], float)
A_SHADOW = np.array([[272, 438], [645, 561], [1070, 702], [1566, 862]], float)
B_SHADOW = np.array([[-205, 370], [104, 483], [476, 612], [912, 762]], float)
POINTS = np.stack([FOOT, A_SHADOW, B_SHADOW + [4, 0]], axis=1)
CROP = np.array([2816 / 2, 1584 / 2]) - [1060, 240]
FRAME = np.array([6000 / 2, 4000 / 2]) - [1920, 2150] - [1060, 240]
LAT, LON = np.radians(54.477235), 9.050917
A_TIME = dt.datetime(2025, 6, 22, 10, 0)
YEAR = dt.datetime(A_TIME.year, 1, 1)


def sun(minute):
    """East, north, up components at UTC+02:00, NOAA low-order approximation.
    https://gml.noaa.gov/grad/solcalc/solareqns.PDF
    """
    g = 2 * np.pi / 365 * (minute / 1440 - 0.5)
    c, s = np.cos, np.sin
    e = 229.18 * (
        0.000075
        + 0.001868 * c(g)
        - 0.032077 * s(g)
        - 0.014615 * c(2 * g)
        - 0.040849 * s(2 * g)
    )
    dec = (
        0.006918
        - 0.399912 * c(g)
        + 0.070257 * s(g)
        - 0.006758 * c(2 * g)
        + 0.000907 * s(2 * g)
        - 0.002697 * c(3 * g)
        + 0.00148 * s(3 * g)
    )
    h = np.radians((minute % 1440 + e + 4 * LON - 120 - 720) / 4)
    return np.stack(
        [
            -c(dec) * s(h),
            -s(LAT) * c(dec) * c(h) + c(LAT) * s(dec),
            s(LAT) * s(dec) + c(LAT) * c(dec) * c(h),
        ],
        axis=-1,
    )


REF_MIN = int((A_TIME - YEAR).total_seconds() // 60)
A = sun(REF_MIN)
A_COT = np.linalg.norm(A[:2]) / A[2]
TIMES = np.arange(REF_MIN + 1, 365 * 1440)
SKY = sun(TIMES)
DAY = SKY[:, 2] > 0
TIMES = TIMES[DAY]
SLOPES = SKY[DAY, :2] / SKY[DAY, 2:]


def estimate(center, keep, heads=HEAD, points=POINTS):
    # A 3-D line through a head in a fixed direction projects to the 2-D line
    # joining the head to that direction's vanishing point. The foot lies on
    # the vertical, and the two shadows lie on the two respective sunlight
    # lines. This does not require equal lamp heights or level pavement.
    def residual(p):
        f, cx, cy, roll, pitch, az, turn, b_cot = p
        c, s = np.cos, np.sin
        right = np.array([c(roll), s(roll), 0])
        up = np.array([s(roll) * c(pitch), -c(roll) * c(pitch), -s(pitch)])
        away = np.cross(up, right)

        def ray(theta, cot):
            return cot * (c(theta) * right + s(theta) * away) - up

        directions = np.stack([-up, ray(az, A_COT), ray(az + turn, b_cot)])

        def image_ray(xy):
            uv = (xy - [cx, cy]) / f
            return np.concatenate([uv, np.ones_like(uv[..., :1])], axis=-1)

        lines = np.cross(image_ray(heads)[:, None, :], directions)
        miss = (
            (image_ray(points) * lines).sum(axis=-1)
            * f
            / np.linalg.norm(lines[:, :, :2], axis=-1)
        )
        # Feet are harder to mark than shadow centers. Use pixel uncertainty
        # weights 3, 2, 2. Assume a pinhole camera, square pixels, near-centered
        # principal point and a broad focal length prior in image pixels.
        return np.r_[
            (miss[keep] / [3, 2, 2]).ravel(),
            (f - 5000) / 3000,
            (cx - center[0]) / 30,
            (cy - center[1]) / 30,
        ]

    start = np.r_[5000, center, -0.01, 0.1, -1.75, -0.8, 1.3]
    result = least_squares(residual, start)
    f, cx, cy, roll, pitch, az, turn, b_cot = result.x
    if not result.success or f <= 0 or b_cot <= 0:
        raise ValueError("Invalid camera fit")
    # The solar bearing turns by the same angle as the projected shadow's
    # world bearing. Transfer the known direction of A into B's local frame.
    u = np.exp(1j * turn) * complex(*A[:2])
    target = b_cot * np.array([u.real, u.imag]) / abs(u)
    j = np.argmin(np.sum((SLOPES - target) ** 2, axis=1))
    return YEAR + dt.timedelta(minutes=int(TIMES[j]))


if __name__ == "__main__":
    for mode, center in [
        ("Crop center prior", CROP),
        ("Original frame prior (diagnostic)", FRAME),
    ]:
        print(mode)
        print(
            "  All four lamps:",
            estimate(center, np.arange(4)).strftime("%Y-%m-%d %H:%M"),
        )
        for j in range(4):
            prediction = estimate(center, np.delete(np.arange(4), j))
            print("  Omit lamp", j + 1, prediction.strftime("%Y-%m-%d %H:%M"))
