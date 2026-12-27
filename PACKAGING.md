# Distribution

Version 0.2.0 packages the MCP adapter and eight command-line Studio modules, without bundling FFmpeg, the web interface, Whisper weights or OpenCV model data. The engine snapshot is pinned to [Studio revision 8b3957b](https://github.com/Metarise-DEV/metarise-creator-toolkit/commit/8b3957b784768a49f2131f1798213569b04db895) and checked against SHA-256 hashes. The Studio license is also included.

## Build locally

Clone both repositories into the same parent directory and check out the pinned Studio revision:

```sh
git -C ../metarise-creator-toolkit checkout 8b3957b784768a49f2131f1798213569b04db895
python -m pip install "setuptools>=77" wheel twine
python build_package.py --studio-dir ../metarise-creator-toolkit
python -m twine check dist/*
python -m pip install dist/*.whl
metarise-mcp-server --version
METARISE_TEST_PACKAGE=1 python -m unittest -v
```

The builder assembles a clean staging directory, creates a PEP 517 source distribution, and builds the wheel from that source archive. It never fetches dependencies or code itself. Use a new output directory for subsequent builds (or remove your previous build outputs explicitly).

## Releases

The [Python distribution workflow](.github/workflows/package.yml) builds and validates the artifacts on pushes and pull requests. Publishing a matching version tag as a GitHub release triggers a further build and attaches the tested wheel and source distribution to that release.

## PyPI trusted publishing (maintainer setup)

A maintainer must [sign in to PyPI and add a pending trusted publisher](https://pypi.org/manage/account/publishing/). Configure:

| Field | Value |
| --- | --- |
| PyPI project | `metarise-mcp-server` |
| Owner | `Metarise-DEV` |
| Repository | `metarise-mcp-server` |
| Workflow | `package.yml` |
| Environment | `pypi` |

Configure and protect the GitHub environment `pypi`, with your desired release approval. After confirming the tag and successful GitHub distribution build, dispatch the workflow for that version tag with `publish_to_pypi=true`. With GitHub CLI configured:

```sh
gh workflow run package.yml --ref v0.2.0 -f publish_to_pypi=true
```

The publication job uses GitHub's OIDC trusted publisher authentication, not a stored API token. It is deliberately disabled for ordinary pushes and releases. Confirm the package on PyPI before advertising a PyPI install command.

See [PyPI's trusted publishing documentation](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/) for account setup.
