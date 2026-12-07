import pytest

from vqcheck.ranges import decide, find_review_ranges, smooth, summarize, timecode

FPS = 24.0


def series(length, dips):
    """A clean 95-score series with (start_s, end_s, value) dips."""
    scores = [95.0] * length
    for start, end, value in dips:
        for i in range(int(start * FPS), int(end * FPS)):
            scores[i] = value
    return scores


def test_clean_series_has_no_ranges():
    assert find_review_ranges([95.0] * 240, FPS) == []


def test_single_dip_is_reported_with_times():
    scores = series(240, [(4.0, 6.0, 60.0)])
    (found,) = find_review_ranges(scores, FPS, smooth_window=1)
    assert found.start == pytest.approx(4.0)
    assert found.end == pytest.approx(6.0)
    assert found.severity == "fail"
    assert found.min_score == 60.0


def test_short_blip_is_ignored():
    scores = series(240, [(4.0, 4.2, 40.0)])
    assert find_review_ranges(scores, FPS, min_duration=0.5, smooth_window=1) == []


def test_nearby_dips_merge_into_one_range():
    scores = series(480, [(4.0, 5.0, 80.0), (5.5, 6.5, 80.0)])
    found = find_review_ranges(scores, FPS, merge_gap=1.0, smooth_window=1)
    assert len(found) == 1
    assert found[0].start == pytest.approx(4.0)
    assert found[0].end == pytest.approx(6.5)
    assert found[0].severity == "review"


def test_distant_dips_stay_separate():
    scores = series(480, [(2.0, 3.0, 80.0), (10.0, 11.0, 50.0)])
    found = find_review_ranges(scores, FPS, smooth_window=1)
    assert [r.severity for r in found] == ["review", "fail"]


def test_dip_running_to_the_last_frame_is_closed():
    scores = series(240, [(9.0, 10.0, 60.0)])
    (found,) = find_review_ranges(scores, FPS, smooth_window=1)
    assert found.end_frame == 239


def test_smoothing_keeps_length_and_softens_spikes():
    scores = [95.0] * 20
    scores[10] = 0.0
    out = smooth(scores, 5)
    assert len(out) == 20
    assert out[10] == pytest.approx(76.0)


def test_invalid_fps_raises():
    with pytest.raises(ValueError):
        find_review_ranges([90.0], 0)


def test_timecode_formatting():
    assert timecode(0) == "00:00:00.000"
    assert timecode(3723.5) == "01:02:03.500"


def test_summary_and_decision():
    scores = series(240, [(4.0, 6.0, 60.0)])
    assert summarize(scores)["min"] == 60.0
    ranges = find_review_ranges(scores, FPS, smooth_window=1)
    assert decide(ranges, []).startswith("Human review required")
    assert decide([], ["Duration differs"]) == "Human review"
    assert decide([], []) == "No differences found above threshold"
