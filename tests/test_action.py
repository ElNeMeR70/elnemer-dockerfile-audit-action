import unittest
import entrypoint

class TestDockerfileAudit(unittest.TestCase):
    def test_hardened_vs_insecure(self):
        good = "FROM python:3.12-slim\nCOPY . /app\nUSER appuser\n"
        self.assertEqual(entrypoint.audit_dockerfile(good)["score"], 100)
        bad = "FROM ubuntu:latest\nADD . /app\n"
        res = entrypoint.audit_dockerfile(bad)
        self.assertLessEqual(res["score"], 60)
        self.assertGreaterEqual(len(res["issues"]), 3)

if __name__ == "__main__":
    unittest.main()
