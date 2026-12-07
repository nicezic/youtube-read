"""Read a YouTube video for an agent: timestamped transcript, chapters and metadata."""

import argparse
import json
import re
import subprocess
import sys
from importlib.resources import files
from pathlib import Path

from youtube_transcript_api import YouTubeTranscriptApi


def video_id(text):
    if re.fullmatch(r"[\w-]{11}", text):
        return text
    m = re.search(r"(?:v=|youtu\.be/|shorts/|live/|embed/)([\w-]{11})", text)
    return m.group(1) if m else None


def base(code):
    return code.split("-")[0].lower() if code else None


def candidates(tracks, original, lang=None):
    """Caption tracks to try, best first. YouTube's machine translations are never listed."""
    manual = [t for t in tracks if not t.is_generated]
    auto = [t for t in tracks if t.is_generated]

    def of(pool, code):
        return [t for t in pool if code and base(t.language_code) == base(code)]

    if lang:
        order = of(manual, lang) + of(auto, lang)
    else:
        order = of(manual, original) + of(auto, original) + of(manual, "en") + manual
    return list({id(t): t for t in order}.values())


def stamp(sec):
    s = int(sec)
    return f"{s // 3600}:{s // 60 % 60:02}:{s % 60:02}" if s >= 3600 else f"{s // 60}:{s % 60:02}"


def link(vid, sec):
    return f"[{stamp(sec)}](https://youtu.be/{vid}?t={int(sec)})"


def paragraphs(snippets, chapters, vid, every=60):
    out, buf, start, ci = [], [], 0.0, 0

    def flush():
        if buf:
            out.append(f"{link(vid, start)} " + " ".join(buf))
            buf.clear()

    for s in snippets:
        while ci < len(chapters) and s.start >= chapters[ci]["start_time"]:
            flush()
            out.append(f"### {link(vid, chapters[ci]['start_time'])} {chapters[ci]['title']}")
            ci += 1
        if buf and s.start - start >= every:
            flush()
        if not buf:
            start = s.start
        buf.append(" ".join(s.text.split()))
    flush()
    return "\n\n".join(out)


def metadata(vid):
    cmd = ["yt-dlp", "--dump-json", "--skip-download", "--no-warnings", "--js-runtimes", "node",
           f"https://www.youtube.com/watch?v={vid}"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        return {}, f"metadata: {type(e).__name__}"
    if r.returncode:
        last = (r.stderr.strip().splitlines() or ["yt-dlp failed"])[-1]
        return {}, f"metadata: {last[:160]}"
    return json.loads(r.stdout), None


def label(t):
    return f"{t.language_code} {'auto' if t.is_generated else 'manual'}"


def main(argv=None):
    p = argparse.ArgumentParser(prog="youtube-read", description=__doc__)
    p.add_argument("video", nargs="?", help="YouTube URL or 11-character video id")
    p.add_argument("-o", "--output", help="Markdown file to write (default /tmp/youtube-read/<id>.md)")
    p.add_argument("-l", "--lang", help="caption language code to use instead of the automatic order")
    p.add_argument("--skill", action="store_true", help="print the agent skill (SKILL.md) and exit")
    a = p.parse_args(argv)
    if a.skill:
        print(files("youtube_read").joinpath("SKILL.md").read_text(encoding="utf-8"), end="")
        return 0
    vid = video_id(a.video or "")
    if not vid:
        print(f"FAILED: no YouTube video id in {a.video!r}; no file written")
        return 1

    meta, gap = metadata(vid)
    gaps = [gap] if gap else []
    try:
        tracks = list(YouTubeTranscriptApi().list(vid))
    except Exception as e:
        tracks = []
        gaps.append(f"captions: {type(e).__name__}")
    original = next((t.language_code for t in tracks if t.is_generated), None) or meta.get("language")

    chosen, snippets = None, []
    for t in candidates(tracks, original, a.lang):
        try:
            snippets = [s for s in t.fetch() if s.text.strip()]
        except Exception as e:
            gaps.append(f"{label(t)}: {type(e).__name__}")
            continue
        if snippets:
            chosen = t
            break
        gaps.append(f"{label(t)}: empty")
    if not chosen:
        if tracks and not gaps:
            gaps.append(f"no captions in {a.lang}" if a.lang else "no usable captions")
        print(f"FAILED: video={vid} gaps=\"{'; '.join(gaps) or 'no captions'}\"; no file written")
        return 1

    chapters = meta.get("chapters") or []
    title = meta.get("title") or vid
    head = [f"# {title}", ""]
    if meta:
        head.append(f"- Channel: {meta.get('channel') or meta.get('uploader')}")
        head.append(f"- Duration: {stamp(meta.get('duration') or 0)} · Uploaded: {re.sub(r'(\d{4})(\d\d)(\d\d)', r'\1-\2-\3', meta.get('upload_date') or '?')}")
    head += [f"- URL: https://youtu.be/{vid}",
             f"- Original language: {original or 'unknown'}",
             f"- Transcript: {label(chosen)}"]
    if gaps:
        head.append(f"- Gaps: {'; '.join(gaps)}")
    text = paragraphs(snippets, chapters, vid)
    out = Path(a.output or f"/tmp/youtube-read/{vid}.md")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(head) + "\n\n## Transcript\n\n" + text + "\n", encoding="utf-8")
    words = sum(len(s.text.split()) for s in snippets)
    print(f"OK: file={out} title=\"{title}\" transcript=\"{label(chosen)}\" words={words} "
          f"chapters={len(chapters)} gaps=\"{'; '.join(gaps)}\"")
    return 0


if __name__ == "__main__":
    sys.exit(main())
