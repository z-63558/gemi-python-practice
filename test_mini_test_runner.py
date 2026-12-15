"""mini_test_runner 的测试（用普通 assert 风格，unittest 也能跑）。"""

import tempfile
import types
import unittest
from pathlib import Path

from mini_test_runner import collect_tests, load_module, main, run_tests


def make_module(**funcs):
    module = types.ModuleType("fake_tests")
    for name, func in funcs.items():
        setattr(module, name, func)
    return module


class TestMiniTestRunner(unittest.TestCase):
    def test_collect_only_test_prefix_sorted(self):
        module = make_module(
            test_b=lambda: None,
            helper=lambda: None,
            test_a=lambda: None,
            not_a_test=42,
        )
        self.assertEqual([n for n, _ in collect_tests(module)],
                         ["test_a", "test_b"])

    def test_all_pass_exit_code_zero(self):
        summary = run_tests(make_module(test_ok=lambda: None))
        self.assertEqual((summary.passed, summary.failed), (1, 0))
        self.assertEqual(summary.exit_code, 0)

    def test_failure_does_not_stop_later_tests(self):
        def boom():
            assert 1 == 2, "故意失败"

        ran = []
        summary = run_tests(make_module(
            test_a_boom=boom,
            test_b_after=lambda: ran.append(True),
        ))
        self.assertEqual(ran, [True])
        self.assertEqual((summary.passed, summary.failed), (1, 1))
        self.assertEqual(summary.exit_code, 1)
        self.assertIn("故意失败", summary.results[0].error)

    def test_exception_counts_as_failure(self):
        def crash():
            raise ValueError("炸了")

        summary = run_tests(make_module(test_crash=crash))
        self.assertEqual(summary.failed, 1)
        self.assertIn("ValueError", summary.results[0].error)

    def test_no_tests_is_success_with_zero_total(self):
        summary = run_tests(make_module())
        self.assertEqual(len(summary.results), 0)
        self.assertEqual(summary.exit_code, 0)
        self.assertIn("0 total", summary.format())

    def test_load_module_and_main_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "my_tests.py"
            path.write_text(
                "def test_add():\n    assert 1 + 1 == 2\n"
                "def test_bad():\n    assert False\n",
                encoding="utf-8",
            )
            module = load_module(path)
            self.assertEqual(len(collect_tests(module)), 2)
            self.assertEqual(main([str(path)]), 1)  # 有一个失败 -> 退出码 1

    def test_main_usage_errors(self):
        self.assertEqual(main([]), 2)
        self.assertEqual(main(["/不存在的文件.py"]), 2)


if __name__ == "__main__":
    unittest.main()
