"""Tests for check_issue_forms.py.

Each case writes a small issue form (or config.yml) into a temporary folder,
runs the checker on it and looks for the one error it should raise.
Standard library plus PyYAML; runs the same on macOS and on the Actions runner:

    python -m unittest discover -s .github/scripts -p 'test_*.py'

(or: python .github/scripts/test_check_issue_forms.py). The shorter
"python -m unittest .github/scripts/test_check_issue_forms.py" does not work:
unittest turns the path into the module name ".github.scripts...", and the
leading dot makes it an empty module name.
"""
from __future__ import annotations

import contextlib
import io
import shutil
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_issue_forms  # noqa: E402

TEMPLATES = HERE.parent / "ISSUE_TEMPLATE"

GOOD_FORM = """\
name: Sample
description: A sample form
type: Feature
body:
  - type: markdown
    attributes:
      value: Tell us about it.
  - type: textarea
    id: what
    attributes:
      label: What
  - type: dropdown
    id: size
    attributes:
      label: Size
      options: [Small, Large]
      default: 0
"""


class CheckIssueFormsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = Path(tempfile.mkdtemp(prefix="issue-forms-"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)

    def write(self, name: str, text: str) -> None:
        (self.dir / name).write_text(textwrap.dedent(text), encoding="utf-8")

    def run_checker(self, directory: Path | None = None) -> tuple[int, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = check_issue_forms.main(["check_issue_forms.py", str(directory or self.dir)])
        return status, out.getvalue() + err.getvalue()

    def assert_rejected(self, expected: str) -> None:
        status, output = self.run_checker()
        self.assertEqual(status, 1, output)
        self.assertIn(expected, output)

    def test_repository_templates_pass(self) -> None:
        status, output = self.run_checker(TEMPLATES)
        self.assertEqual(status, 0, output)

    def test_good_form_passes(self) -> None:
        self.write("sample.yml", GOOD_FORM)
        status, output = self.run_checker()
        self.assertEqual(status, 0, output)

    def test_unknown_issue_type(self) -> None:
        self.write("sample.yml", GOOD_FORM.replace("type: Feature", "type: Story"))
        self.assert_rejected("type 'Story' is not one of the organisation's issue types")

    def test_misspelt_top_level_key(self) -> None:
        self.write("sample.yml", GOOD_FORM.replace("description:", "descripton:"))
        self.assert_rejected("has an unknown top-level key 'descripton'")

    def test_duplicate_ids(self) -> None:
        self.write("sample.yml", GOOD_FORM.replace("id: size", "id: what"))
        self.assert_rejected("id 'what' is used twice")

    def test_duplicate_labels(self) -> None:
        self.write("sample.yml", GOOD_FORM.replace("label: Size", "label: What"))
        self.assert_rejected("label 'What' is used twice")

    def test_dropdown_default_out_of_range(self) -> None:
        self.write("sample.yml", GOOD_FORM.replace("default: 0", "default: 2"))
        self.assert_rejected("default must be an index into options")

    def test_markdown_element_with_id(self) -> None:
        self.write("sample.yml", GOOD_FORM.replace(
            "  - type: markdown\n", "  - type: markdown\n    id: intro\n"))
        self.assert_rejected("a markdown element cannot have an id")

    def test_contact_link_without_scheme(self) -> None:
        self.write("config.yml", """\
            blank_issues_enabled: false
            contact_links:
              - name: Support
                url: example.com/support
                about: Ask for help
            """)
        self.assert_rejected("url 'example.com/support' must start with https://")


if __name__ == "__main__":
    unittest.main()
