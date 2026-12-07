"""Turn a per-frame score series into a short list of ranges a person should look at."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from statistics import fmean


@dataclass(frozen=True)
class ReviewRange:
    start_frame: int
    end_frame: int  # inclusive
    start: float    # seconds
    end: float      # seconds
    min_score: float
    mean_score: float
    severity: str   # "review" or "fail"

    @property
    def duration(self) -> float:
        return round(self.end - self.start, 3)

    def to_dict(self) -> dict:
        return {**asdict(self), "duration": self.duration,
                "start_tc": timecode(self.start), "end_tc": timecode(self.end)}


def timecode(seconds: float) -> str:
    """Seconds -> HH:MM:SS.mmm"""
    ms = int(round(max(seconds, 0.0) * 1000))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"


def smooth(scores: list[float], window: int) -> list[float]:
    """Centered moving average. One bad frame should not open a review range on its own."""
    if window <= 1 or len(scores) < 2:
        return list(scores)
    half = window // 2
    out = []
    for i in range(len(scores)):
        lo, hi = max(0, i - half), min(len(scores), i + half + 1)
        out.append(fmean(scores[lo:hi]))
    return out


def find_review_ranges(
    scores: list[float],
    fps: float,
    review_below: float = 85.0,
    fail_below: float = 70.0,
    min_duration: float = 0.5,
    merge_gap: float = 1.0,
    smooth_window: int = 5,
) -> list[ReviewRange]:
    """Find stretches where quality stays under `review_below`.

    - Runs shorter than `min_duration` seconds are ignored (single-frame noise).
    - Runs separated by less than `merge_gap` seconds are merged, so one scene with a
      flickering score is reported once instead of a dozen times.
    - A range is "fail" if any raw frame in it drops under `fail_below`.
    """
    if fps <= 0:
        raise ValueError("fps must be positive")
    if not scores:
        return []
    smoothed = smooth(scores, smooth_window)

    runs: list[list[int]] = []
    start = None
    for i, value in enumerate(smoothed):
        if value < review_below and start is None:
            start = i
        elif value >= review_below and start is not None:
            runs.append([start, i - 1])
            start = None
    if start is not None:
        runs.append([start, len(smoothed) - 1])

    merged: list[list[int]] = []
    gap_frames = merge_gap * fps
    for run in runs:
        if merged and run[0] - merged[-1][1] - 1 <= gap_frames:
            merged[-1][1] = run[1]
        else:
            merged.append(run)

    found = []
    for first, last in merged:
        if (last - first + 1) / fps < min_duration:
            continue
        window = scores[first:last + 1]
        low = min(window)
        found.append(ReviewRange(
            start_frame=first, end_frame=last,
            start=round(first / fps, 3), end=round((last + 1) / fps, 3),
            min_score=round(low, 2), mean_score=round(fmean(window), 2),
            severity="fail" if low < fail_below else "review",
        ))
    return found


def summarize(scores: list[float]) -> dict:
    if not scores:
        return {"frames": 0}
    ordered = sorted(scores)
    pick = lambda q: ordered[min(len(ordered) - 1, int(q * len(ordered)))]
    return {
        "frames": len(scores),
        "mean": round(fmean(scores), 2),
        "min": round(ordered[0], 2),
        "p1": round(pick(0.01), 2),
        "p5": round(pick(0.05), 2),
        "median": round(pick(0.5), 2),
    }


def decide(ranges: list[ReviewRange], preflight_notes: list[str]) -> str:
    """The tool never passes or fails a file by itself when anything looks off."""
    if any(r.severity == "fail" for r in ranges):
        return "Human review required (failing range)"
    if ranges or preflight_notes:
        return "Human review"
    return "No differences found above threshold"
