"""methods.best_source: the best-evidenced source beside a divided city's grade (D-130)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import methods as M

CDOC = {"script_judgment": {"authorities": {"a1": {"grade": "C", "reproduction": "R1"},
                                            "a2": {"grade": "B", "reproduction": "R2"},
                                            "a3": {"grade": "B", "reproduction": "R1"}}}}


class BestSource(unittest.TestCase):
    def test_grade_then_reproduction(self):
        self.assertEqual(M.best_source({"timing_source_ids": ["a1", "a2", "a3"]}, CDOC), ("a3", "B"))

    def test_only_the_citys_candidates(self):
        self.assertEqual(M.best_source({"timing_source_ids": ["a1"]}, CDOC), ("a1", "C"))

    def test_none(self):
        self.assertEqual(M.best_source({"timing_source_ids": ["city:x"]}, CDOC), ("", ""))
        self.assertEqual(M.best_source(None, None), ("", ""))


if __name__ == "__main__":
    unittest.main()
