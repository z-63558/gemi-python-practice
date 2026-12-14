"""Python 基础练习：函数、循环、列表。"""

def ema(prices, period):
    """指数移动平均：越新的价格权重越大。"""
    if not prices or period <= 0:
        raise ValueError("prices/period invalid")
    k = 2 / (period + 1)
    value = prices[0]
    for p in prices[1:]:
        value = p * k + value * (1 - k)
    return round(value, 2)

def max_drawdown(prices):
    """最大回撤：从最高点跌到最低点跌了多少（比例）。"""
    peak, worst = prices[0], 0.0
    for p in prices:
        peak = max(peak, p)
        worst = min(worst, p / peak - 1)
    return round(worst, 4)

if __name__ == "__main__":
    demo = [1467, 1458, 1473, 1490, 1454]
    print("EMA:", ema(demo, 3), "最大回撤:", max_drawdown(demo))
