from typing import Any

from reels.domain.scene_audio import scene_audio_hash, scene_duration
from reels.domain.script_schema import check_script

EMOTIONS = ["neutral", "happy"]
STYLES = ["news"]


def _scene(n: int, **over: Any) -> dict[str, Any]:
    scene = {
        "n": n,
        "voiceover": "ഹലോ",
        "emotion": "happy",
        "style": None,
        "on_screen_text": "ഹായ്",
        "visual": "v",
    }
    return {**scene, **over}


def _script(**over: Any) -> dict[str, Any]:
    script = {"title": "t", "caption": "c", "hashtags": ["#a"], "scenes": [_scene(1), _scene(2), _scene(3)]}
    return {**script, **over}


def test_valid_script() -> None:
    checked = check_script(_script(), EMOTIONS, STYLES)
    assert checked.errors == [] and checked.script is not None
    assert [s.n for s in checked.script.scenes] == [1, 2, 3] and checked.script.hashtags == ["#a"]


def test_scene_count_limits() -> None:
    assert (
        "scenes has 2 entries"
        in check_script(_script(scenes=[_scene(1), _scene(2)]), EMOTIONS, STYLES).errors[0]
    )
    nine = [_scene(i) for i in range(9)]
    assert "scenes has 9 entries" in check_script(_script(scenes=nine), EMOTIONS, STYLES).errors[0]
    eight = [_scene(i) for i in range(8)]
    assert check_script(_script(scenes=eight), EMOTIONS, STYLES).errors == []


def test_text_limits() -> None:
    long_vo = [_scene(1, voiceover="a" * 221), _scene(2), _scene(3)]
    assert any("voiceover" in e for e in check_script(_script(scenes=long_vo), EMOTIONS, STYLES).errors)
    ok_vo = [_scene(1, voiceover="a" * 220), _scene(2), _scene(3)]
    assert check_script(_script(scenes=ok_vo), EMOTIONS, STYLES).errors == []
    long_ost = [_scene(1, on_screen_text="a" * 41), _scene(2), _scene(3)]
    assert any("on_screen_text" in e for e in check_script(_script(scenes=long_ost), EMOTIONS, STYLES).errors)
    assert any("caption" in e for e in check_script(_script(caption="a" * 2001), EMOTIONS, STYLES).errors)
    assert check_script(_script(caption="a" * 2000), EMOTIONS, STYLES).errors == []


def test_hashtags() -> None:
    assert check_script(_script(hashtags=["#a"] * 16), EMOTIONS, STYLES).errors
    assert check_script(_script(hashtags=["#a"] * 15), EMOTIONS, STYLES).errors == []
    assert check_script(_script(hashtags=["nohash"]), EMOTIONS, STYLES).errors
    assert check_script(_script(hashtags="#a"), EMOTIONS, STYLES).errors


def test_emotion_and_style_come_from_the_lists() -> None:
    bad = [_scene(1, emotion="furious"), _scene(2, style="rap"), _scene(3, style="news")]
    errors = check_script(_script(scenes=bad), EMOTIONS, STYLES).errors
    assert len(errors) == 2 and "furious" in errors[0] and "rap" in errors[1]


def test_wrong_shapes_are_reported_not_raised() -> None:
    assert check_script([], EMOTIONS, STYLES).script is None
    assert check_script({}, EMOTIONS, STYLES).errors
    assert check_script(_script(scenes=["x", None, 3]), EMOTIONS, STYLES).errors
    assert check_script(_script(title=3), EMOTIONS, STYLES).errors
    assert check_script(_script(scenes="no"), EMOTIONS, STYLES).errors


def test_audio_hash_depends_on_every_input() -> None:
    base = scene_audio_hash("Thara", "happy", None, "text", "v1")
    assert base == scene_audio_hash("Thara", "happy", None, "text", "v1")
    others = [
        scene_audio_hash("Other", "happy", None, "text", "v1"),
        scene_audio_hash("Thara", "sad", None, "text", "v1"),
        scene_audio_hash("Thara", "happy", "news", "text", "v1"),
        scene_audio_hash("Thara", "happy", None, "text2", "v1"),
        scene_audio_hash("Thara", "happy", None, "text", "v2"),
    ]
    assert len({base, *others}) == 6 and len(base) == 64


def test_scene_duration_adds_padding_in_milliseconds() -> None:
    assert scene_duration(2.4567, 0.3) == 2.757
