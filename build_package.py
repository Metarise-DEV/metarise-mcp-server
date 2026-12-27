"""Assemble a distributable adapter with a verified, pinned Studio CLI snapshot.

The supplied Studio checkout must match the committed engine-source manifest.
No network access or dependency installation happens inside this script.
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parent
ENGINE_REVISION = "8b3957b784768a49f2131f1798213569b04db895"
ENGINE_FILES = (
    "toolkit.py", "smart_crop.py", "subtitles.py", "burn_captions.py",
    "clip_generator.py", "silence_removal.py", "broll_generator.py",
    "production_workflow.py", "LICENSE",
)

# The pinned Git revision is checked in CI. File hashes also verify that a local
# checkout without Git metadata matches the expected engine Python sources.
def verify_checkout(studio: Path) -> None:
    if (studio / ".git").exists():
        head = subprocess.check_output(["git", "-C", str(studio), "rev-parse", "HEAD"], text=True).strip()
        if head != ENGINE_REVISION:
            raise ValueError(f"Expected Studio {ENGINE_REVISION}; found {head}.")
    hashes = {}
    for line in (ROOT / "packaging" / "engine.sha256").read_text(encoding="utf-8").splitlines():
        digest, name = line.split(None, 1)
        hashes[name.strip()] = digest
    if set(hashes) != set(ENGINE_FILES) - {"LICENSE"}:
        raise ValueError("Unexpected engine manifest.")
    for name in ENGINE_FILES:
        file = studio / name
        if not file.is_file():
            raise ValueError(f"Missing engine file: {name}")
        if name != "LICENSE" and hashlib.sha256(file.read_bytes()).hexdigest() != hashes[name]:
            raise ValueError(f"Studio source differs from the pinned snapshot: {name}")

def stage_source(studio: Path, stage: Path) -> None:
    verify_checkout(studio)
    package = stage / "src" / "metarise_mcp_server"
    engine = package / "engine"
    engine.mkdir(parents=True)
    (package / "__init__.py").write_text('"""Metarise MCP Server."""\n', encoding="utf-8")
    shutil.copyfile(ROOT / "server.py", package / "server.py")
    for name in ENGINE_FILES:
        shutil.copyfile(studio / name, engine / name)
    (engine / "REVISION").write_text(ENGINE_REVISION + "\n", encoding="utf-8")
    for name in ("pyproject.toml", "PACKAGE.md"):
        shutil.copyfile(ROOT / "packaging" / name, stage / name)
    shutil.copyfile(ROOT / "LICENSE", stage / "LICENSE")

def backend_call(source: Path, output: Path, operation: str) -> None:
    # The PEP 517 backend is invoked separately for sdist and wheel. The wheel
    # is built from the sdist to verify that the source archive is complete.
    subprocess.run(
        [sys.executable, "-c",
         "import setuptools.build_meta as backend; import sys; print(getattr(backend,sys.argv[1])(sys.argv[2]))",
         operation, str(output)],
        cwd=source, check=True,
    )

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--studio-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    parser.add_argument("--tag", help="Validate an expected release tag, e.g. v0.2.0")
    args = parser.parse_args()
    studio = args.studio_dir.resolve()
    out = args.out.resolve()
    version = tomllib.loads((ROOT / "packaging" / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    if args.tag and args.tag != "v" + version:
        raise ValueError(f"Tag {args.tag} does not match package version {version}.")
    out.mkdir(parents=True, exist_ok=True)
    basename = f"metarise_mcp_server-{version}"
    sdist = out / f"{basename}.tar.gz"
    wheel = out / f"{basename}-py3-none-any.whl"
    if sdist.exists() or wheel.exists():
        raise ValueError("Distribution already exists. Use a new output directory.")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        stage = root / "source"
        stage_source(studio, stage)
        backend_call(stage, out, "build_sdist")
        unpack = root / "unpack"
        unpack.mkdir()
        with tarfile.open(sdist, "r:gz") as archive:
            archive.extractall(unpack, filter="data")
        backend_call(unpack / basename, out, "build_wheel")
    if not sdist.is_file() or not wheel.is_file():
        raise RuntimeError("Expected artifacts were not created.")
    print(sdist)
    print(wheel)

if __name__ == "__main__":
    main()
