# scripts/test_qwen_api.py
"""
独立验证 Qwen API 连通性，不依赖任何其他模块。
用法：
    cd stock-agent
    python scripts/test_qwen_api.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../backend"))

# 加载 .env 文件
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "../.env"))

def test_qwen_connection():
    from openai import OpenAI

    api_key = os.getenv("MODELSCOPE_API_KEY", "")
    if not api_key:
        print("⚠️  未设置 MODELSCOPE_API_KEY，跳过真实 API 验证")
        print("   请在 .env 文件中填写 API key 后重新运行")
        return

    client = OpenAI(
        api_key=api_key,
        base_url=os.getenv(
            "MODELSCOPE_BASE_URL",
            "https://api-inference.modelscope.cn/v1"
        ),
    )

    print("── 连接 Qwen API ──")
    try:
        response = client.chat.completions.create(
            model=os.getenv("QWEN_MODEL", "Qwen/Qwen2.5-72B-Instruct"),
            messages=[
                {
                    "role": "system",
                    "content": "你是一位专业的股票分析师。",
                },
                {
                    "role": "user",
                    "content": "用两句话简要分析：贵州茅台（600519）作为白酒龙头的核心投资逻辑是什么？",
                },
            ],
            temperature=0.3,
            max_tokens=300,
        )
        print("✅ Qwen API 连通成功！")
        print(f"\n模型回复：\n{response.choices[0].message.content}")
    except Exception as e:
        print(f"❌ Qwen API 连接失败：{e}")


if __name__ == "__main__":
    test_qwen_connection()