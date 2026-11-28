import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import methods as M  # noqa: E402


class MakeBatches(unittest.TestCase):
    def test_chunks_keep_order_and_names(self):
        ids = [f"X{i}" for i in range(17)]
        b = M.make_batches(ids, 8)
        self.assertEqual([n for n, _ in b], ["b01", "b02", "b03"])
        self.assertEqual([len(x) for _, x in b], [8, 8, 1])
        self.assertEqual([i for _, x in b for i in x], ids)

    def test_empty_and_bad_size(self):
        self.assertEqual(M.make_batches([], 5), [])
        self.assertEqual(M.make_batches(["a", "b"], 0), [("b01", ["a"]), ("b02", ["b"])])


class AgentFile(unittest.TestCase):
    def test_city_ids_use_double_underscore(self):
        self.assertTrue(M.agent_file("city", "PS/jerusalem").endswith(os.path.join("city", "PS__jerusalem.json")))
        self.assertTrue(M.agent_file("params", "TR.a1").endswith(os.path.join("params", "TR.a1.json")))


if __name__ == "__main__":
    unittest.main()
