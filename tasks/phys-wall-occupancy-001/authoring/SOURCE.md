# Relay-wall occupancy

Adapted from [NLOS-Track v1](https://www.kaggle.com/datasets/againstentropy1/nlos-track) by AgainstEntropy1, the dataset for [Propagate And Calibrate](https://againstentropy.github.io/NLOS-Track/) by Yihao Wang, Zhigang Wang, Bin Zhao, Dong Wang, Mulin Chen and Xuelong Li, CVPR 2023. The adapted video and derived labels are shared under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) for noncommercial use only.

## Input and independent ground truth

The five paired real-shot windows 0000 through 0004 each contain 250 wall frames in `video_128.npy` and the corresponding overhead positions in `route.mat`. The first 130 images and coordinates of each later window exactly match the last 130 of its predecessor. Keep the first window and the last 120 pairs of each additional window. This yields 730 distinct frames. All 730 upper panels match the original arrays pixel for pixel when decoded with OpenCV in BGR order. The silent lossless video plays at 25 fps.

The first coordinate in the overhead `route` array gives the horizontal position on a normalized scale. The marker center equals this coordinate multiplied by 127 and rounded to the nearest pixel in every calibration frame. Rows 129–144 are constant in the remaining 480 frames. The verifier uses eight counts from these held-out overhead measurements, each the number of positions at least 0.5 in one successive 60-frame block. The true midpoint crossings in the test section occur at the first sample on each new side, with 1-based frame indices. Moving the overhead threshold to 0.49 or 0.51 changes no block by more than two frames.

## Solvability Reason

The yellow marker in rows 129–144 of frames 1–250 identifies the hidden walker's side and direction as the spatial distribution of reflected light changes in the 128 × 128 wall above it. Normalize a 16 × 16 grid of wall patch means by frame brightness, suppress slow drift and fit a ridge regression to the marker centers, then count estimates at or above 0.5 in each successive block of 60 unmarked frames. The calibration fixes the left–right orientation, and the four isolated side changes recovered from the video occur at frames 283, 454, 540 and 726, within one frame of the independent overhead crossings at 283, 454, 539 and 726. Moving the decision threshold by half a gauge pixel leaves every block within two frames of its reference, inside the five-frame tolerance.

## Recoverability and limitations

The input-only reference uses an 8 × 8 pixel mean for each wall patch, a Gaussian temporal smoothing width of 4 frames and a slow baseline of 80 frames applied to the smoothed signal. The ridge penalty is 1% of the mean diagonal of the centered training Gram matrix. The resulting count vector `[32, 0, 0, 37, 49, 0, 0, 5]` differs from the independently measured `[32, 0, 0, 37, 48, 0, 0, 5]` by a single frame in block five. The regression estimates the side at each sample. Only these side decisions enter the task, and precise metric positions away from the threshold are not implied. The earlier period-matching attempt in `wall_baseline.py` missed the first count by 15 frames.

Development included exploration with access to the overhead measurements. A local diagnostic grid on the 16 × 16 patch layout varied the two temporal widths over {3, 4, 5} and {60, 70, 80} frames and the relative ridge penalty over {0.005, 0.01, 0.02}. All 27 settings passed. A wider sweep including coarser grids and alternative filters passed in 245 of 480 cases. Taking the pointwise median of all 480 prediction curves also passed. In 1,000 simulated trials with independent uniform offsets of up to half a pixel added to each marker position, the 95th percentile of the largest count error was two frames and the maximum was five. These are sensitivity tests on this recording. They cannot provide a universal worst-case bound or establish a unique inverse for arbitrary hidden motion.

Simple controls failed when replacing the wall by a constant after calibration, relying on mean brightness alone, or repeating the marker with any fixed period from 125 through 375 frames. Independently shuffling the marker order or the test reflections gave zero passes in 25 trials each. A sparse control kept every calibration frame but only one wall frame at the same offset in each 60-frame test block and reconstructed intervening means by linear interpolation. Eleven of 60 offsets passed. Five of the eight counts admit a zero prediction within tolerance. The challenge is the spatial decoding of diffuse light. This task does not demand exact recovery of all 480 individual positions.

## Additional check on block placement

The video-only prediction disagrees with the overhead side at exactly one unmarked frame (539). Thus every one of the 421 possible length-60 windows entirely inside the unmarked segment differs by at most one frame. They are overlapping windows of this clip, not independent replications. The column pairs in trace.csv allow direct recomputation. The calibration parameters were explored using this recording.

## Reproduction

Use Python with NumPy, SciPy and OpenCV. Run from the task directory, with the original `real-shot/0000` through `real-shot/0004` directories present only for the audit command. The audit also accepts flat files named `0000_route.mat` and `0000_video.zip` through `0004_route.mat` and `0004_video.zip`.

```sh
work=$(mktemp -d)
cp environment/assets/input.mp4 "$work/"
python3 solution/reference.py "$work/answer.json"
python3 authoring/verify_wall.py . /path/to/real-shot /tmp/wall-audit
```

The reference program reads only `input.mp4` next to its output path. The audit checks the raw source, decoded panels, original route labels, scoring boundaries and sensitivity controls. The resulting `audit.json`, `trace.csv`, `controls.json` and `parameter_checks.json` contain evaluation evidence and must stay outside the solver environment.
