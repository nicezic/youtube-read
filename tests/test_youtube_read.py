from types import SimpleNamespace as S

from youtube_read import candidates, paragraphs


def track(code, generated):
    return S(language_code=code, is_generated=generated)


def codes(tracks):
    return [t.language_code + ("*" if t.is_generated else "") for t in tracks]


def test_original_manual_then_original_auto_then_english_manual_then_any_manual():
    tracks = [track("en", False), track("ja", True), track("ja-JP", False), track("de", False)]
    assert codes(candidates(tracks, "ja")) == ["ja-JP", "ja*", "en", "de"]


def test_unknown_original_prefers_english_manual():
    assert codes(candidates([track("de", False), track("en-GB", False)], None)) == ["en-GB", "de"]


def test_lang_override_keeps_only_that_language():
    tracks = [track("ko", False), track("en", True), track("en", False)]
    assert codes(candidates(tracks, "ko", lang="en")) == ["en", "en*"]


def test_paragraphs_split_by_minute_and_chapter():
    snips = [S(text="a", start=0), S(text="b", start=30), S(text="c", start=61), S(text="d", start=90)]
    chapters = [{"start_time": 0, "title": "Intro"}, {"start_time": 90, "title": "Main"}]
    assert paragraphs(snips, chapters, "abcdefghijk").split("\n\n") == [
        "### [0:00](https://youtu.be/abcdefghijk?t=0) Intro",
        "[0:00](https://youtu.be/abcdefghijk?t=0) a b",
        "[1:01](https://youtu.be/abcdefghijk?t=61) c",
        "### [1:30](https://youtu.be/abcdefghijk?t=90) Main",
        "[1:30](https://youtu.be/abcdefghijk?t=90) d",
    ]
