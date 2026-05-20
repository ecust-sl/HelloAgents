# scripts/test_data_source.py
"""
独立验证 AKShare 数据拉取，不依赖任何其他模块。
用法：
    cd stock-agent
    python scripts/test_data_source.py --symbol 600519
"""

import os
# 清除代理，避免影响 AKShare 访问国内数据源
os.environ.pop("HTTP_PROXY", None)
os.environ.pop("HTTPS_PROXY", None)
os.environ.pop("http_proxy", None)
os.environ.pop("https_proxy", None)


import asyncio
import argparse
import sys
import os
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "../.env"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../backend"))

from data.sources.akshare_adapter import AKShareAdapter


async def test_tushare(symbol: str):
    token = os.getenv("TUSHARE_TOKEN", "")
    if not token:
        print("⚠️  未设置 TUSHARE_TOKEN，跳过 Tushare 测试")
        return

    from data.sources.tushare_adapter import TushareAdapter
    adapter = TushareAdapter(token=token)

    print(f"\n── Tushare 实时行情 [{symbol}] ──")
    try:
        quote = await adapter.get_realtime_quote(symbol)
        print(f"  价格：{quote.price}  涨跌幅：{quote.change_pct}%")
    except Exception as e:
        print(f"  失败：{e}")

    print(f"\n── Tushare K线（最近5日）[{symbol}] ──")
    try:
        bars = await adapter.get_kline(symbol, limit=5)
        for bar in bars:
            print(f"  {bar.date}  收:{bar.close}")
    except Exception as e:
        print(f"  失败：{e}")

    print(f"\n── Tushare 基本面 [{symbol}] ──")
    try:
        fund = await adapter.get_fundamental(symbol)
        print(f"  PE：{fund.pe_ratio}  PB：{fund.pb_ratio}  市值：{fund.market_cap:.0f} 亿")
    except Exception as e:
        print(f"  失败：{e}")


async def main(symbol: str):
    adapter = AKShareAdapter()

    print(f"\n── 实时行情 [{symbol}] ──")
    quote = await adapter.get_realtime_quote(symbol)
    print(f"  价格：{quote.price}  涨跌幅：{quote.change_pct}%  时间：{quote.timestamp}")

    print(f"\n── K 线（最近 5 日）[{symbol}] ──")
    bars = await adapter.get_kline(symbol, period="daily", limit=5)
    for bar in bars:
        print(f"  {bar.date}  开:{bar.open}  收:{bar.close}  量:{bar.volume}")

    print(f"\n── 基本面 [{symbol}] ──")
    fund = await adapter.get_fundamental(symbol)
    print(f"  PE：{fund.pe_ratio}  PB：{fund.pb_ratio}  市值：{fund.market_cap:.0f} 亿")


if __name__ == "__main__":
    # parser = argparse.ArgumentParser()
    # parser.add_argument("--symbol", default="600519", help="A 股代码，默认贵州茅台")
    # args = parser.parse_args()
    # asyncio.run(main(args.symbol))
    parser = argparse.ArgumentParser()
    parser.add_argument("--symbol", default="600519")
    args = parser.parse_args()
    asyncio.run(test_tushare(args.symbol))