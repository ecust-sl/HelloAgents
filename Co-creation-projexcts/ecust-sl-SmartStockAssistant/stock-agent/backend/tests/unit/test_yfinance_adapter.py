# backend/tests/unit/test_yfinance_adapter.py
from unittest.mock import patch, MagicMock
import pandas as pd
import pytest

from data.sources.yfinance_adapter import YFinanceAdapter
from data.sources.base import StockQuote, KlineBar, FundamentalData


# ── 构造 mock 数据 ─────────────────────────────────────────────────────
def make_mock_fast_info():
    info = MagicMock()
    info.last_price = 189.5
    info.last_volume = 52_000_000
    info.previous_close = 187.0
    info.open = 187.5
    info.day_high = 190.2
    info.day_low = 186.8
    return info


def make_mock_kline_df():
    import pandas as pd
    from datetime import date
    idx = pd.to_datetime(["2026-05-13", "2026-05-14", "2026-05-15"])
    df = pd.DataFrame({
        "Open":   [185.0, 187.0, 187.5],
        "High":   [188.0, 190.0, 190.2],
        "Low":    [184.0, 186.0, 186.8],
        "Close":  [187.0, 189.0, 189.5],
        "Volume": [48_000_000, 50_000_000, 52_000_000],
    }, index=idx)
    df.index = pd.DatetimeIndex(df.index)
    return df


def make_mock_info():
    return {
        "trailingPE": 28.6,
        "priceToBook": 45.2,
        "marketCap": 2_950_000_000_000,
        "revenueGrowth": 0.062,
        "earningsGrowth": 0.083,
    }


# ── 测试：实时行情 ────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_get_realtime_quote_success():
    mock_ticker = MagicMock()
    mock_ticker.fast_info = make_mock_fast_info()

    with patch("data.sources.yfinance_adapter.yf.Ticker", return_value=mock_ticker):
        adapter = YFinanceAdapter()
        quote = await adapter.get_realtime_quote("AAPL")

    assert isinstance(quote, StockQuote)
    assert quote.symbol == "AAPL"
    assert quote.price == 189.5
    assert quote.change_pct == pytest.approx(1.34, rel=1e-2)


@pytest.mark.asyncio
async def test_get_realtime_quote_calculates_change_pct():
    info = make_mock_fast_info()
    info.last_price = 200.0
    info.previous_close = 100.0  # 涨幅 100%

    mock_ticker = MagicMock()
    mock_ticker.fast_info = info

    with patch("data.sources.yfinance_adapter.yf.Ticker", return_value=mock_ticker):
        adapter = YFinanceAdapter()
        quote = await adapter.get_realtime_quote("AAPL")

    assert quote.change_pct == pytest.approx(100.0, rel=1e-2)


# ── 测试：K 线数据 ────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_get_kline_success():
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = make_mock_kline_df()

    with patch("data.sources.yfinance_adapter.yf.Ticker", return_value=mock_ticker):
        adapter = YFinanceAdapter()
        bars = await adapter.get_kline("AAPL", period="daily", limit=3)

    assert isinstance(bars, list)
    assert len(bars) == 3
    assert isinstance(bars[0], KlineBar)
    assert bars[-1].close == pytest.approx(189.5, rel=1e-4)


@pytest.mark.asyncio
async def test_get_kline_empty_raises():
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = pd.DataFrame()

    with patch("data.sources.yfinance_adapter.yf.Ticker", return_value=mock_ticker):
        adapter = YFinanceAdapter()
        with pytest.raises(RuntimeError, match="yfinance K线获取失败"):
            await adapter.get_kline("INVALID", period="daily", limit=5)


# ── 测试：基本面数据 ──────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_get_fundamental_success():
    mock_ticker = MagicMock()
    mock_ticker.info = make_mock_info()

    with patch("data.sources.yfinance_adapter.yf.Ticker", return_value=mock_ticker):
        adapter = YFinanceAdapter()
        data = await adapter.get_fundamental("AAPL")

    assert isinstance(data, FundamentalData)
    assert data.pe_ratio == pytest.approx(28.6, rel=1e-4)
    assert data.pb_ratio == pytest.approx(45.2, rel=1e-4)
    assert data.market_cap == pytest.approx(29500.0, rel=1e-2)
    assert data.revenue_growth == pytest.approx(6.2, rel=1e-2)


@pytest.mark.asyncio
async def test_get_fundamental_missing_fields():
    """部分字段缺失时应返回 0.0 而不是崩溃"""
    mock_ticker = MagicMock()
    mock_ticker.info = {}  # 空数据

    with patch("data.sources.yfinance_adapter.yf.Ticker", return_value=mock_ticker):
        adapter = YFinanceAdapter()
        data = await adapter.get_fundamental("AAPL")

    assert data.pe_ratio == 0.0
    assert data.pb_ratio == 0.0