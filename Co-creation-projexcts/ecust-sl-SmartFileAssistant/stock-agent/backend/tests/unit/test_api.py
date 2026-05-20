# backend/tests/unit/test_api.py
import pytest
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


# ── mock 的分析结果 ───────────────────────────────────────────────────
def make_mock_result(symbol="600519", market="A股"):
    return {
        "symbol": symbol,
        "market": market,
        "realtime_data": {"price": 1800.0},
        "kline_data": [],
        "news_data": [],
        "fundamental_data": {},
        "sentiment_score": 0.65,
        "sentiment_label": "positive",
        "sentiment_reason": "业绩超预期",
        "sentiment_factors": ["季报超预期"],
        "technical_score": 72.0,
        "technical_signals": ["均线多头排列"],
        "technical_indicators": {},
        "fundamental_score": 78.0,
        "fundamental_signals": ["PE 合理", "成长稳健"],
        "final_report": "## 模拟报告\n分析内容...",
        "risk_level": "low",
        "error": None,
    }


# ── 测试：健康检查 ────────────────────────────────────────────────────
def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data
    assert "mock_mode" in data


# ── 测试：分析接口正常返回 ────────────────────────────────────────────
def test_analyze_a_stock_success():
    with patch("api.routes.analysis.run_analysis",
               new_callable=AsyncMock,
               return_value=make_mock_result("600519", "A股")):
        response = client.post(
            "/api/v1/analyze",
            json={"symbol": "600519", "market": "A股"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["symbol"] == "600519"
    assert data["risk_level"] == "low"
    assert data["scores"]["sentiment"] == 0.65
    assert data["scores"]["technical"] == 72.0
    assert data["scores"]["fundamental"] == 78.0
    assert "模拟报告" in data["report"]


def test_analyze_us_stock_success():
    with patch("api.routes.analysis.run_analysis",
               new_callable=AsyncMock,
               return_value=make_mock_result("AAPL", "美股")):
        response = client.post(
            "/api/v1/analyze",
            json={"symbol": "AAPL", "market": "美股"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["symbol"] == "AAPL"
    assert data["market"] == "美股"


# ── 测试：参数校验 ────────────────────────────────────────────────────
def test_analyze_invalid_market():
    response = client.post(
        "/api/v1/analyze",
        json={"symbol": "600519", "market": "日股"},
    )
    assert response.status_code == 400
    assert "market" in response.json()["detail"]


def test_analyze_missing_symbol():
    response = client.post(
        "/api/v1/analyze",
        json={"market": "A股"},
    )
    assert response.status_code == 422


def test_analyze_missing_market():
    response = client.post(
        "/api/v1/analyze",
        json={"symbol": "600519"},
    )
    assert response.status_code == 422


# ── 测试：内部异常处理 ────────────────────────────────────────────────
def test_analyze_internal_error():
    with patch("api.routes.analysis.run_analysis",
               new_callable=AsyncMock,
               side_effect=Exception("数据源连接失败")):
        response = client.post(
            "/api/v1/analyze",
            json={"symbol": "600519", "market": "A股"},
        )

    assert response.status_code == 500
    assert "数据源连接失败" in response.json()["detail"]


# 追加到 backend/tests/unit/test_api.py 末尾

# ── 测试：搜索接口 ────────────────────────────────────────────────────
def test_search_us_stock_by_symbol():
    response = client.get("/api/v1/search?q=AAPL")
    assert response.status_code == 200
    data = response.json()
    assert any(s["symbol"] == "AAPL" for s in data)


def test_search_us_stock_by_name():
    response = client.get("/api/v1/search?q=特斯拉")
    assert response.status_code == 200
    data = response.json()
    assert any(s["symbol"] == "TSLA" for s in data)


def test_search_empty_query():
    response = client.get("/api/v1/search?q=")
    assert response.status_code == 422


def test_search_returns_list():
    response = client.get("/api/v1/search?q=NVDA")
    assert response.status_code == 200
    assert isinstance(response.json(), list)