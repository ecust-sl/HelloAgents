# backend/tests/unit/test_graph.py
import pytest
from unittest.mock import patch

from agent.graph import build_graph, run_analysis, _route_after_collection, _route_after_analysis
from agent.state import make_initial_state


# ── 测试：graph 编译 ──────────────────────────────────────────────────
def test_graph_builds_successfully():
    g = build_graph()
    assert g is not None


# ── 测试：路由函数 ────────────────────────────────────────────────────
def test_route_after_collection_all_none():
    state = {**make_initial_state("600519", "A股"),
             "realtime_data": None, "kline_data": None, "fundamental_data": None}
    assert _route_after_collection(state) == "end"


def test_route_after_collection_has_data():
    state = {**make_initial_state("600519", "A股"),
             "realtime_data": {"price": 100.0},
             "kline_data": None,
             "fundamental_data": None}
    assert _route_after_collection(state) == "analyze"


def test_route_after_analysis_normal():
    state = {**make_initial_state("600519", "A股"),
             "sentiment_score": 0.3,
             "technical_score": 60.0}
    assert _route_after_analysis(state) == "report"


def test_route_after_analysis_risk_warning():
    """情感极度悲观 + 技术极弱 → 风险预警"""
    state = {**make_initial_state("600519", "A股"),
             "sentiment_score": -0.8,
             "technical_score": 20.0}
    assert _route_after_analysis(state) == "risk_warning"


def test_route_after_analysis_only_bad_sentiment():
    """只有情感差，技术面还行 → 正常报告"""
    state = {**make_initial_state("600519", "A股"),
             "sentiment_score": -0.8,
             "technical_score": 60.0}
    assert _route_after_analysis(state) == "report"


# ── 测试：mock 模式完整流程 ───────────────────────────────────────────
# 替换 test_pipeline_risk_warning_path 这个测试函数
@pytest.mark.asyncio
async def test_pipeline_risk_warning_path():
    """触发风险预警时 risk_level 应为 high"""
    async def mock_collector(state):
        return {
            **state,
            "realtime_data": {"price": 100.0},
            "kline_data": [{"close": 100.0, "volume": 1000}],
            "fundamental_data": {
                "pe_ratio": 30.0, "pb_ratio": 3.0,
                "market_cap": 500.0,
                "revenue_growth": 5.0, "profit_growth": 5.0,
            },
            "news_data": [],
        }

    async def mock_sentiment(state):
        return {
            **state,
            "sentiment_score": -0.85,
            "sentiment_label": "negative",
            "sentiment_reason": "极度悲观",
            "sentiment_factors": [],
        }

    # 补上 technical 和 fundamental 的 mock，避免触发真实计算后路由不一致
    async def mock_technical(state):
        return {**state, "technical_score": 20.0, "technical_signals": [], "technical_indicators": {}}

    async def mock_fundamental(state):
        return {**state, "fundamental_score": 30.0, "fundamental_signals": []}

    with patch("agent.graph.data_collector_node", side_effect=mock_collector), \
         patch("agent.graph.sentiment_node",      side_effect=mock_sentiment), \
         patch("agent.graph.technical_node",      side_effect=mock_technical), \
         patch("agent.graph.fundamental_node",    side_effect=mock_fundamental):

        g = build_graph()
        result = await g.ainvoke(make_initial_state("600519", "A股"))

    assert result["risk_level"] == "high"
    assert "风险预警" in result["final_report"]

# ── 测试：美股流程 ────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_full_pipeline_us_stock():
    with patch("agent.nodes.data_collector.settings") as dc_cfg, \
         patch("agent.nodes.sentiment.settings") as s_cfg, \
         patch("agent.nodes.report_generator.settings") as r_cfg:

        dc_cfg.use_mock_data = True
        s_cfg.use_mock_data = True
        r_cfg.use_mock_data = True

        result = await run_analysis("AAPL", "美股")

    assert result["symbol"] == "AAPL"
    assert result["final_report"] is not None