"""Regression checks for paired authorship trials. No model calls."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

path = Path(__file__).resolve().parents[2] / "skills/ghostwriter/scripts/discriminate.py"
spec = importlib.util.spec_from_file_location("discriminate", path)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
item = {"platform": "slack", "text": "original", "situation": "confirm a plan"}


class AuthorshipTests(unittest.TestCase):
    def test_each_position(self):
        for first in (True, False):
            for pick in ("A", "B"):
                with patch.object(runner, "claude", return_value=pick):
                    self.assertEqual(runner.pick(item, "draft", "judge", first),
                                     pick == ("A" if first else "B"))

    def test_position_bias(self):
        with patch.object(runner, "claude", return_value="B") as call:
            self.assertEqual(runner.classify(item, "draft", "judge"), "unstable")
            self.assertEqual(call.call_count, 2)

    def test_invalid_answer(self):
        for value in ("", "A or B", "B because", "not logged in"):
            with patch.object(runner, "claude", return_value=value), self.assertRaises(ValueError):
                runner.classify(item, "draft", "judge")

    def test_identical(self):
        with patch.object(runner, "claude") as call:
            self.assertEqual(runner.classify(item, "original", "judge"), "identical")
            call.assert_not_called()

    def test_no_answer_in_writer_context(self):
        with patch.object(runner, "claude", return_value="draft") as call:
            runner.draft(item, "Sam", "writer", "")
            self.assertNotIn("original", call.call_args.args[1])

    def test_path_boundary(self):
        with self.assertRaises(ValueError):
            runner.guidance("../backups/test", Path.cwd())

    def test_incomplete_model_response(self):
        for response in ({"subtype":"success", "result":" "},
                         {"subtype":"success", "stop_reason":"max_tokens", "result":"A"},
                         {"subtype":"error", "result":"A"}):
            with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess(
                    [], 0, stdout=json.dumps(response))), self.assertRaises(ValueError):
                runner.claude("judge", "pick")

    def test_failed_trial_has_no_score(self):
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / "pairs.jsonl"
            f.write_text(json.dumps(item))
            args = ["run", str(f), "--model", "one", "--judge", "two",
                    "--as", "Sam", "--out", str(Path(folder) / "results")]
            with patch.object(sys, "argv", args), patch.object(runner, "guidance", return_value=""), \
                    patch.object(runner, "claude", side_effect=subprocess.CalledProcessError(1, [])), \
                    self.assertRaisesRegex(SystemExit, "Incomplete"):
                runner.main()

    def test_empty_input(self):
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / "pairs.jsonl"
            f.write_text("")
            with patch.object(sys, "argv", ["run",str(f),"--as","Sam","--model","one","--judge","two"]), \
                    patch("sys.stderr"), self.assertRaises(SystemExit):
                runner.main()
