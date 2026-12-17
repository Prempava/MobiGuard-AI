import os, tempfile, unittest
from server import load_env


class EnvTests(unittest.TestCase):
    def test_load_env(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as f:
            f.write("MG_TEST=\"abc\"\n")
        os.environ.pop("MG_TEST", None)
        load_env(f.name)
        self.assertEqual(os.environ.pop("MG_TEST"), "abc")
