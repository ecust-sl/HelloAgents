# backend/tests/unit/test_base.py
import pytest
from data.sources.base import BaseDataSource, StockQuote, KlineBar, FundamentalData


# ── Mock 实现，模拟真实数据源 ──────────────────────────────────────────
class MockDataSource(BaseDataSource):

    async def get_realtime_quote(self, symbol: str) -> StockQuote:
        return StockQuote(
            symbol=symbol,
            price=1800.0,
            volume=5_000_000,
            change_pct=1.5,
            open=1780.0,
            high=1810.0,
            low=1775.0,
            timestamp="2026-05-15 10:30:00",
        )

    async def get_kline(self, symbol, period="daily", limit=30) -> list[KlineBar]:
        return [
            KlineBar(date="2026-05-15", open=1780.0,
                     high=1810.0, low=1775.0, close=1800.0, volume=5_000_000)
        ]

    async def get_fundamental(self, symbol) -> FundamentalData:
        return FundamentalData(
            symbol=symbol,
            pe_ratio=28.5,
            pb_ratio=9.2,
            market_cap=22600.0,
            revenue_growth=18.3,
            profit_growth=15.7,
        )


# ── 测试：抽象类无法直接实例化 ────────────────────────────────────────
def test_cannot_instantiate_abstract_class():
    with pytest.raises(TypeError):
        BaseDataSource()


# ── 测试：未完整实现接口时报错 ────────────────────────────────────────
def test_incomplete_implementation_raises():
    class IncompleteSource(BaseDataSource):
        async def get_realtime_quote(self, symbol): ...
        # 故意缺少 get_kline 和 get_fundamental

    with pytest.raises(TypeError):
        IncompleteSource()


# ── 测试：Mock 返回数据结构正确 ───────────────────────────────────────
@pytest.mark.asyncio
async def test_mock_quote_fields():
    src = MockDataSource()
    quote = await src.get_realtime_quote("600519")
    assert quote.symbol == "600519"
    assert quote.price > 0
    assert isinstance(quote.change_pct, float)


@pytest.mark.asyncio
async def test_mock_kline_returns_list():
    src = MockDataSource()
    bars = await src.get_kline("600519", period="daily", limit=30)
    assert isinstance(bars, list)
    assert len(bars) > 0
    assert isinstance(bars[0], KlineBar)


@pytest.mark.asyncio
async def test_mock_fundamental_fields():
    src = MockDataSource()
    data = await src.get_fundamental("600519")
    assert data.pe_ratio > 0
    assert data.market_cap > 0