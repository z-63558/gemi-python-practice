"""迷你测试运行器（自学练习，灵感来自 pytest 的思路，自己实现）。

学到的思路（读 pytest-dev/pytest，约 1.5 万收藏，只看结构和理念，
没有复制它的代码）：
1. 测试就是普通函数，函数名以 test_ 开头，里面用普通的 assert。
2. 运行器负责“找”测试：自动收集 test_ 开头的函数，不用手动登记。
3. 一个测试失败不应该让后面的测试全停：逐个跑、逐个记结果。
4. 最后给汇总，并用退出码告诉外面成功还是失败（0 成功，1 有失败），
   这样脚本和自动化流程能直接判断。

用法：
    python mini_test_runner.py my_tests.py
    # my_tests.py 里写 def test_xxx(): assert ...
"""

from __future__ import annotations

import importlib.util
import sys
import traceback
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType


@dataclass
class TestResult:
    name: str
    passed: bool
    error: str = ""


@dataclass
class RunSummary:
    results: list[TestResult] = field(default_factory=list)

    @property
    def passed(self) -> int:
        return sum(1 for r in self.results if r.passed)

    @property
    def failed(self) -> int:
        return sum(1 for r in self.results if not r.passed)

    @property
    def exit_code(self) -> int:
        return 0 if self.failed == 0 else 1

    def format(self) -> str:
        lines = []
        for r in self.results:
            mark = "PASS" if r.passed else "FAIL"
            lines.append(f"[{mark}] {r.name}")
            if not r.passed and r.error:
                lines.append("       " + r.error.replace("\n", "\n       "))
        lines.append(f"\n{self.passed} passed, {self.failed} failed, "
                     f"{len(self.results)} total")
        return "\n".join(lines)


def collect_tests(module: ModuleType) -> list[tuple[str, object]]:
    """收集模块里所有 test_ 开头的可调用对象，按名字排序保证顺序稳定。"""
    found = []
    for name in sorted(dir(module)):
        if name.startswith("test_"):
            obj = getattr(module, name)
            if callable(obj):
                found.append((name, obj))
    return found


def run_tests(module: ModuleType) -> RunSummary:
    """逐个运行测试；断言失败或抛异常都记为失败，不中断后面的测试。"""
    summary = RunSummary()
    for name, func in collect_tests(module):
        try:
            func()
        except BaseException:  # noqa: BLE001 - 测试运行器要兜住一切失败
            summary.results.append(
                TestResult(name, False, traceback.format_exc(limit=3).strip())
            )
        else:
            summary.results.append(TestResult(name, True))
    return summary


def load_module(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(path.stem, path)
    if spec is None or spec.loader is None:
        raise ValueError(f"无法加载文件: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("用法: python mini_test_runner.py <测试文件.py>")
        return 2
    path = Path(argv[0])
    if not path.is_file():
        print(f"文件不存在: {path}")
        return 2
    summary = run_tests(load_module(path))
    print(summary.format())
    return summary.exit_code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
