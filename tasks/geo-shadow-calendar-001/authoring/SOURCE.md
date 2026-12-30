# Husum market square

Images © [www.foto-webcam.eu](https://www.foto-webcam.eu/webcam/husum-marktplatz/) and Stadt Husum, the camera operator. [Camera information and terms](https://www.foto-webcam.eu/webcam/husum-marktplatz/infos/).

## Ground truth provenance

The camera on the old town hall faces the Husum market square. Its published coordinates are 54.477235° N, 9.050917° E. The labels below come from the camera archive's displayed local date and time, at minute precision. Both captures were made during German summer time, so the fixed offset is UTC+02:00. These are the archive labels, without a claim of second-level clock accuracy. No shadow measurement or model prediction determined the label.

| Capture | Archive and displayed local time | Unchanged archive JPEG | SHA-256 |
|---|---|---|---|
| A | [2025-06-22 10:00](https://www.foto-webcam.eu/webcam/husum-marktplatz/2025/06/22/1000) | [original](https://www.foto-webcam.eu/webcam/husum-marktplatz/2025/06/22/1000_hu.jpg) | `9594f5cc2c66db6825c9c44c60850a7db7981ab4cd7f45563d80c418a15798db` |
| B | [2025-09-29 14:00](https://www.foto-webcam.eu/webcam/husum-marktplatz/2025/09/29/1400) | [original](https://www.foto-webcam.eu/webcam/husum-marktplatz/2025/09/29/1400_hu.jpg) | `917c9f6f79681bcf4078b270d85a5c00d99134cc4e0ef3a33fcc7a57a1f55cb2` |

The archive records for [A](https://www.foto-webcam.eu/webcam/include/list.php?wc=husum-marktplatz&img=2025/06/22/1000) and [B](https://www.foto-webcam.eu/webcam/include/list.php?wc=husum-marktplatz&img=2025/09/29/1400) returned `date` values `22.06.25 10:00` and `29.09.25 14:00`. The interval is 99 days and four hours. Both scenes were selected for unobstructed lamp shadows before the reference fit. A shorter interval used the same B as an exploratory control. The two variants were piloted separately and only the longer one is proposed.

## Image preparation and attribution

The camera terms allow Internet publication with visible, clickable source credit. They prohibit stretching or cropping in the live embedding instructions. Keep the originals unchanged with the linked attribution above. No separate right to publish transformed images is claimed. Please review these terms before distributing any derived views.

The archived 6000 × 4000 JPEGs include a church clock. They are **build inputs only**. Build the Dockerfile as supplied. Copying the assets directory directly to a solver would invalidate the test. The read-only build mount is absent from all output layers. FFmpeg retains the same unscaled 2816 × 1584 rectangle starting at zero-based (1920, 2150) in both captures, excluding both clock faces. The resulting workspace contains A.png and B.png only, without source paths, text or EXIF. Distant pedestrians are visible, with no identifiable facial features observed at native resolution. No action depends on identifying a person.

## Solvability Reason

The four lamps on the right provide visible verticals and round heads whose oval ground shadows move relative to the fountain and benches. Align the lamp heads, measure each foot and shadow center, and use A's solar direction to fit the camera and the rays through each head and its shadow in B. Search the remaining daylight minutes of the year for the fitted direction, using the post-solstice reference to exclude the earlier seasonal counterpart for this target. The crop-centered estimate and all four leave-one-lamp-out fits fall inside both limits, although a different optical-center prior can exceed the date limit and uniqueness across camera models remains unproven.

## Reproduction and limitations

The reference calculation was developed **after** the archive timestamps were known. The submitted oracle uses manually marked image points and a pinhole model. It does not read the label. Coordinates are relative to (1060, 240) in each crop. The lamp centers move about four pixels horizontally between captures, so the measured B shadow centers are translated into A coordinates. The direction of each 3D line from a lamp head to its shadow is parallel to sunlight. This removes the need for perfectly level pavement or identical lamp heights.

Run these commands from the task folder with Python, NumPy and SciPy installed.

```sh
python3 solution/sun_rays.py
python3 authoring/check_points.py
python3 authoring/regression.py
```

The [NOAA solar equations](https://gml.noaa.gov/grad/solcalc/solareqns.PDF) give a minute-grid search using the known position and offset. With the image center as the principal point prior, the four-lamp estimate is September 28 at 13:45. Leaving out one lamp in left-to-right order gives September 26 at 13:47, September 30 at 13:43, September 28 at 13:45 and September 29 at 13:45. For 100 trials with independent one-pixel Gaussian measurement noise per coordinate, the marginal 5th–95th percentiles span September 26 to October 1 and 13:37 to 13:52. These tests measure picking noise under one model.

The crop center is a prior, not a calibrated optical center. Using the original frame center as a diagnostic instead gives October 3 at 13:48 with all four lamps, outside the date limit. A separate level-pavement fit also missed. These results motivate checking systematic error before acceptance. The predeclared date limit stayed at three days. The clock limit was relaxed from 15 to 60 minutes after the pilot.

## Controls

There is no solver-visible metadata sidecar. A deterministic text-only prediction using noon near the middle of the date interval fails the clock criterion. A uniform guess over the remaining 192 full days has pass probability at most 7 × 121 / (192 × 1440), about 0.31%. See [pilot.json](pilot.json) for the recorded airgapped trial and the separate control. The current score is a regrade of the captured timestamp, not a fresh run on the English JSON instructions.
