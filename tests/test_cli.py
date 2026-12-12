import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from llm_param_fix.cli import main


class Cli(unittest.TestCase):
    def run_cli(self, *argv, request=None):
        out, err = io.StringIO(), io.StringIO()
        with tempfile.TemporaryDirectory() as folder:
            if request is not None:
                path = Path(folder, "r.json")
                path.write_text(json.dumps(request))
                argv = (argv[0], str(path), *argv[1:])
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_check_prints_json(self):
        code, out, err = self.run_cli(
            "check", "--provider", "openai", "--json", request={"model": "o3", "max_tokens": 9}
        )
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out), {"model": "o3", "max_completion_tokens": 9})
        self.assertIn("renamed", err)

    def test_exit_codes(self):
        cases = (({"model": "o3"}, 0), ({}, 2), ([], 2),
                 ({"model": "claude-opus-5-5", "thinking": {"type": "disabled"}}, 3))
        for request, expected in cases:
            provider = "anthropic" if expected == 3 else "openai"
            self.assertEqual(self.run_cli("check", "--provider", provider, request=request)[0], expected)

    def test_diff(self):
        _, out, _ = self.run_cli(
            "diff", "--provider", "anthropic", "--from", "claude-opus-4-5", "--to", "claude-opus-4-7"
        )
        self.assertIn("+ drop   temperature", out)
        self.assertNotIn("- ", out)


if __name__ == "__main__":
    unittest.main()
