# backend/tests/unit/test_technical.py
import pytest
from agent.nodes.technical import (
    _calc_ma,
    _calc_rsi,
    _calc_macd,
    _calc_volume_trend,
    _calc_technical_score,
    technical_node,
)
from agent.state import make_initial_state


# ── 构造测试数据 ──────────────────────────────────────────────────────
def make_uptrend_closes(n=30) -> list[float]:
    """模拟上升趋势：整体向上但有小幅回调"""
    import random
    random.seed(42)
    closes = [100.0]
    for _ in range(n - 1):
        # 70% 概率上涨，30% 概率小幅回调
        change = random.choice([0.8, 0.8, 0.8, 0.8, 0.8, 0.8, 0.8, -0.3, -0.3, -0.3])
        closes.append(round(closes[-1] + change, 2))
    return closes


def make_downtrend_closes(n=30) -> list[float]:
    """模拟下降趋势：整体向下但有小幅反弹"""
    import random
    random.seed(42)
    closes = [130.0]
    for _ in range(n - 1):
        # 70% 概率下跌，30% 概率小幅反弹
        change = random.choice([-0.8, -0.8, -0.8, -0.8, -0.8, -0.8, -0.8, 0.3, 0.3, 0.3])
        closes.append(round(closes[-1] + change, 2))
    return closes


def make_kline_data(closes: list[float]) -> list[dict]:
    return [
        {
            "date": f"2026-05-{i+1:02d}",
            "open": c - 1.0,
            "high": c + 2.0,
            "low": c - 2.0,
            "close": c,
            "volume": 5_000_000 + i * 10_000,
        }
        for i, c in enumerate(closes)
    ]


# ── 测试：MA 计算 ─────────────────────────────────────────────────────
def test_calc_ma_correct():
    closes = [10.0, 20.0, 30.0, 40.0, 50.0]
    assert _calc_ma(closes, 5) == 30.0


def test_calc_ma_insufficient_data():
    assert _calc_ma([10.0, 20.0], 5) is None


# ── 测试：RSI 计算 ────────────────────────────────────────────────────
def test_calc_rsi_range():
    closes = make_uptrend_closes(30)
    rsi = _calc_rsi(closes, 14)
    assert rsi is not None
    assert 0 <= rsi <= 100


def test_calc_rsi_uptrend_high():
    """上升趋势 RSI 应该偏高"""
    closes = make_uptrend_closes(30)
    rsi = _calc_rsi(closes, 14)
    assert rsi > 50


def test_calc_rsi_downtrend_low():
    """下降趋势 RSI 应该偏低"""
    closes = make_downtrend_closes(30)
    rsi = _calc_rsi(closes, 14)
    assert rsi < 50


def test_calc_rsi_insufficient_data():
    assert _calc_rsi([10.0, 20.0], 14) is None


# ── 测试：MACD 计算 ───────────────────────────────────────────────────
def test_calc_macd_returns_dict():
    closes = make_uptrend_closes(40)
    macd = _calc_macd(closes)
    assert macd is not None
    assert "macd" in macd
    assert "signal" in macd
    assert "histogram" in macd


def test_calc_macd_insufficient_data():
    assert _calc_macd([10.0] * 10) is None


def test_calc_macd_uptrend_positive_histogram():
    """上升趋势 MACD 柱状图应为正"""
    closes = make_uptrend_closes(40)
    macd = _calc_macd(closes)
    assert macd["histogram"] > 0


# ── 测试：量能趋势 ────────────────────────────────────────────────────
def test_volume_trend_up():
    volumes = [1_000_000] * 5 + [2_000_000] * 5  # 明显放量
    assert _calc_volume_trend(volumes) == "volume_up"


def test_volume_trend_down():
    volumes = [2_000_000] * 5 + [1_000_000] * 5  # 明显缩量
    assert _calc_volume_trend(volumes) == "volume_down"


def test_volume_trend_stable():
    volumes = [1_000_000] * 10  # 平稳
    assert _calc_volume_trend(volumes) == "volume_stable"


# ── 测试：综合评分 ────────────────────────────────────────────────────
def test_technical_score_bullish():
    """多头信号应得高分"""
    score, signals = _calc_technical_score(
        ma5=115.0, ma10=110.0, ma20=105.0,   # 多头排列
        rsi=55.0,                              # 健康区间
        macd={"macd": 1.0, "signal": 0.5, "histogram": 1.0},  # 红柱金叉
        volume_trend="volume_up",             # 放量
        current_price=118.0,                  # 价格在均线上方
    )
    assert score > 70
    assert any("多头" in s for s in signals)


def test_technical_score_bearish():
    """空头信号应得低分"""
    score, signals = _calc_technical_score(
        ma5=95.0, ma10=100.0, ma20=105.0,    # 空头排列
        rsi=75.0,                             # 超买
        macd={"macd": -1.0, "signal": 0.5, "histogram": -3.0},  # 绿柱
        volume_trend="volume_down",
        current_price=92.0,
    )
    assert score < 50


def test_technical_score_bounds():
    """评分必须在 0~100 之间"""
    score, _ = _calc_technical_score(
        None, None, None, None, None, "unknown", 100.0
    )
    assert 0 <= score <= 100


# ── 测试：节点完整流程 ────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_technical_node_success():
    closes = make_uptrend_closes(30)
    state = {
        **make_initial_state("600519", "A股"),
        "kline_data": make_kline_data(closes),
        "realtime_data": {"price": closes[-1]},
    }
    result = await technical_node(state)

    assert result["technical_score"] is not None
    assert 0 <= result["technical_score"] <= 100
    assert isinstance(result["technical_signals"], list)
    assert isinstance(result["technical_indicators"], dict)


@pytest.mark.asyncio
async def test_technical_node_insufficient_kline():
    """K线不足 5 根时返回默认分 50"""
    state = {
        **make_initial_state("600519", "A股"),
        "kline_data": [{"close": 100.0, "volume": 1000000}] * 3,
        "realtime_data": {"price": 100.0},
    }
    result = await technical_node(state)
    assert result["technical_score"] == 50.0


@pytest.mark.asyncio
async def test_technical_node_no_kline():
    """无 K 线数据时不崩溃"""
    state = {**make_initial_state("AAPL", "美股"), "kline_data": None}
    result = await technical_node(state)
    assert result["technical_score"] == 50.0