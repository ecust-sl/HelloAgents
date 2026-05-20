# scripts/test_pipeline.py
"""
验证完整 Agent 流程（mock 模式，无需任何 API key）
用法：
    cd stock-agent
    python scripts/test_pipeline.py
"""
import asyncio
import sys
import os

# os.environ["USE_MOCK_DATA"] = "true"
from dotenv import load_dotenv

# 加载 .env，不强制 mock
load_dotenv(os.path.join(os.path.dirname(__file__), "../.env"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../backend"))

from agent.graph import run_analysis


async def main():
    for symbol, market in [("600519", "A股")]:
        print(f"\n{'='*50}")
        print(f"  {market} 真实分析：{symbol}")
        print('='*50)
        result = await run_analysis(symbol, market)
        print(f"情感评分   : {result.get('sentiment_score')} ({result.get('sentiment_label')})")
        print(f"情感原因   : {result.get('sentiment_reason')}")
        print(f"技术面评分 : {result.get('technical_score')}")
        print(f"技术信号   : {result.get('technical_signals')}")
        print(f"基本面评分 : {result.get('fundamental_score')}")
        print(f"风险等级   : {result.get('risk_level')}")
        print(f"新闻数量   : {len(result.get('news_data') or [])}")
        print(f"\n{result.get('final_report')}")
        if result.get('error'):
            print(f"\n⚠️ 错误信息: {result.get('error')}")


if __name__ == "__main__":
    asyncio.run(main())