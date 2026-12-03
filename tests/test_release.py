import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import release


class VersionPartsTests(unittest.TestCase):
    def test_parses_release_version_and_tag(self):
        self.assertEqual(release.version_parts("2.1.5"), (2, 1, 5))
        self.assertEqual(release.version_parts("v2.1.5"), (2, 1, 5))

    def test_rejects_non_release_versions(self):
        for version in ("2.1", "2.1.5-rc1", "version-2.1.5"):
            with self.subTest(version=version), self.assertRaises(ValueError):
                release.version_parts(version)


class ValidateTests(unittest.TestCase):
    def validate_version(self, version, latest_tag):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "version.txt").write_text(version, encoding="utf-8")
            with patch.object(release, "ROOT", root):
                with contextlib.redirect_stdout(io.StringIO()) as output:
                    release.validate(latest_tag)
            return output.getvalue()

    def test_accepts_newer_version_and_reports_android_code(self):
        output = self.validate_version("2.2.1", "2.1.6")
        self.assertIn("version=2.2.1", output)
        self.assertIn("version_code=2020199", output)

    def test_rejects_same_or_older_version(self):
        for version in ("2.1.6", "2.1.5"):
            with self.subTest(version=version), self.assertRaises(ValueError):
                self.validate_version(version, "2.1.6")

    def test_rejects_same_stable_version(self):
        with self.assertRaisesRegex(ValueError, "not newer"):
            self.validate_version("2.2.1", "2.2.1")

    def test_android_version_codes_reserve_rc_slots_before_stable(self):
        self.assertEqual(release.android_version_code("2.2.1-rc.1"), 2020101)
        self.assertEqual(release.android_version_code("2.2.1-rc.2"), 2020102)
        self.assertEqual(release.android_version_code("2.2.1"), 2020199)
        self.assertLess(
            release.android_version_code("2.2.1-rc.98"),
            release.android_version_code("2.2.1"),
        )
        self.assertLess(
            release.android_version_code("2.2.1"),
            release.android_version_code("2.2.2-rc.1"),
        )

    def test_rejects_invalid_rc_numbers(self):
        for version in ("2.2.1-rc.0", "2.2.1-rc.99"):
            with self.subTest(version=version), self.assertRaises(ValueError):
                release.android_version_code(version)

    def test_validate_prerelease_checks_base_version_and_rc_order(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "version.txt").write_text("2.2.1", encoding="utf-8")
            with patch.object(release, "ROOT", root):
                with contextlib.redirect_stdout(io.StringIO()) as output:
                    release.validate_prerelease("2.2.1-rc.2", "2.1.6", "2.2.1-rc.1")
                self.assertIn("version_code=2020102", output.getvalue())
                with self.assertRaisesRegex(ValueError, "higher"):
                    release.validate_prerelease(
                        "2.2.1-rc.1", "2.1.6", "2.2.1-rc.2"
                    )


if __name__ == "__main__":
    unittest.main()
