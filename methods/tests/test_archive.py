"""Tests for the archive freshness rule (DECISIONS.md D-025)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from archive import is_fresh  # noqa: E402

META = {"retrieved_at_utc": "2026-11-26T19:51:20Z"}


class Fresh(unittest.TestCase):
    def test_close_snapshot_is_fresh(self):
        self.assertTrue(is_fresh({"snapshot_timestamp": "20261001120000"}, META))

    def test_old_snapshot_is_not(self):
        self.assertFalse(is_fresh({"snapshot_timestamp": "20230113152806"}, META))

    def test_missing_snapshot_is_not(self):
        self.assertFalse(is_fresh({}, META))
        self.assertFalse(is_fresh(None, META))


if __name__ == "__main__":
    unittest.main()
