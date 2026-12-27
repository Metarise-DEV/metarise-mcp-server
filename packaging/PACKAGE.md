# Metarise MCP Server

Local video processing tools for Claude Desktop, Claude Code and other MCP clients.

Metarise MCP Server includes the Metarise Studio command-line processing engine. Run an MCP client over stdio to inspect local recordings, reframe videos, produce captions, plan clips and export reviewable draft batches. The graphical Studio application is a separate project.

## Requirements

- Python 3.12 or later.
- FFmpeg and FFprobe on the MCP host's PATH, with H.264 encoding and libass support.
- A dedicated media workspace. Source files are retained; exports go to separate job folders.

Install the package from its published wheel or, once available on PyPI, with:

```sh
python -m pip install metarise-mcp-server
```

Optional local inference dependencies:

```sh
python -m pip install "metarise-mcp-server[subtitles,smart-crop]"
```

The optional Whisper model must be cached in advance, and is not downloaded when a tool is called.

## Claude configuration

Create an existing local directory for media. Set `METARISE_WORKSPACE` to its absolute path, then use the installed command `metarise-mcp-server` as the local stdio server. Use the absolute path to the executable when configuring a desktop host. See the [configuration guide](https://github.com/Metarise-DEV/metarise-mcp-server/blob/main/GUIDE.md) for Claude Desktop and Claude Code examples.

The server includes a fixed Studio engine snapshot; no engine clone is needed. An advanced user can explicitly set `METARISE_STUDIO_DIR` to a trusted checkout to override the bundled engine.

## Boundaries

Local FFmpeg processing does not require a separate paid editing API. The MCP host may receive returned metadata, file names and transcript excerpts. Use trusted media and a dedicated workspace, and review all draft edits before publication. This initial integration is not an official Anthropic product.

[Documentation and source](https://github.com/Metarise-DEV/metarise-mcp-server) · [Studio engine](https://github.com/Metarise-DEV/metarise-creator-toolkit) · MIT
