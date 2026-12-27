# Metarise MCP Server — User guide

[Return to the project overview](README.md)

Installation, host configuration, tool behavior and development.

Turn a human-reviewed editing instruction into an actual Studio operation — inspect a recording, reframe it for vertical video, prepare captions and export draft clips. Metarise MCP Server connects to the existing [Metarise Studio](https://github.com/Metarise-DEV/metarise-creator-toolkit) processing engine; it does not duplicate that engine or require a separate paid editing API.

`MCP client → Metarise MCP Server → Metarise Studio → local media exports`

## Available tools

| Tool | Action |
| --- | --- |
| `list_media` | Browse supported files in the configured folder. |
| `inspect_media` | Read recording duration, dimensions and codec information. |
| `reframe_video` | Export a vertical MP4 with center crop, padding or optional face tracking. |
| `transcribe_media` | Generate an editable SRT using a cached local Whisper model. |
| `render_captions` | Burn a matching SRT into a video with Studio caption styles. |
| `plan_clips` | Rank transcript excerpts for editorial review. |
| `plan_silence` | Suggest quiet and filler intervals for review. |
| `plan_broll` | Suggest B-roll slots and concepts; does not fetch or insert media. |
| `produce_drafts` | Create a ZIP of captioned vertical video drafts, SRTs and a timestamp manifest. |

## Install

### Install the packaged server (v0.2.0)

Download the wheel from [GitHub Releases](https://github.com/Metarise-DEV/metarise-mcp-server/releases). The distribution includes the pinned Studio CLI modules, but not FFmpeg, the Studio GUI or optional inference models.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install ./metarise_mcp_server-0.2.0-py3-none-any.whl
metarise-mcp-server --version
mkdir -p "$HOME/MetariseMedia"
```

Optional dependencies can be installed directly from the wheel with `python -m pip install "./metarise_mcp_server-0.2.0-py3-none-any.whl[subtitles,smart-crop]"`. Cache a model explicitly before transcription.

For Claude Desktop, point `command` at the installed executable (for example, `/absolute/path/.venv/bin/metarise-mcp-server`); use an empty `args` list and set only `METARISE_WORKSPACE` and an appropriate `PATH` in `env`. For Claude Code:

```sh
claude mcp add --transport stdio \
  --env "METARISE_WORKSPACE=$HOME/MetariseMedia" \
  metarise -- "$(pwd)/.venv/bin/metarise-mcp-server"
```

On Windows activate with `.venv\Scripts\Activate.ps1` and use the executable in `.venv\Scripts`.

Do not set `METARISE_STUDIO_DIR` unless you specifically want to override the bundled engine with a trusted Studio checkout.

### Install from source

Requirements: Python 3.12, Git, FFmpeg and FFprobe with H.264 encoding and libass support. On macOS install FFmpeg with `brew install ffmpeg`.

Clone both repositories into the same parent folder:

```sh
git clone https://github.com/Metarise-DEV/metarise-creator-toolkit.git
git clone https://github.com/Metarise-DEV/metarise-mcp-server.git
cd metarise-mcp-server
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p "$HOME/MetariseMedia"
```

On Windows activate with `.venv\Scripts\Activate.ps1` and create your own media folder.

Optional capabilities require the corresponding Studio dependencies in the **same** virtual environment:

```sh
python -m pip install -r ../metarise-creator-toolkit/requirements-subtitles.txt
python -m pip install -r ../metarise-creator-toolkit/requirements-smart-crop.txt
```

Transcription uses cached models only. Before calling the transcription tool, explicitly cache the desired model (for example, once with internet access: `python -c "from faster_whisper import WhisperModel; WhisperModel('small', device='cpu', compute_type='int8')"`). The server never initiates model downloads on a tool call. Existing SRTs work without Whisper.

## Connect to Claude

### Claude Desktop

For a wheel installation, use the installed executable configuration described above. The following example uses a source checkout.

Add a server to your existing `claude_desktop_config.json` under `mcpServers`. Replace the example absolute paths with your own. The example is for macOS/Linux; on Windows use the virtual environment's `python.exe` and JSON-escaped Windows paths.

```json
{
  "mcpServers": {
    "metarise": {
      "command": "/absolute/path/metarise-mcp-server/.venv/bin/python",
      "args": ["/absolute/path/metarise-mcp-server/server.py"],
      "env": {
        "METARISE_STUDIO_DIR": "/absolute/path/metarise-creator-toolkit",
        "METARISE_WORKSPACE": "/absolute/path/MetariseMedia",
        "PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
      }
    }
  }
}
```

Restart Claude Desktop, then look for Metarise's available tools. Adjust PATH so FFmpeg and FFprobe are available to the host.

### Claude Code

For a wheel installation, use the packaged command shown above. For a source checkout, run the following from the MCP repository directory with the virtual environment activated:

```sh
claude mcp add --transport stdio \
  --env "METARISE_STUDIO_DIR=$(cd ../metarise-creator-toolkit && pwd)" \
  --env "METARISE_WORKSPACE=$HOME/MetariseMedia" \
  metarise -- "$(pwd)/.venv/bin/python" "$(pwd)/server.py"
```

The configuration uses the standard local MCP stdio transport. See the official [Claude Code MCP guide](https://code.claude.com/docs/en/mcp) and [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) for host-specific configuration. Metarise is an independent open-source project, not an official Anthropic integration.

## Example workflows

Copy a **trusted local** video and, optionally, its matching editable SRT into the configured workspace. Ask Claude:

- “Inspect interview.mp4 and tell me its duration. Do not edit it yet.”
- “Propose three 20–45 second excerpts using interview.srt. Show the timestamps and reasons for my review.”
- “Create one 720p vertical draft using interview.mp4 and interview.srt. Keep the original and return the ZIP path.”

Outputs are written under `exports/job-…/` within the workspace. Paths returned by tools are relative to that folder's configured root. The clip-ranking tools use editorial heuristics, not a prediction of audience engagement. Review captions, framing and cuts before publishing.

## Privacy and operating boundaries

- The server uses stdio, not a network listener. Processing uses Studio and local FFmpeg; no API key is required.
- Only relative paths inside the configured workspace are accepted, including after symlink resolution. Select a dedicated folder, not your home directory. Original files are not overwritten; each export has a new job directory.
- Tool outputs, including file names, metadata, errors and transcript excerpts from the planning tools, may be passed to your MCP host/model. Use only material you have permission to process and share with that host.
- Install only trusted Studio code and use trusted, ordinary media files. This is a local application, not a hardened operating-system sandbox for untrusted files, plugins or concurrent hostile filesystem changes.
- Rendering is synchronous and may take time. Ten clips per batch maximum; a Studio operation times out after 20 minutes. Clients may enforce a shorter timeout. Long jobs may need to be divided.
- B-roll composition and reviewed silence export remain available in the Studio GUI/CLI; this version exposes planning only.

## Development

With both repositories checked out, FFmpeg available and the MCP dependency installed:

```sh
python -m unittest -v
```

The integration test launches the actual Python MCP server over stdio, negotiates a client session, processes a generated media fixture with FFmpeg, checks the exported video geometry and audio, examines the draft archive and verifies that the source is unchanged. The suite also exercises path traversal and symlink restrictions. Set `METARISE_STUDIO_DIR` if the Studio checkout is elsewhere.

The optional Whisper and face-detection inference paths require cached models and representative media for separate validation. Host-specific installation in Claude Desktop or Claude Code should be confirmed on the user's own machine.

## License

[MIT](LICENSE). Built by Metarise.
