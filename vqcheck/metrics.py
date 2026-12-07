"""Run ffmpeg and return one quality score per frame.

VMAF is used when the local ffmpeg was built with libvmaf. SSIM is the fallback so the
tool still works on a stock ffmpeg; SSIM is rescaled to 0-100 so thresholds read the same way.
"""
from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

from .probe import MediaInfo


def available_metrics() -> list[str]:
    out = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    found = []
    if re.search(r"\blibvmaf\b", out):
        found.append("vmaf")
    if re.search(r"\bssim\b", out):
        found.append("ssim")
    return found


def _scale_chain(reference: MediaInfo) -> str:
    fps = f",fps={reference.fps}" if reference.fps else ""
    return (
        f"[0:v]scale={reference.width}:{reference.height}:flags=bicubic{fps},setpts=PTS-STARTPTS[dist];"
        f"[1:v]setpts=PTS-STARTPTS{fps}[ref];"
    )


def parse_vmaf_log(payload: dict) -> list[float]:
    return [float(frame["metrics"]["vmaf"]) for frame in payload.get("frames", [])]


_SSIM_LINE = re.compile(r"n:(\d+).*?\bAll:([0-9.]+)")


def parse_ssim_stats(text: str) -> list[float]:
    """ffmpeg's ssim stats file -> 0-100 scores, in frame order."""
    rows = sorted((int(m.group(1)), float(m.group(2))) for m in _SSIM_LINE.finditer(text))
    return [round(value * 100, 3) for _, value in rows]


def score_frames(reference_path: str, candidate_path: str, reference: MediaInfo, metric: str = "auto") -> tuple[str, list[float]]:
    """Return (metric_used, per-frame scores on a 0-100 scale)."""
    usable = available_metrics()
    if metric == "auto":
        metric = "vmaf" if "vmaf" in usable else "ssim"
    if metric not in usable:
        raise RuntimeError(f"ffmpeg on this machine cannot compute {metric}; available: {', '.join(usable) or 'none'}")

    with tempfile.TemporaryDirectory() as tmp:
        log = Path(tmp) / "scores.log"
        if metric == "vmaf":
            tail = f"[dist][ref]libvmaf=log_fmt=json:log_path={log}:n_threads=4"
        else:
            tail = f"[dist][ref]ssim=stats_file={log}"
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", candidate_path, "-i", reference_path,
             "-filter_complex", _scale_chain(reference) + tail, "-f", "null", "-"],
            check=True,
        )
        text = log.read_text()
    scores = parse_vmaf_log(json.loads(text)) if metric == "vmaf" else parse_ssim_stats(text)
    return metric, scores
