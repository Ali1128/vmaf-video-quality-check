"""Export one still from the middle of each review range, reference beside candidate."""
from __future__ import annotations

import subprocess
from pathlib import Path

from .ranges import ReviewRange


def export_stills(reference_path: str, candidate_path: str, ranges: list[ReviewRange], out_dir: str | Path, width: int = 640) -> list[Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for i, r in enumerate(ranges, 1):
        at = (r.start + r.end) / 2
        target = out / f"range-{i:02d}_{at:08.3f}s.jpg"
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
             "-ss", f"{at:.3f}", "-i", reference_path, "-ss", f"{at:.3f}", "-i", candidate_path,
             "-filter_complex", f"[0:v]scale={width}:-2[a];[1:v]scale={width}:-2[b];[a][b]hstack=inputs=2",
             "-frames:v", "1", "-q:v", "3", str(target)],
            check=True,
        )
        written.append(target)
    return written
