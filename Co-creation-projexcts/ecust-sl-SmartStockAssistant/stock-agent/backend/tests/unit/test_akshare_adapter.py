# backend/tests/unit/test_akshare_adapter.py
from unittest.mock import AsyncMock, patch, MagicMock
import pandas as pd
import pytest

from data.sources.akshare_adapter import AKShareAdapter
from data.sources.base import StockQuote, KlineBar, FundamentalData


# ── 构造 mock DataFrame ───────────────────────────────────────────────
def make_spot_df(symbol="600519"):
    return pd.DataFrame([{
        "代码": symbol,
        "最新价": 1800.0,
        "涨跌幅": 1.5,
        "今开": 1780.0,
        "最高": 1810.0,
        "最低": 1775.0,
        "成交量": 5_000_000,
        "市盈率-动态": 28.5,
        "市净率": 9.2,
        "总市值": 2_260_000_000_000,
    }])


def make_kline_df():
    return pd.DataFrame([
        {"日期": "2026-05-13", "开盘": 1760.0, "最高": 1790.0,
         "最低": 1755.0, "收盘": 1780.0, "成交量": 4_800_000},
        {"日期": "2026-05-14", "开盘": 1780.0, "最高": 1800.0,
         "最低": 1770.0, "收盘": 1795.0, "成交量": 5_100_000},
        {"日期": "2026-05-15", "开盘": 1795.0, "最高": 1815.0,
         "最低": 1788.0, "收盘": 1800.0, "成交量": 5_000_000},
    ])


# ── 测试：实时行情 ────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_get_realtime_quote_success():
    with patch("data.sources.akshare_adapter.ak.stock_zh_a_spot_em",
               return_value=make_spot_df()):
        adapter = AKShareAdapter()
        quote = await adapter.get_realtime_quote("600519")

    assert isinstance(quote, StockQuote)
    assert quote.symbol == "600519"
    assert quote.price == 1800.0
    assert quote.change_pct == 1.5


@pytest.mark.asyncio
async def test_get_realtime_quote_symbol_not_found():
    empty_df = pd.DataFrame(columns=["代码", "最新价", "涨跌幅",
                                      "今开", "最高", "最低", "成交量"])
    with patch("data.sources.akshare_adapter.ak.stock_zh_a_spot_em",
               return_value=empty_df):
        adapter = AKShareAdapter()
        with pytest.raises(RuntimeError, match="AKShare 实时行情获取失败"):
            await adapter.get_realtime_quote("999999")


# ── 测试：K 线数据 ────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_get_kline_success():
    with patch("data.sources.akshare_adapter.ak.stock_zh_a_hist",
               return_value=make_kline_df()):
        adapter = AKShareAdapter()
        bars = await adapter.get_kline("600519", period="daily", limit=3)

    assert isinstance(bars, list)
    assert len(bars) == 3
    assert isinstance(bars[0], KlineBar)
    assert bars[-1].close == 1800.0


@pytest.mark.asyncio
async def test_get_kline_limit():
    with patch("data.sources.akshare_adapter.ak.stock_zh_a_hist",
               return_value=make_kline_df()):
        adapter = AKShareAdapter()
        bars = await adapter.get_kline("600519", limit=2)

    # limit=2 只返回最后 2 根
    assert len(bars) == 2


# ── 测试：基本面数据 ──────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_get_fundamental_success():
    with patch("data.sources.akshare_adapter.ak.stock_zh_a_spot_em",
               return_value=make_spot_df()):
        adapter = AKShareAdapter()
        data = await adapter.get_fundamental("600519")

    assert isinstance(data, FundamentalData)
    assert data.pe_ratio == 28.5
    assert data.pb_ratio == 9.2
    assert data.market_cap == pytest.approx(22600.0, rel=1e-3)