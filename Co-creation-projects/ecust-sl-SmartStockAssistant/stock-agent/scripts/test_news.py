# scripts/test_news.py
import requests
import json
import sys
import asyncio,os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../backend"))
from data.sources.news_adapter import fetch_stock_news, fetch_market_news


headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": "https://www.eastmoney.com/",
}

# 东方财富个股新闻接口（用股票代码直接查）
url = "https://np-anotice-stock.eastmoney.com/api/security/ann"
params = {
    "sr": -1,
    "page_size": 5,
    "page_index": 1,
    "ann_type": "A",
    "client_source": "web",
    "stock_list": "600519",
}

print("── 测试东方财富公告接口 ──")
try:
    resp = requests.get(url, params=params, headers=headers, timeout=10)
    print(f"状态码: {resp.status_code}")
    print(f"返回内容:\n{resp.text[:600]}")
except Exception as e:
    print(f"请求失败: {e}")

print()

# 新浪财经个股新闻
url2 = "https://zhibo.sina.com.cn/api/zhibo/feed"
params2 = {
    "page": 1,
    "page_size": 5,
    "zhibo_id": "152",
    "tag_id": 0,
    "dire": "f",
    "dpc": 1,
    "type": 0,
    "search_key": "600519",
}

print("── 测试新浪财经新闻接口 ──")
try:
    resp2 = requests.get(url2, params=params2, headers={
        **headers, "Referer": "https://finance.sina.com.cn/"
    }, timeout=10)
    print(f"状态码: {resp2.status_code}")
    print(f"返回内容:\n{resp2.text[:600]}")
except Exception as e:
    print(f"请求失败: {e}")

    
async def main():
    print("── 个股新闻 [600519] ──")
    news = await fetch_stock_news("600519", limit=5)
    for n in news:
        print(f"  [{n['source']}] {n['title'][:40]} | {n['time']}")

    print("\n── 市场快讯 ──")
    market = await fetch_market_news(limit=3)
    for n in market:
        print(f"  {n['title'][:40]} | {n['time']}")

asyncio.run(main())