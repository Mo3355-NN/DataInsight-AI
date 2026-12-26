import os
from unittest.mock import patch

import pandas as pd

from ai.llm_parser import parse_with_deepseek

os.environ["DEEPSEEK_API_KEY"] = "env-test-key"
os.environ["DEEPSEEK_BASE_URL"] = "https://example.invalid"
os.environ["DEEPSEEK_MODEL"] = "test-model"

schema_df = pd.DataFrame({"Country": ["France"], "Sales": [100.0]})
fake_content = (
    '{"action":"group_analysis","group_column":"Country",'
    '"value_column":"Sales","aggregation":"sum",'
    '"count_column":null,"count_mode":null,'
    '"top_n":10,"sort_order":"desc"}'
)

captured_keys = []


class FakeMessage:
    content = fake_content


class FakeChoice:
    message = FakeMessage()


class FakeResponse:
    choices = [FakeChoice()]


class FakeCompletions:
    def create(self, **kwargs):
        return FakeResponse()


class FakeChat:
    completions = FakeCompletions()


class FakeOpenAI:
    def __init__(self, **kwargs):
        captured_keys.append(kwargs.get("api_key"))
        self.chat = FakeChat()


print("开始会话 API Key 测试...")

with patch("ai.llm_parser.OpenAI", FakeOpenAI):
    override_result = parse_with_deepseek(
        "按国家统计销售额总和",
        schema_df,
        api_key_override="session-test-key",
    )
    assert captured_keys[0] == "session-test-key"
    print("通过：页面会话 Key 优先于 .env")

    env_result = parse_with_deepseek(
        "按国家统计销售额总和",
        schema_df,
    )
    assert captured_keys[1] == "env-test-key"
    print("通过：未提供会话 Key 时回退到 .env")

assert isinstance(override_result, dict)
assert isinstance(env_result, dict)
print("通过：Mock OpenAI 客户端返回的指令字典解析正常")
print("全部会话 API Key 测试通过！")
