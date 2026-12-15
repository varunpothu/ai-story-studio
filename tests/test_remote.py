import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts import remote_studio as R
from scripts.run_studio import main
from ai_story_studio import studio as S

class RemoteTests(unittest.TestCase):
    def test_nested_download_path(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/"video.mp4"
            f.write_bytes(b"test")
            self.assertEqual(R.output_path(({"video": {"path": str(f)}}, 1)), f)
            with self.assertRaises(RuntimeError):
                R.output_path("https://example.com/video.mp4")

    def test_consent_required(self):
        with tempfile.TemporaryDirectory() as d:
            main(["prepare", "--pilot", "--root", d, "--project", "test"])
            with patch.object(R, "generate") as call:
                with self.assertRaises(SystemExit):
                    R.main(["reference", "--root", d, "--project", "test"])
                call.assert_not_called()

    def test_endpoint_allowlist(self):
        self.assertEqual(set(R.SPACES), {"reference", "still", "clip", "music"})
        self.assertEqual(R.SPACES["clip"][1], "/generate_video")

    def test_short_clip_rejected(self):
        with patch.object(S, "probe", return_value={"streams":[{"codec_type":"video","width":832,"height":480}]}), patch.object(S, "duration", return_value=2.0), patch.object(S,"run") as run:
            with self.assertRaises(RuntimeError):
                R.save_clip(Path("a.mp4"),Path("b.mp4"))
            run.assert_not_called()
