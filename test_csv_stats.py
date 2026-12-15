"""csv_stats 的测试：正常汇总、坏行跳过、缺列报错。"""

import unittest

from csv_stats import format_report, parse_rows, summarize_csv


class TestCsvStats(unittest.TestCase):
    def test_summarize_groups(self):
        text = "city,score\nBeijing,80\nShanghai,90\nBeijing,100\n"
        stats, bad = summarize_csv(text, "city", "score")
        self.assertEqual(bad, 0)
        self.assertEqual(stats["Beijing"].count, 2)
        self.assertEqual(stats["Beijing"].total, 180.0)
        self.assertEqual(stats["Beijing"].average, 90.0)
        self.assertEqual(stats["Shanghai"].average, 90.0)

    def test_bad_rows_are_skipped_and_counted(self):
        text = "city,score\nBeijing,80\n,50\nShanghai,oops\nShanghai,\n"
        rows, bad = parse_rows(text, "city", "score")
        self.assertEqual(rows, [("Beijing", 80.0)])
        self.assertEqual(bad, 3)

    def test_missing_column_raises(self):
        with self.assertRaises(ValueError):
            summarize_csv("city,score\nBeijing,80\n", "city", "weight")

    def test_report_mentions_bad_rows(self):
        stats, bad = summarize_csv("city,score\nBeijing,80\n,1\n", "city", "score")
        report = format_report(stats, bad)
        self.assertIn("Beijing | 1 | 80.00 | 80.00", report)
        self.assertIn("跳过的坏行: 1", report)


if __name__ == "__main__":
    unittest.main()
