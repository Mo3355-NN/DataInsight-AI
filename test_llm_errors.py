import os
from types import SimpleNamespace
from unittest.mock import patch

import pandas as pd

from ai.llm_parser import parse_with_deepseek


# 构造测试数据
df = pd.DataFrame({
    "Country": ["France", "Germany"],
    "Sales": [100, 200]
})


# 模拟 API 返回内容
def create_mock_response(content):
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content=content)
            )
        ]
    )


# 四种异常测试
test_cases = [
    ("模型返回空内容", "", ValueError),
    ("模型返回非法 JSON", "这不是 JSON", ValueError),
    ("模型返回 JSON 数组", '["Country", "Sales"]', ValueError),
    ("API 请求异常", RuntimeError("模拟网络异常"), RuntimeError),
]


print("开始 DeepSeek API 异常测试...\n")

failed_cases = []

for test_name, mock_result, expected_error in test_cases:

    with patch.dict(os.environ, {
        "DEEPSEEK_API_KEY": "fake_test_key",
        "DEEPSEEK_BASE_URL": "https://api.deepseek.com",
        "DEEPSEEK_MODEL": "deepseek-flash"
    }), patch("ai.llm_parser.load_dotenv"), \
         patch("ai.llm_parser.OpenAI") as mock_openai:

        mock_client = mock_openai.return_value

        if isinstance(mock_result, Exception):
            mock_client.chat.completions.create.side_effect = mock_result
        else:
            mock_client.chat.completions.create.return_value = (
                create_mock_response(mock_result)
            )

        try:
            parse_with_deepseek(
                "按国家统计销售额",
                df
            )

            print(f"失败：{test_name} 没有触发异常！")
            failed_cases.append(test_name)

        except expected_error as exc:
            print(f"通过：{test_name}")
            print(f"      异常类型：{type(exc).__name__}")

        except Exception as exc:
            print(f"失败：{test_name} 异常类型不符合预期")
            print(f"      实际异常：{type(exc).__name__}")
            failed_cases.append(test_name)


print("\n测试结束。")

if failed_cases:
    print("失败项目：", failed_cases)
    raise SystemExit(1)

print("全部异常测试通过！")
raise SystemExit(0)
