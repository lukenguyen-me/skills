import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/store-release/scripts/check_limits.py"
SPEC = importlib.util.spec_from_file_location("check_limits", SCRIPT)
check_limits = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check_limits)

LISTING = """# Play Store listing

## English (United States)

### Version notes

```text
Fixes and small improvements.
```
"""


class InferStoreTest(unittest.TestCase):
    def test_file_name_names_the_store(self):
        self.assertEqual(check_limits.infer_store(Path("docs/store/play-store.md"), None), "play")
        self.assertEqual(check_limits.infer_store(Path("docs/store/app-store.md"), None), "app")

    def test_folder_names_the_store_in_preferred_layout(self):
        self.assertEqual(check_limits.infer_store(Path("store/play-store/listing.md"), None), "play")
        self.assertEqual(check_limits.infer_store(Path("store/app-store/listing.md"), None), "app")

    def test_explicit_store_wins(self):
        self.assertEqual(check_limits.infer_store(Path("store/play-store/listing.md"), "app"), "app")

    def test_unknown_store_asks_for_flag(self):
        with self.assertRaises(SystemExit):
            check_limits.infer_store(Path("store/listing.md"), None)

    def test_cli_checks_listing_without_store_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            listing = Path(tmp) / "store/play-store/listing.md"
            listing.parent.mkdir(parents=True)
            listing.write_text(LISTING, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--markdown", str(listing)],
                capture_output=True,
                text=True,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("version notes", result.stdout)


class ReviewNotesTest(unittest.TestCase):
    def test_review_notes_limit_counts_bytes(self):
        options = check_limits.APP_FIELDS["review notes"]
        self.assertEqual(check_limits.analyze_field("a" * 4000, options)["errors"], [])
        # Each "é" is two UTF-8 bytes: 2001 characters, 4002 bytes.
        errors = check_limits.analyze_field("é" * 2001, options)["errors"]
        self.assertIn("exceeds 4000 UTF-8 bytes (4002)", errors)


if __name__ == "__main__":
    unittest.main()
