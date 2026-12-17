import unittest
from io import StringIO
from guard import evaluate


def check(text, **kwargs):
    return evaluate(StringIO("status,latency_ms\n" + text), minimum=1, **kwargs)


class GuardTests(unittest.TestCase):
    def test_budget_boundary(self):
        report = check("200,10\n" * 999 + "500,20\n")
        self.assertEqual(report["budget_remaining"], 0)
        self.assertEqual(report["decision"], "PASS")

    def test_two_failures(self):
        report = check("503,600\n200,10\n")
        self.assertEqual(report["failed_checks"], ["availability", "p95_latency"])
        self.assertEqual(report["budget_remaining"], -1)

    def test_nearest_rank(self):
        self.assertEqual(check("200,400\n" + "200,300\n" * 19)["decision"], "PASS")
        self.assertEqual(check("200,400\n" + "200,300\n" * 18)["decision"], "BLOCK")

    def test_client_error_policy(self):
        self.assertEqual(check("404,2")["server_errors"], 0)

    def test_bad_rows(self):
        for line in ("", "200,NaN", "500,-2", "600,2", "200", "200,2,3", "200,inf"):
            with self.subTest(line=line), self.assertRaises(ValueError):
                check(line)

    def test_sample_floor(self):
        with self.assertRaises(ValueError):
            evaluate(StringIO("status,latency_ms\n200,1"))

    def test_invalid_threshold(self):
        with self.assertRaises(ValueError):
            check("200,1", target=101)
