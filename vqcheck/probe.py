"""Thin ffprobe wrapper: the facts needed before two files can be compared."""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path


@dataclass(frozen=True)
class MediaInfo:
    path: str
    duration: float
    fps: float
    width: int
    height: int
    audio_streams: int

    @property
    def resolution(self) -> str:
        return f"{self.width}x{self.height}"


def parse_ffprobe(payload: dict, path: str = "") -> MediaInfo:
    """Build MediaInfo from ffprobe's JSON output."""
    streams = payload.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    if video is None:
        raise ValueError(f"no video stream found in {path or 'input'}")
    rate = video.get("avg_frame_rate") or video.get("r_frame_rate") or "0/1"
    fps = float(Fraction(rate)) if not rate.endswith("/0") else 0.0
    duration = float(payload.get("format", {}).get("duration") or video.get("duration") or 0.0)
    return MediaInfo(
        path=path,
        duration=duration,
        fps=round(fps, 3),
        width=int(video["width"]),
        height=int(video["height"]),
        audio_streams=sum(1 for s in streams if s.get("codec_type") == "audio"),
    )


def probe(path: str | Path) -> MediaInfo:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        capture_output=True, text=True, check=True,
    )
    return parse_ffprobe(json.loads(result.stdout), str(path))


def preflight(reference: MediaInfo, candidate: MediaInfo, duration_tolerance: float = 0.5) -> list[str]:
    """Differences an operator should know about before trusting frame scores."""
    notes: list[str] = []
    delta = candidate.duration - reference.duration
    if abs(delta) > duration_tolerance:
        notes.append(
            f"Duration differs by {delta:+.2f}s. Frames after the first edit will not line up, "
            "so scores past that point describe a different picture."
        )
    if reference.fps and candidate.fps and abs(reference.fps - candidate.fps) > 0.01:
        notes.append(f"Frame rate differs ({reference.fps} vs {candidate.fps}); the candidate is resampled before scoring.")
    if reference.resolution != candidate.resolution:
        notes.append(f"Resolution differs ({reference.resolution} vs {candidate.resolution}); the candidate is scaled to the reference.")
    if reference.audio_streams != candidate.audio_streams:
        notes.append(f"Audio stream count differs ({reference.audio_streams} vs {candidate.audio_streams}).")
    return notes
