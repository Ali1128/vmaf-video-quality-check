"""Generate a synthetic per-frame score file shaped like a real 23-minute episode.

No real media is involved: the numbers are produced from a seeded random walk with
three planted problems, so the output is identical every run.
"""
import json
import random
from pathlib import Path

FPS = 23.976
DURATION = 1421.5  # seconds
random.seed(7)

frames = int(DURATION * FPS)
scores = []
level = 94.5
for i in range(frames):
    level += random.uniform(-0.25, 0.25) + (94.5 - level) * 0.02
    scores.append(level + random.uniform(-0.8, 0.8))


def plant(start_s, end_s, depth, ramp=0.4):
    a, b = int(start_s * FPS), int(end_s * FPS)
    r = int(ramp * FPS)
    for i in range(a, b):
        edge = min(i - a, b - i, r) / r
        scores[i] -= depth * edge


plant(252.0, 303.0, 13.0)     # commercial-break mismatch: soft but long
plant(702.0, 729.0, 34.0)     # regional editorial difference: different picture
plant(1100.0, 1101.2, 22.0)   # one bad GOP
plant(1100.9, 1103.0, 18.0)   # ...immediately followed by another (should merge)
scores[5000] -= 60            # single-frame glitch (should be ignored)

payload = {
    "reference": {"path": "signal_house_s01e07_master_1080p.mov", "duration": DURATION, "fps": FPS,
                  "width": 1920, "height": 1080, "resolution": "1920x1080", "audio_streams": 2},
    "candidate": {"path": "signal_house_s01e07_stream_1080p.mp4", "duration": DURATION, "fps": FPS,
                  "width": 1920, "height": 1080, "resolution": "1920x1080", "audio_streams": 2},
    "metric": "vmaf",
    "scores": [round(max(0.0, min(100.0, s)), 2) for s in scores],
}
out = Path(__file__).parent.parent / "samples" / "episode07_scores.json"
out.write_text(json.dumps(payload, separators=(",", ":")))
print(f"{len(scores)} frames -> {out}")
