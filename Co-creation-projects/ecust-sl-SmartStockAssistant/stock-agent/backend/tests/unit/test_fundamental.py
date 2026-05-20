# backend/tests/unit/test_fundamental.py
import pytest
from agent.nodes.fundamental import (
    _score_pe,
    _score_pb,
    _score_growth,
    _score_market_cap,
    calc_fundamental_score,
    fundamental_node,
)
from agent.state import make_initial_state


# ── 测试：PE 评分 ─────────────────────────────────────────────────────
def test_score_pe_a_share_low():
    score, signal = _score_pe(12.0, "A股")
    assert score == 30.0
    assert "低估值" in signal


def test_score_pe_a_share_high():
    score, signal = _score_pe(50.0, "A股")
    assert score == 5.0
    assert "高估值" in signal


def test_score_pe_us_reasonable():
    score, signal = _score_pe(28.0, "美股")
    assert score == 25.0
    assert "合理" in signal


def test_score_pe_negative():
    score, signal = _score_pe(-5.0, "A股")
    assert score == 10.0
    assert "亏损" in signal


# ── 测试：PB 评分 ─────────────────────────────────────────────────────
def test_score_pb_below_one():
    score, signal = _score_pb(0.8)
    assert score == 20.0
    assert "破净" in signal


def test_score_pb_reasonable():
    score, signal = _score_pb(2.5)
    assert score == 18.0


def test_score_pb_high():
    score, signal = _score_pb(8.0)
    assert score == 5.0


# ── 测试：成长性评分 ──────────────────────────────────────────────────
def test_score_growth_high():
    score, signal = _score_growth(35.0, 40.0)
    assert score == 30.0
    assert "高速成长" in signal


def test_score_growth_stable():
    score, signal = _score_growth(18.0, 20.0)
    assert score == 22.0
    assert "稳健" in signal


def test_score_growth_negative():
    score, signal = _score_growth(-5.0, -10.0)
    assert score == 3.0
    assert "下滑" in signal


# ── 测试：市值评分 ────────────────────────────────────────────────────
def test_score_market_cap_large_a():
    score, signal = _score_market_cap(5000.0, "A股")
    assert score == 20.0
    assert "龙头" in signal


def test_score_market_cap_small_a():
    score, signal = _score_market_cap(50.0, "A股")
    assert score == 6.0
    assert "小盘" in signal


def test_score_market_cap_large_us():
    score, signal = _score_market_cap(20000.0, "美股")
    assert score == 20.0


# ── 测试：综合评分 ────────────────────────────────────────────────────
def test_calc_fundamental_score_high_quality():
    """高质量企业应得高分"""
    score, signals = calc_fundamental_score(
        pe_ratio=20.0,
        pb_ratio=2.0,
        revenue_growth=25.0,
        profit_growth=30.0,
        market_cap=5000.0,
        market="A股",
    )
    assert score >= 80
    assert len(signals) == 4


def test_calc_fundamental_score_poor():
    """质量差的企业应得低分"""
    score, signals = calc_fundamental_score(
        pe_ratio=80.0,
        pb_ratio=10.0,
        revenue_growth=-10.0,
        profit_growth=-20.0,
        market_cap=30.0,
        market="A股",
    )
    assert score < 30


def test_calc_fundamental_score_bounds():
    """评分必须在 0~100 之间"""
    score, _ = calc_fundamental_score(
        pe_ratio=0.0,
        pb_ratio=0.0,
        revenue_growth=0.0,
        profit_growth=0.0,
        market_cap=0.0,
        market="A股",
    )
    assert 0 <= score <= 100


# ── 测试：节点完整流程 ────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_fundamental_node_success():
    state = {
        **make_initial_state("600519", "A股"),
        "fundamental_data": {
            "symbol": "600519",
            "pe_ratio": 28.5,
            "pb_ratio": 9.2,
            "market_cap": 22600.0,
            "revenue_growth": 18.3,
            "profit_growth": 15.7,
        },
    }
    result = await fundamental_node(state)

    assert result["fundamental_score"] is not None
    assert 0 <= result["fundamental_score"] <= 100
    assert isinstance(result["fundamental_signals"], list)
    assert len(result["fundamental_signals"]) == 4


@pytest.mark.asyncio
async def test_fundamental_node_no_data():
    """无基本面数据时返回默认分 50"""
    state = {**make_initial_state("AAPL", "美股"), "fundamental_data": None}
    result = await fundamental_node(state)
    assert result["fundamental_score"] == 50.0
    assert "默认" in result["fundamental_signals"][0]


@pytest.mark.asyncio
async def test_fundamental_node_us_stock():
    """美股估值体系测试"""
    state = {
        **make_initial_state("AAPL", "美股"),
        "fundamental_data": {
            "symbol": "AAPL",
            "pe_ratio": 28.0,
            "pb_ratio": 45.0,
            "market_cap": 29500.0,
            "revenue_growth": 6.0,
            "profit_growth": 8.0,
        },
    }
    result = await fundamental_node(state)
    assert result["fundamental_score"] is not None
    assert 0 <= result["fundamental_score"] <= 100