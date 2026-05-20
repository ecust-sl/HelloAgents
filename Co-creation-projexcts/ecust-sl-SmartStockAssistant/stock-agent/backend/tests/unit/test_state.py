# backend/tests/unit/test_state.py
from agent.state import make_initial_state


def test_initial_state_required_fields():
    state = make_initial_state("600519", "A股")
    assert state["symbol"] == "600519"
    assert state["market"] == "A股"


def test_initial_state_optional_fields_are_none():
    state = make_initial_state("AAPL", "美股")
    optional_fields = [
        "realtime_data", "kline_data", "fundamental_data",
        "technical_score", "sentiment_score", "fundamental_score",
        "final_report", "risk_level", "error",
    ]
    for field in optional_fields:
        assert state[field] is None, f"{field} 应为 None"