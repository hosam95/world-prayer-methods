"""Grading countries in parallel gives the same files and contexts as one by one."""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import methods as M


class Parallel(unittest.TestCase):
    def test_same_result(self):
        names = ["SE.json", "KR.json", "AD.json", "MC.json"]
        src = [os.path.join(M.COUNTRIES, n) for n in names]
        if not all(map(os.path.exists, src)):
            self.skipTest("country files missing")
        got = []
        for jobs in (1, 3):
            with tempfile.TemporaryDirectory() as d:
                paths = [shutil.copy(p, d) for p in src]
                ctx = M.grade_countries(paths, jobs)
                got.append((ctx, list(ctx), [M.read_json(p) for p in paths]))
        self.assertEqual(got[0], got[1])
        self.assertTrue(got[0][0])


if __name__ == "__main__":
    unittest.main()
