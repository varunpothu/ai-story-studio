import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts.run_studio import main
from ai_story_studio import studio as S

class LocalRunnerTests(unittest.TestCase):
    def test_pilot_without_api(self):
        with tempfile.TemporaryDirectory() as d:
            with patch.object(S, "director", side_effect=AssertionError("Unexpected API call")):
                args = ["prepare", "--root", d, "--project", "pilot", "--pilot"]
                main(args)
                main(args)
            p = Path(d) / "pilot"
            self.assertEqual(S.config(p)["seconds"], 10)
            self.assertEqual(len(S.plan(p)["shots"]), 2)
            self.assertFalse((p / "output/story_4k.mp4").exists())

    def test_review_not_implicit(self):
        with tempfile.TemporaryDirectory() as d:
            main(["prepare", "--root", d, "--project", "pilot", "--pilot"])
            with self.assertRaises(SystemExit):
                main(["approve", "--root", d, "--project", "pilot", "--asset", "reference"])
