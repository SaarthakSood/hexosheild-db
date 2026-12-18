import unittest
from datetime import timezone

from check_database import parse_build_time


class ParseBuildTimeTests(unittest.TestCase):
    def test_parses_current_sigtool_colon_time_format(self):
        value = parse_build_time("File: daily.cvd\\nBuild time: 09 Dec 2007 15:50 +0000\\n")
        self.assertIsNotNone(value)
        self.assertEqual(value.utcoffset().total_seconds(), 0)

    def test_parses_current_sigtool_non_utc_offset(self):
        value = parse_build_time("Build time: 30 Jan 2023 03:24 -0500")
        self.assertIsNotNone(value)
        self.assertEqual(value.utcoffset().total_seconds(), -18000)

    def test_parses_sigtool_utc_offset(self):
        value = parse_build_time("Database name: daily\nBuild time: 18 Dec 2026 01-23 +0000\n")
        self.assertIsNotNone(value)
        self.assertEqual(value.utcoffset().total_seconds(), 0)

    def test_parses_non_utc_offset(self):
        value = parse_build_time("Build time: 18 Dec 2026 06-53 +0530")
        self.assertIsNotNone(value)
        self.assertEqual(value.utcoffset().total_seconds(), 19800)

    def test_assumes_utc_when_offset_is_missing(self):
        value = parse_build_time("Build time: 18 Dec 2026 01-23")
        self.assertIsNotNone(value)
        self.assertEqual(value.tzinfo, timezone.utc)

    def test_rejects_missing_or_unrecognised_build_time(self):
        self.assertIsNone(parse_build_time("Version: 123"))
        self.assertIsNone(parse_build_time("Build time: not-a-date"))


if __name__ == "__main__":
    unittest.main()
