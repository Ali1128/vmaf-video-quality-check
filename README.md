# Video Quality Check (VMAF)

Compares a transcode against its source frame by frame and turns thousands of scores into a short list of time ranges a person should watch. Uses VMAF when ffmpeg has it and falls back to SSIM when it does not, so it runs on a stock ffmpeg.

![Review view from the portfolio case study (fictional values)](docs/vmaf-demo.jpg)

*Review view from the portfolio case study (fictional values).*

## Run it

```sh
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q                                             # 16 tests

vqcheck analyze samples/episode07_scores.json         # no media needed

./scripts/make_test_clips.sh                          # builds a reference and a damaged transcode
vqcheck compare samples/clips/reference.mp4 samples/clips/candidate.mp4 --out report --stills
```

`samples/example-report/` holds the output of that last command: the tool finds both planted problems (blur from 6s to 9s, heavy noise from 15s to 17.5s) and exports a side-by-side still for each.

## Deploy

It is a Python package with no runtime dependencies beyond ffmpeg. Install it on a workstation, bake it into a container next to ffmpeg, or call `vqcheck compare` from a watch folder or CI job. The exit code is 1 when anything needs review, so it can gate a pipeline.

## How it is built

- **Ranges, not frames.** Dips are smoothed, short blips are ignored and nearby dips are merged, so one bad scene is reported once.
- **Two levels.** Under the review line a range is flagged; if any frame drops under the fail line the range is marked failing.
- **Check before scoring.** Duration, frame rate, resolution and audio stream differences are reported first, because scores after an edit describe a different picture.
- **It never passes a file by itself when something looks off.** The decision is "human review" with timecodes and stills.
- **Re-run without re-encoding.** Per-frame scores can be saved and re-analysed with different thresholds.

## What is in this repository

| Path | What it is |
| --- | --- |
| `vqcheck/ranges.py` | Smoothing, range detection, merging, decision |
| `vqcheck/metrics.py` | ffmpeg VMAF / SSIM runs and log parsing |
| `vqcheck/probe.py` | ffprobe facts and pre-flight differences |
| `vqcheck/report.py, frames.py` | JSON and Markdown reports, side-by-side stills |
| `samples/episode07_scores.json` | Synthetic 23-minute episode with three planted problems |
| `samples/example-report/` | Real output from the generated test clips |
| `scripts/` | Sample data and test clip generators |
| `tests/` | Range rules, parsing, end-to-end analyze |

## Background

Compared two versions of the same episode and exported representative screenshots of detected differences.

**The problem**

- Two episode files could appear similar while containing editorial, timing or technical differences.
- Manual comparison was slow and easy to lose track of when mismatches occurred across many time ranges.
- Reviewers needed representative screenshots and technical context, not just a pass/fail result.

**Limits**

- The exact original source implementation is not available in this repo.
- The public page demonstrates the workflow concept, not private production code.
- Media-analysis thresholds would need calibration by content type and review need.

## About this code and data

The original prototype compared real episode versions inside a private media-operations environment, so its source and media are not public. This repository is a clean public implementation of the same workflow. The sample scores are generated; the test clips are ffmpeg test patterns.

All data in this repository is synthetic and is produced by the scripts in `scripts/`. No real people, titles, studios or records are included.

Built with AI coding assistance. I defined the problem, the rules, the safeguards and the tests each project has to pass.

---

Ali Aslam · [Portfolio](https://ali1128.github.io/ali-aslam-portfolio/) · [LinkedIn](https://www.linkedin.com/in/aliaslam2/) · MIT licence
