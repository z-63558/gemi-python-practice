"""Python 数据处理练习：读 CSV 表格，按类别汇总数字。

学到的点（大白话）：
- csv.DictReader 把表格每一行读成一个字典，列名就是键。
- 真实数据常有空值和写错的数字，要先清洗、跳过坏行并计数，
  不能一遇到坏数据就整个程序崩掉。
- 用字典按类别分组，再算每组的个数、总和、平均值。
- 把“读数据”和“算数据”分开写，测试时不用真的准备文件。
"""

from __future__ import annotations

import csv
import io
from collections import defaultdict
from dataclasses import dataclass


@dataclass
class GroupStats:
    count: int
    total: float
    average: float


def parse_rows(text: str, group_column: str, value_column: str):
    """从 CSV 文本里提取 (类别, 数值) 列表，返回 (好行, 坏行数)。"""
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise ValueError("CSV 没有表头")
    missing = [c for c in (group_column, value_column) if c not in reader.fieldnames]
    if missing:
        raise ValueError(f"CSV 缺少列: {', '.join(missing)}")

    rows: list[tuple[str, float]] = []
    bad = 0
    for raw in reader:
        group = (raw.get(group_column) or "").strip()
        value_text = (raw.get(value_column) or "").strip()
        if not group or not value_text:
            bad += 1
            continue
        try:
            value = float(value_text)
        except ValueError:
            bad += 1
            continue
        rows.append((group, value))
    return rows, bad


def summarize(rows: list[tuple[str, float]]) -> dict[str, GroupStats]:
    """按类别汇总：个数、总和、平均值。结果按类别名排序，方便对照。"""
    buckets: dict[str, list[float]] = defaultdict(list)
    for group, value in rows:
        buckets[group].append(value)
    return {
        group: GroupStats(
            count=len(values),
            total=round(sum(values), 2),
            average=round(sum(values) / len(values), 2),
        )
        for group, values in sorted(buckets.items())
    }


def summarize_csv(text: str, group_column: str, value_column: str):
    rows, bad = parse_rows(text, group_column, value_column)
    return summarize(rows), bad


def format_report(stats: dict[str, GroupStats], bad: int) -> str:
    lines = ["类别 | 个数 | 总和 | 平均"]
    for group, s in stats.items():
        lines.append(f"{group} | {s.count} | {s.total:.2f} | {s.average:.2f}")
    lines.append(f"跳过的坏行: {bad}")
    return "\n".join(lines)


if __name__ == "__main__":
    demo = """city,score
Beijing,88
Shanghai,92
Beijing,76
,50
Shanghai,not-a-number
Shanghai,84
"""
    stats, bad = summarize_csv(demo, "city", "score")
    print(format_report(stats, bad))
