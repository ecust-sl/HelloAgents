# backend/tests/unit/test_sentiment.py
import pytest
from unittest.mock import patch, MagicMock

from agent.nodes.sentiment import sentiment_node, _parse_sentiment_response
from agent.state import make_initial_state


# ── 测试：JSON 解析容错 ───────────────────────────────────────────────
def test_parse_valid_json():
    content = '{"score": 0.7, "label": "positive", "reason": "利好", "key_factors": ["A", "B"]}'
    result = _parse_sentiment_response(content)
    assert result["score"] == 0.7
    assert result["label"] == "positive"


def test_parse_markdown_wrapped_json():
    content = '```json\n{"score": -0.3, "label": "negative", "reason": "利空", "key_factors": []}\n```'
    result = _parse_sentiment_response(content)
    assert result["score"] == -0.3


def test_parse_invalid_json_returns_neutral():
    result = _parse_sentiment_response("无法解析的内容")
    assert result["score"] == 0.0
    assert result["label"] == "neutral"


# ── 测试：mock 模式 ───────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_sentiment_node_mock_mode():
    with patch("agent.nodes.sentiment.settings") as mock_cfg:
        mock_cfg.use_mock_data = True
        state = make_initial_state("600519", "A股")
        result = await sentiment_node(state)

    assert result["sentiment_score"] == 0.65
    assert result["sentiment_label"] == "positive"
    assert isinstance(result["sentiment_factors"], list)


# ── 测试：无新闻数据时返回中性 ────────────────────────────────────────
@pytest.mark.asyncio
async def test_sentiment_node_no_news():
    with patch("agent.nodes.sentiment.settings") as mock_cfg:
        mock_cfg.use_mock_data = False
        state = {**make_initial_state("600519", "A股"), "news_data": []}
        result = await sentiment_node(state)

    assert result["sentiment_score"] == 0.0
    assert result["sentiment_label"] == "neutral"


# ── 测试：Qwen 返回正常结果 ───────────────────────────────────────────
@pytest.mark.asyncio
async def test_sentiment_node_qwen_success():
    mock_response = MagicMock()
    mock_response.choices[0].message.content = (
        '{"score": 0.8, "label": "positive", '
        '"reason": "业绩超预期", "key_factors": ["营收增长", "利润提升"]}'
    )

    with patch("agent.nodes.sentiment.settings") as mock_cfg, \
         patch("agent.nodes.sentiment.OpenAI") as mock_openai:

        mock_cfg.use_mock_data = False
        mock_cfg.modelscope_api_key = "test-key"
        mock_cfg.modelscope_base_url = "https://test.api.com/v1"
        mock_cfg.qwen_model = "Qwen/Qwen2.5-72B-Instruct"

        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai.return_value = mock_client

        state = {
            **make_initial_state("600519", "A股"),
            "news_data": [{"title": "茅台季报超预期", "content": "净利润同比增长20%"}],
        }
        result = await sentiment_node(state)

    assert result["sentiment_score"] == 0.8
    assert result["sentiment_label"] == "positive"
    assert "营收增长" in result["sentiment_factors"]