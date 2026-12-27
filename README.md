<div align="center">

# Metarise MCP Server

**Bring local video production into your Claude workspace.**

Connect an MCP client to Metarise Studio's editing engine: inspect recordings, prepare vertical videos, generate captions and produce reviewable clips with natural-language instructions.

[Get started](#install) · [Connect to Claude](#connect-to-claude) · [Tool reference](#tools) · [Downloads](https://github.com/Metarise-DEV/metarise-mcp-server/releases)

[![MCP integration](https://github.com/Metarise-DEV/metarise-mcp-server/actions/workflows/ci.yml/badge.svg)](https://github.com/Metarise-DEV/metarise-mcp-server/actions/workflows/ci.yml)
[MIT license](LICENSE) · [Studio engine](https://github.com/Metarise-DEV/metarise-creator-toolkit)

</div>

[![Actual Studio engine example: a landscape source and a captioned vertical export](https://github.com/Metarise-DEV/metarise-creator-toolkit/raw/main/metarise-hero.svg)](https://github.com/Metarise-DEV/metarise-creator-toolkit)

<sub>Real Studio output from a short photo-based video. A separate MCP session reproduced the reframing and caption workflow below. [Photography and visual credits](https://github.com/Metarise-DEV/metarise-creator-toolkit/blob/main/VISUAL_CREDITS.md).</sub>

## From instruction to export

| You describe the edit | Metarise executes locally |
| --- | --- |
| “Inspect my recording. Do not edit it yet.” | Duration, frame size and codec information. |
| “Find three excerpts worth reviewing.” | Ranked candidates with timestamps and transcript context. |
| “Create a vertical draft with captions.” | A local MP4 or batch archive ready for editorial review. |

```text
Claude Desktop / Claude Code / MCP client
                    │ MCP (stdio)
                    ▼
          Metarise MCP Server
                    │ workspace-scoped tools
                    ▼
             Metarise Studio
                    │ FFmpeg · optional Whisper / OpenCV
                    ▼
             Local media exports
```

### A real MCP execution

Recorded through a local MCP client using the sample video and its matching SRT captions.

| Stage | Source | Completed export |
| :--- | :--- | :--- |
| Frame | 960 × 540 (16:9) | 720 × 1280 (9:16) |
| Format | WebM / VP9 | MP4 / H.264 |
| Duration | 6.00 s | 6.00 s |
| Captions | Provided SRT | Rendered into video |

<details>
<summary>View the verified tool sequence and output</summary>

```text
inspect_media("field-study.webm")
  960 × 540 · VP9 · 6.000 s

reframe_video(source="field-study.webm", resolution="720p")
  exports/job-17m4qdnb/vertical.mp4

render_captions(source="exports/job-17m4qdnb/vertical.mp4",
                transcript="field-study.srt", style="pop")
  exports/job-ywlr9ybu/captioned.mp4

inspect_media("exports/job-ywlr9ybu/captioned.mp4")
  720 × 1280 · H.264 · 30 fps · 6.000 s
```

Paths are relative to the workspace; job folder names are unique for each export.

</details>

## Tools

Nine registered MCP tools, grouped by editing workflow.

| Workflow | Tools | Result |
| :--- | :--- | :--- |
| **Explore** | `list_media`, `inspect_media` | Local file inventory and media metadata |
| **Reframe** | `reframe_video` | Vertical MP4 — crop, pad or optional face tracking |
| **Caption** | `transcribe_media`, `render_captions` | Editable SRT and captioned MP4 |
| **Plan** | `plan_clips`, `plan_silence`, `plan_broll` | Reviewable editorial plans |
| **Produce** | `produce_drafts` | ZIP of draft clips, SRTs and source timestamps |

The planning tools propose edits; they do not publish content or predict engagement. Review the output before releasing it.

<details>
<summary>View the underlying Studio workspace</summary>

[![Actual Metarise Studio application after a completed local export](https://github.com/Metarise-DEV/metarise-creator-toolkit/raw/main/metarise-workspace.svg)](https://github.com/Metarise-DEV/metarise-creator-toolkit)

<sub>Studio is the separate processing engine. The MCP server does not replace its graphical interface.</sub>

</details>

## Install

**Requirements:** Python 3.12, FFmpeg and FFprobe with H.264 and libass. Install FFmpeg with `brew install ffmpeg` on macOS.

Download the Python wheel from [GitHub Releases](https://github.com/Metarise-DEV/metarise-mcp-server/releases). The 0.2.0 distribution includes the Studio CLI engine; no Studio checkout is needed.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install ./metarise_mcp_server-0.2.0-py3-none-any.whl
metarise-mcp-server --version
mkdir -p "$HOME/MetariseMedia"
```

See the [installation guide](GUIDE.md#install) for source installation, Windows and optional Whisper/face detection dependencies. [Distribution and PyPI publishing](PACKAGING.md). PyPI installation will be advertised once the release is registered there.

## Connect to Claude

| Host | Setup |
| :--- | :--- |
| **Claude Desktop** | [Add the local server configuration](GUIDE.md#claude-desktop) |
| **Claude Code** | [Register the MCP server](GUIDE.md#claude-code) |
| **Other MCP clients** | Launch the installed `metarise-mcp-server` command over stdio. Set `METARISE_WORKSPACE` to an existing absolute directory. |

Once connected, put a trusted video in the configured workspace and ask the client to inspect it. The server performs its first render only when the corresponding tool is invoked.

## Local processing, explicit boundaries

- No network listener or separate paid editing API. File processing is performed by your local Studio installation.
- The server accepts workspace-relative paths and rejects traversal and symlinks that escape that workspace.
- Each export has a separate job directory; original media files are not overwritten.
- File names, metadata and transcript excerpts returned by tools may be shared with the MCP host/model. Use media you have permission to process.

[Read the complete operating boundaries and validation notes](GUIDE.md#privacy-and-operating-boundaries).

## Documentation

- [User guide](GUIDE.md) — installation, Claude Desktop and Claude Code configurations, optional models, privacy and tests.
- [Releases](https://github.com/Metarise-DEV/metarise-mcp-server/releases) — Python distributions and source releases.
- [Packaging](PACKAGING.md) — reproducible build, tested engine snapshot and publishing setup.
- [GitHub Actions](https://github.com/Metarise-DEV/metarise-mcp-server/actions) — MCP protocol and real media export checks.
- [Metarise Studio](https://github.com/Metarise-DEV/metarise-creator-toolkit) — the local production engine.
- [Issues](https://github.com/Metarise-DEV/metarise-mcp-server/issues) — reproducible bugs and feature requests.

Metarise MCP Server is an independent open-source integration, not an official Anthropic product. Installation in a particular Claude host and optional Whisper/OpenCV inference should be verified on the user's machine.

---

<div align="center">

**Metarise** · [MIT license](LICENSE)

</div>
