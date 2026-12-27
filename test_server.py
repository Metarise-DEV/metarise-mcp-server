"""Workspace boundary and actual MCP/FFmpeg integration checks."""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

INSTALLED = os.environ.get("METARISE_TEST_PACKAGE") == "1"
if INSTALLED:
    from metarise_mcp_server import server
    STUDIO = Path(server.__file__).resolve().parent / "engine"
else:
    import server
    STUDIO = Path(os.environ.get("METARISE_STUDIO_DIR",
                                Path(__file__).resolve().parent.parent / "metarise-creator-toolkit")).resolve()

class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "workspace"
        self.root.mkdir()
        self.media = self.root / "source.mp4"
        self.media.write_bytes(b"source")
        self.env = patch.dict(os.environ, {"METARISE_WORKSPACE": str(self.root)})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def test_relative_file(self):
        self.assertEqual(server.source_file("source.mp4", server.VIDEO), self.media)

    def test_absolute_and_parent_paths_rejected(self):
        for name in (str(self.media), "../source.mp4"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                server.source_file(name, server.VIDEO)

    def test_symlink_outside_workspace_rejected(self):
        outside = self.root.parent / "private.mp4"
        outside.write_bytes(b"private")
        link = self.root / "link.mp4"
        link.symlink_to(outside)
        with self.assertRaises(ValueError):
            server.source_file("link.mp4", server.VIDEO)
        self.assertEqual([x["path"] for x in server.list_media()["entries"]], ["source.mp4"])

    def test_unique_output_directories(self):
        one, two = server.new_job(), server.new_job()
        self.assertNotEqual(one, two)
        self.assertEqual(one.parent, self.root / "exports")
        self.assertEqual(self.media.read_bytes(), b"source")

    def test_export_symlink_rejected(self):
        (self.root / "exports").symlink_to(self.root.parent, target_is_directory=True)
        with self.assertRaises(ValueError):
            server.new_job()

    def test_extension_and_bounds(self):
        with self.assertRaises(ValueError):
            server.source_file("source.mp4", server.SRT)
        for args in [(0, 5, 1), (4, 2, 1), (1, 2, 11)]:
            with self.assertRaises(ValueError):
                server.bounds(*args)

    def test_missing_workspace_fails_closed(self):
        with patch.dict(os.environ, {"METARISE_WORKSPACE": ""}):
            with self.assertRaises(ValueError):
                server.workspace()

class ProtocolIntegration(unittest.IsolatedAsyncioTestCase):
    async def test_mcp_real_pipeline(self):
        self.assertTrue((STUDIO / "toolkit.py").is_file(), "Set METARISE_STUDIO_DIR to a Studio checkout.")
        self.assertIsNotNone(shutil.which("ffmpeg"), "FFmpeg required")
        self.assertIsNotNone(shutil.which("ffprobe"), "FFprobe required")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "interview.mp4"
            subprocess.run([
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                "-i", "testsrc2=size=320x180:rate=24", "-f", "lavfi", "-i",
                "sine=frequency=440:sample_rate=44100", "-t", "5", "-c:v",
                "libx264", "-threads", "2", "-c:a", "aac", "-y", str(source)
            ], check=True)
            (root / "interview.srt").write_text(
                "1\n00:00:00,000 --> 00:00:02,000\nWhat if creativity is a practice?\n\n"
                "2\n00:00:02,000 --> 00:00:04,500\nStart with one idea and share it.\n",
                encoding="utf-8")
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            env = {**os.environ, "METARISE_WORKSPACE": str(root)}
            if INSTALLED:
                env.pop("METARISE_STUDIO_DIR", None)
                command = shutil.which("metarise-mcp-server")
                self.assertIsNotNone(command, "Install the wheel in the active environment.")
                self.assertEqual(set(server.SCRIPT_NAMES), {p.name for p in STUDIO.glob("*.py")})
                self.assertTrue((STUDIO / "LICENSE").is_file())
                self.assertTrue((STUDIO / "REVISION").is_file())
                version_text = subprocess.check_output([command, "--version"], text=True)
                self.assertIn("metarise-mcp-server", version_text)
                args = []
            else:
                command, args = sys.executable, [str(Path(server.__file__).resolve())]
                env["METARISE_STUDIO_DIR"] = str(STUDIO)
            params = StdioServerParameters(command=command, args=args, env=env)
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    tools = await session.list_tools()
                    self.assertEqual(len(tools.tools), 9)

                    async def call(name, args):
                        response = await session.call_tool(name, args)
                        self.assertFalse(response.isError, str(response.content))
                        return response.structuredContent.get("result", response.structuredContent)

                    listing = await call("list_media", {})
                    self.assertIn("interview.mp4", [x["path"] for x in listing["entries"]])
                    source_info = await call("inspect_media", {"source": "interview.mp4"})
                    self.assertEqual(source_info["streams"][0]["width"], 320)
                    refused = await session.call_tool("inspect_media", {"source": str(source)})
                    self.assertTrue(refused.isError)
                    video = await call("reframe_video", {"source": "interview.mp4", "resolution": "720p"})
                    info = await call("inspect_media", {"source": video["file"]})
                    self.assertEqual((info["streams"][0]["width"], info["streams"][0]["height"]), (720,1280))
                    self.assertIn("audio", [s["codec_type"] for s in info["streams"]])
                    captioned = await call("render_captions", {"source": video["file"], "transcript": "interview.srt"})
                    self.assertGreater((root / captioned["file"]).stat().st_size, 0)
                    plan = await call("plan_clips", {"source":"interview.mp4", "transcript":"interview.srt",
                                                     "minimum":1,"maximum":5,"count":1})
                    self.assertTrue(plan["candidates"])
                    silence = await call("plan_silence", {"source":"interview.mp4", "transcript":"interview.srt"})
                    self.assertTrue(silence["review_required"])
                    broll = await call("plan_broll", {"source":"interview.mp4", "transcript":"interview.srt","count":1})
                    self.assertTrue(broll["review_required"])
                    drafts = await call("produce_drafts", {"source":"interview.mp4", "transcript":"interview.srt",
                                                          "minimum":1,"maximum":5,"count":1,"resolution":"720p"})
                    with zipfile.ZipFile(root / drafts["file"]) as archive:
                        manifest = json.loads(archive.read("manifest.json"))
                        self.assertTrue(manifest["clips"])
                        self.assertTrue(any(name.endswith(".mp4") for name in archive.namelist()))
                        self.assertTrue(any(name.endswith(".srt") for name in archive.namelist()))
                    self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), digest)

if __name__ == "__main__":
    unittest.main()
