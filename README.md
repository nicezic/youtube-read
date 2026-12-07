# youtube-read

Give an AI agent a YouTube video as a Markdown file: a timestamped transcript with chapters and metadata. It ships its own agent skill (`youtube-read --skill`).

```sh
youtube-read https://www.youtube.com/watch?v=aircAruvnKk
# OK: file=/tmp/youtube-read/aircAruvnKk.md title="..." transcript="en manual" words=... chapters=... gaps=""
```

## Caption order

1. Original-language captions written by a person
2. Original-language auto-generated captions
3. English captions written by a person
4. Any other captions written by a person

YouTube's machine-translated tracks are never used. An empty track counts as a failure and the next one is tried. Every skipped source is listed in `gaps`, and `FAILED` means no file was written.

## Install

Needs [uv](https://docs.astral.sh/uv/) and [yt-dlp](https://github.com/yt-dlp/yt-dlp) (metadata and chapters). With [mise](https://mise.jdx.dev), which also installs the skill and keeps both current:

```toml
[tools]
yt-dlp = { version = "latest", auto_update = "1h" }
"pypi:nicezic/youtube-read" = { version = "latest", auto_update = "1h", postinstall = "mkdir -p ~/.agents/skills/youtube-read && youtube-read --skill > ~/.agents/skills/youtube-read/SKILL.md" }
```

Or once: `uv tool install git+https://github.com/nicezic/youtube-read`.

## Release

Bump `version` in `pyproject.toml`, then `gh release create v<version> --generate-notes`. mise installs the newest GitHub release.
