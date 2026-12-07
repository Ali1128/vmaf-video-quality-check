import json
from pathlib import Path

from vqcheck.cli import main
from vqcheck.metrics import parse_ssim_stats, parse_vmaf_log
from vqcheck.probe import MediaInfo, parse_ffprobe, preflight

FFPROBE = {
    "streams": [
        {"codec_type": "video", "avg_frame_rate": "24000/1001", "width": 1920, "height": 1080},
        {"codec_type": "audio"}, {"codec_type": "audio"},
    ],
    "format": {"duration": "1421.504"},
}


def test_parse_ffprobe():
    info = parse_ffprobe(FFPROBE, "ep07.mov")
    assert info.fps == 23.976
    assert info.resolution == "1920x1080"
    assert info.audio_streams == 2
    assert info.duration == 1421.504


def test_preflight_flags_duration_and_audio():
    ref = parse_ffprobe(FFPROBE)
    cand = MediaInfo("c.mp4", 1370.5, 23.976, 1280, 720, 1)
    notes = preflight(ref, cand)
    assert any("Duration differs by -51.00s" in n for n in notes)
    assert any("Resolution differs" in n for n in notes)
    assert any("Audio stream count" in n for n in notes)


def test_preflight_clean_pair_has_no_notes():
    ref = parse_ffprobe(FFPROBE)
    assert preflight(ref, ref) == []


def test_parse_vmaf_log():
    payload = {"frames": [{"frameNum": 0, "metrics": {"vmaf": 96.4}}, {"frameNum": 1, "metrics": {"vmaf": 78.2}}]}
    assert parse_vmaf_log(payload) == [96.4, 78.2]


def test_parse_ssim_stats_orders_by_frame():
    text = "n:2 Y:0.9 U:0.9 V:0.9 All:0.910000 (10.4)\nn:1 Y:0.99 U:0.99 V:0.99 All:0.987654 (19.0)\n"
    assert parse_ssim_stats(text) == [98.765, 91.0]


def test_analyze_command_writes_reports(tmp_path, capsys):
    sample = Path(__file__).parent.parent / "samples" / "episode07_scores.json"
    code = main(["analyze", str(sample), "--out", str(tmp_path)])
    assert code == 1  # ranges were found, so the exit code asks for attention
    report = json.loads((tmp_path / "report.json").read_text())
    assert report["ranges"], "sample episode should contain review ranges"
    assert "Ranges to review" in (tmp_path / "report.md").read_text()
