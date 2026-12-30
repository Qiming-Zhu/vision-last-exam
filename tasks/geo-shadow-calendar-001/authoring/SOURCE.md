# Reading a calendar across two views of Husum

This revision replaces the earlier fixed-view pair in place. It keeps one task and one timestamp. The two exposures come from different photographers, viewpoints and years. The two images contain no camera calibration file or survey measurements.

## Solvability Reason

The two pedestrians near the bottom of A cast visible shadows, and the low fountain apron, a circular utility cover and two lamp bases identify matching locations in B. The reference time anchors the solar bearing in A, the ground landmarks transfer that bearing between views, and four lamp caps, feet and elliptical shadows in B constrain solar elevation and azimuth. The sun direction admits a spring and a late-summer date, but B has a dense broadleaf canopy and flowering planters, unlike the sparse trees in the same square in mid-April. The late-summer estimate is inside both limits at all five tested camera centers and on both separate control exposures, although larger point errors can exceed the limits and vegetation alone cannot prove the season.

## Sources and processing

- **A** is [Tine-Brunnen und Marienkirche auf dem Markt in Husum](https://commons.wikimedia.org/wiki/File:Husum_-_Markt%2BTine-Brunnen%2BSt._Marienkirche_03_ies.jpg) by Frank Vincentz, 2 July 2013, [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). Its camera clock reports 11:07:57. The church clock shows approximately 12:06 local summer time. A [nearby exposure](https://commons.wikimedia.org/wiki/File:Husum_-_Markt%2BTine-Brunnen%2BSt._Marienkirche_01_ies.jpg) shows a similar offset. The prompt uses the church reading, whose absolute accuracy is unverified. The visible clock in A repeats information given in the question.
- **B** is the [25 August 2025, 16:00 local archive exposure](https://www.foto-webcam.eu/webcam/husum-marktplatz/2025/08/25/1600) from the old town hall, © [www.foto-webcam.eu](https://www.foto-webcam.eu/webcam/husum-marktplatz/) and Stadt Husum. The archive's minute label agrees with its image path. This label in UTC+02:00 determines the ground truth independently of the shadow measurements, model outputs and clock in A. No year is scored.
- The location is at the [Tine fountain](https://commons.wikimedia.org/wiki/Category:Tine-Brunnen_(Husum)). See [archive.json](archive.json) for both original file URLs and checksums and [NOTICE](../NOTICE) for attribution and modifications. The [camera terms](https://www.foto-webcam.eu/webcam/husum-marktplatz/infos/) require clickable credit for online publication and specify that live embeds must not be cropped. The repository stores the unmodified archive JPEG. The working view of B is extracted locally during the build.
- A was downsampled to 1440 × 960 with Lanczos, converted to PNG and stripped of metadata. Small [facial regions](reference_regions.json) were blurred, preserving the two measured head tops. The build retains B's 2816 × 1584 rectangle at (1920, 2150) within the 6000 × 4000 archive image, excluding the clock. It blurs a small face near the fountain. Neither the build inputs nor authoring files are present in the solver workspace. Only A.png and B.png are available.
- The pair was chosen for shared landmarks, visible shadows and the change of viewpoint. The same B was also evaluated with a separate fixed-camera reference. The submitted pair was not selected by filtering on agreement with a reference script. Fixed-camera pilot results do not count as trials of this task.

## What can be inferred

A separate Codex assistant read the image points before consulting B's timestamp. [Measurements and assumptions](measurements.md) and the [frozen calculation](../solution/recover.py) make the resulting check reproducible. The script replays measured points. It does not find the landmarks automatically. The only direct pixel measurement in the solution wrapper is a tree-canopy check in B. The median normalized excess-green index in the specified patch is about 0.155. The 0.05 cutoff encodes the scene-specific judgment about foliage.

Geometry gives April 12 at 15:43 or September 2 at 15:42. See [nominal output](nominal.txt). The latter is eight days late and 18 minutes early. A calendar cannot be recovered uniquely from solar direction alone. For example, April 17 at approximately 15:57 and the actual B exposure have nearly the same sun direction. The [April 17 archive view at 16:00](https://www.foto-webcam.eu/webcam/husum-marktplatz/2025/04/17/1600) gives an external check on tree cover. Solvers do not see this comparison image.

## Calibration evidence for the revised limits

The previous three-day date window has been removed. The present two limits were fixed before the cross-view trials. The following diagnostics test their sensitivity and do not alter the answer or select measurements.

| Assumed principal point of B in working pixels | Estimate for the leafy branch | Signed error in days and minutes |
|---|---|---|
| (1408, 792), supplied image center | Sep 2, 15:42 | +8, −18 |
| (1326, 556.5) | Sep 2, 15:35 | +8, −25 |
| (1244, 321) | Sep 2, 15:29 | +8, −31 |
| (1162, 85.5) | Sep 3, 15:21 | +9, −39 |
| (1080, −150), original frame center | Sep 3, 15:13 | +9, −47 |

[Joint sensitivity test](calibration.py) and [results](calibration.txt) use a fresh seed 254 at each setting and 500 draws of independent uniform error per coordinate. The shared lamp feet receive the same error in both fits. With ±1 pixel the two endpoint priors pass 484/500 and 461/500 respectively. With ±2 pixels the figures fall to 416/500 and 389/500. These are conditional perturbation checks, not estimated model accuracy or a coverage guarantee. [Further checks](sensitivity.txt) vary focal length, roll, point omissions and spacing. At extreme assumed focal lengths the date can miss by 16 days.

Two other exposures were designated before measuring their fit errors. Both had four visible lamp shadows. The analyst knew their dates. With A and the camera-fitting procedure held fixed, fresh shadow centers and a one-pixel translation on each axis give the following results.

| Control exposure | Estimate | Signed error in days and minutes |
|---|---|---|
| [Aug 18, 16:00](https://www.foto-webcam.eu/webcam/husum-marktplatz/2025/08/18/1600) | Aug 26, 15:42 | +8, −18 |
| [Aug 20, 16:00](https://www.foto-webcam.eu/webcam/husum-marktplatz/2025/08/20/1600) | Aug 28, 15:41 | +8, −19 |

Both controls pass and show a systematic offset close to the date boundary. They cover the same hour and season. [Control points](controls/marks.json) and [all control scores](controls/scores.csv) include the variants without translation and five ellipse thresholds. No fitted offset from these controls is applied to B.

## Model evaluation and baselines

Two local, independent GPT-6.3 Astra xhigh runs used Codex CLI through a Harbor 0.3.0 adapter with Python and image viewing, network mode none, web search disabled and a 5,400-second limit. Both had the same two photographs and the same JSON question. Neither saw the scoring paragraph. The public version adds that paragraph and local facial blurring. The Linux build also changes some B color values by at most two levels per channel outside the blur relative to the tested decode. The saved answers were checked with the same judge. These are pilot results, not fresh inference on the final build.

| Run | Submitted | Time used | Error in days and minutes | Reward |
|---|---|---|---|---|
| [First](pilot.json) | Aug 24, 16:23 | 3010.07 s | −1, +23 | 1 |
| [Repeat, Fast requested](repeat.json) | Aug 27, 16:15 | 2037.91 s | +2, +15 | 1 |

Both runs passed. The second run's recorded tools show a two-camera fit using fountain geometry, streetlights and pedestrian shadows. It also checked perspective with the round clock face in A, compared seasonal evidence and checked the fountain shadow. This is a candidate for human difficulty review under §2.2. The result does not demonstrate a frontier failure. Locating and identifying the measurements across the views remains essential to the reference method.

Post-hoc prompt-only probes copying A or pairing its date with mean solar noon (13:24) score 0. There are no sidecars. A uniform valid minute over a 366-day calendar succeeds with probability 21 × 121 / (366 × 1440), about 0.48%. A separate registration diagnostic tried SIFT and ORB at 1060 and 1440 pixels wide, Lowe ratios 0.65, 0.75, 0.85 and 0.90, and affine RANSAC thresholds 3 and 8 normalized pixels. Four of 32 settings failed to produce a transform. The smallest median transfer error at the seven ground landmarks on the public inputs was 254 pixels at 1060-pixel width. This tests a generic alignment shortcut only.

## Reproduction

Run the following from the task root using Python, NumPy, SciPy and Pillow. The diagnostic programs read archived coordinates. The official oracle uses the two workspace images and the marked coordinates in the solution directory. Both pilot answers are included in the regression tests.

```sh
python3 -B solution/recover.py
python3 -B authoring/calibration.py
python3 -B authoring/controls/predict.py
python3 -B authoring/regression.py
```
