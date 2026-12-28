# Mapping stationary lights through a scattering screen

## Experimental source

Y. Jauregui-Sánchez, H. Penketh and J. Bertolotti (2022), [Tracking moving objects through scattering media via speckle correlations](https://doi.org/10.1038/s41467-022-33470-y), Nature Communications 13, 5779. [Archived raw data and display patterns](https://doi.org/10.5281/zenodo.6124320), Figure 3.zip, MD5 `c151e4e32125e8f38addbcb5299b6d3e`. The source and this adaptation of the measurements and annotations are distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). All changes are described below. No endorsement is implied.

The authors displayed a moving star on a field of stationary disks using a digital micromirror device (DMD). A camera recorded scattered light through a ground-glass diffuser. Their paper studies tracking a moving object. Here the moving object's path is supplied as a calibration reference and the unknown is the two-dimensional layout of all stationary disks. This is **III. Super-Decoding**. No direct image, source filename, screenshot of a correlation map, device metadata or answer overlay is included in the solver workspace.

## Solvability Reason

Across frames 1–27 the shared speckle field contains a weak translated component from the known star, which moves ten display pixels along each axis between exposures. Measuring its translation after removing the stationary background determines the scale and orientation, and aligning the cross-correlations of the moving and stationary signals makes one peak accumulate per fixed disk. Two estimators that read only the video locate all 17 centers within 3.95 display pixels of the independently stored patterns and within 1.11 pixels of one another. An inclusive radius of 8 pixels exceeds these observed errors and the minimum measured separation of 46 pixels makes the 17 accepted regions disjoint.

## How the media and labels were separated

- **Input.** Read `Figure 3/Img1 .txt` through `Img27 .txt`, each a 900 × 900 camera intensity matrix. Encode as grayscale using the same rule for every sample, clipping floor((I − 560)/3) to [0,255]. This clips 153 high samples out of 21,870,000 and none at the low end. Repackage the 27 measured exposures in their original order with lossless H.264, no sound, at 3 frames per second. Playback rate is for inspection. No random patterns, synthetic scattering, or extra motion are added.
- **GT.** Read the separate programmed display files `Random_000.png` through `Random_026.png`. Use rows [544,1056) and columns [1024,1536) of the original 1600 × 2560 raster. Keep the original display orientation. The origin is the upper-left pixel of this central 512 × 512 crop. The intersection of all positive masks removes the translating star. The x and y means of each 8-connected remainder give the 17 fixed centers. Only this computation supplies the official coordinates.
- **Registration.** The star is a translated template. Its nominal center is given to 0.1 pixel. In 26 unobstructed patterns its measured centroid differs by at most 0.036 pixel. In the seventh the moving and fixed shapes overlap by 17 pixels. The given path refers to the full translated template. It fixes the origin, and the no-reflection condition resolves the handedness ambiguity left by a single known direction. Changing the segmentation cutoff among 0, 31, 80, 127, 175 and 223 shifts the stationary centers by at most 0.139 pixel.
- **Verifier.** Predictions are display coordinates, not camera coordinates. Order is immaterial. The verifier uses exact rational comparisons against the stored decimal coordinates and requires every distinct disk to be covered within 8 pixels once. It rejects additional fields, duplicate keys, malformed shapes, invalid numbers and repeated solutions. The 20 regression cases include a point exactly on a radius and another just outside.

## Observation model and limitations

The optical memory effect retains local correlations between patterns from nearby source positions. A translated source generates a shifted statistical signal in the speckle pattern over a finite range. A whole image need not translate rigidly. Removing the time mean isolates residual signal from the guide star and noise. The estimated sensor step is about (−2.2845, −2.0820) pixels per (10,10) display pixels. One nonzero vector determines a direct planar similarity when reflections have been excluded. No fitted map of the stationary centers or true rotation is supplied to either solver.

The reference measures displacement at multiple time lags, then shifts each moving-to-static correlation map into a common coordinate system. It finds the 17 strongest spatially separated local peaks and refines them by subpixel interpolation. The weakest selected peak is about 1.79 times the strongest rejected one. The second algorithm estimates motion from all pairs, separates the moving field in the frequency domain and locates peaks after mapping its correlation image back to display coordinates. Both algorithms use the same measured movie and the same underlying optical effect. The display labels are independent of the camera measurements.

The validation is empirical for this experiment. Spatially varying scattering, drift and camera noise prevent an exact pixelwise inversion claim. The tolerance corresponds to about 1.75 sensor pixels. It is less than half a disk radius and comfortably larger than the observed errors. Nine of ten tested bandpasses recover all 17 centers. A wider smoothing kernel confuses weak peaks, recovering 15. Keeping alternating terms when accumulating correlations after global calibration still recovers all centers. Reversing or shuffling video frames while retaining the given forward calibration causes this estimator to fail. This is an order control, not an impossibility proof for other approaches. These tests were developed on this record and are not a cross-scene evaluation.

## Reproduction

Use Python 3.11+, NumPy, SciPy, OpenCV and FFmpeg with libx264. Run from the task root with a fresh build destination. Encoder versions may affect the compressed file hash. The audit checks equality of all decoded intensity values.

```sh
python3 -B authoring/build.py '/path/to/Figure 3.zip' /tmp/rebuilt
python3 -B authoring/audit.py '/path/to/Figure 3.zip'
python3 -B authoring/regression.py
python3 -B solution/reference.py /tmp/rebuilt/environment/assets/answer.json
```

OpenAI Codex assisted in source selection, task design, coding, preparation, verification and writing. No model labeled the experimental data. The work uses the public measurements and a new implementation rather than executing the MATLAB examples in the archive.

## Split-camera controls and blind pilot

The independent half-field controls mask the unused sensor pixels at a fixed gray value of 94 before any calibration or reconstruction. Using only the left, right, upper or lower half of each exposure independently yields all 17 correct centers. The worst error across these four runs is 6.40 pixels. All 20 tested rectangular windows recover the full layout. These checks support the chosen tolerance on this camera record.

A standalone GPT-6.3 Astra xhigh pilot via Codex CLI with web search disabled and a network-isolated Docker task workspace returned reward 1. The agent process took 451.52 seconds and made 31 successful workspace calls. The run recovered all 17 distinct centers, with 0.80 pixel mean and 2.85 pixel maximum error. This shows accurate optical reconstruction given the guide trajectory. The pilot passed. The time includes computation and tool use, and is not a measurement of private reasoning time. The attached pilot includes the complete point list, regrade, hashes and tool timing. The hidden static constellation is reconstructed from real diffuse measurements despite the absence of directly visible disk edges. We include this as a frontier pass with a meaningful visual bottleneck, without claiming a flagship failure.
