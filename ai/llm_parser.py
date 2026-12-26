import os
import json
import pandas as pd

from dotenv import load_dotenv
from openai import OpenAI


def parse_with_deepseek(user_input, df, api_key_override=None):
    """
    使用 DeepSeek API 理解用户的数据分析需求，
    并根据当前 DataFrame 的字段结构生成分析指令。

    注意：只向 API 发送字段名称和数据类型，
    不发送原始数据行。页面会话传入的 api_key_override
    优先于 .env 中的 API Key。
    """

    # 1. 检查用户输入
    if not isinstance(user_input, str) or not user_input.strip():
        raise ValueError("请输入有效的分析需求！")

    # 2. 检查数据
    if not isinstance(df, pd.DataFrame):
        raise TypeError("输入的数据必须是 Pandas DataFrame！")

    if df.empty:
        raise ValueError("当前数据为空，无法进行分析！")

    # 3. 读取 .env 配置（页面会话输入的 Key 优先）
    load_dotenv()

    session_api_key = (
        api_key_override.strip()
        if isinstance(api_key_override, str)
        else ""
    )
    api_key = session_api_key or os.getenv("DEEPSEEK_API_KEY")
    base_url = os.getenv("DEEPSEEK_BASE_URL")
    model = os.getenv("DEEPSEEK_MODEL")

    if not api_key:
        raise ValueError(
            "未读取到 DeepSeek API Key，请检查 .env 文件或当前会话配置！"
        )

    if not base_url or not model:
        raise ValueError("API 地址或模型名称配置不完整！")

    # 4. 获取数据字段结构
    # 这里只读取字段名称和数据类型，不读取实际数据行
    data_schema = [
        {
            "column": str(column),
            "dtype": str(df[column].dtype)
        }
        for column in df.columns
    ]

    # 5. 构建 DeepSeek 客户端
    client = OpenAI(
        api_key=api_key,
        base_url=base_url,
        timeout=30.0
    )

    # 6. 设计系统提示词
    system_prompt = """
你是一个智能数据分析指令解析器。

你的任务是理解用户的自然语言分析需求，
并根据提供的数据字段结构，将需求转换为 JSON 格式的分析指令。

必须遵守以下规则：

1. 只能使用数据结构中真实存在的字段名称。
2. 不允许编造字段名称。
3. 不允许生成 Python 代码、SQL 或其他可执行代码。
4. 不允许直接计算数据。
5. 统计方法只能使用：
   sum、mean、count、max、min。
6. 排序方式只能使用：
   asc 或 desc。
7. top_n 必须是正整数，默认值为 10。
8. 普通统计时，count_column 和 count_mode 必须为 null。
9. 按行计数时：
   aggregation 为 count，
   value_column 为 null，
   count_column 为 null，
   count_mode 为 rows。
10. 按字段去重计数时：
    aggregation 为 count，
    value_column 为 null，
    count_column 为实际存在的字段名称，
    count_mode 为 nunique。
11. 如果用户的计数需求不明确，
    count_mode 和 count_column 都设置为 null。
12. 如果无法理解用户需求，
    不要猜测，返回无法识别的结果。

必须输出合法 JSON，不要输出 Markdown 或额外解释。

JSON 格式示例：

{
    "action": "group_analysis",
    "group_column": "species",
    "value_column": "petal_length",
    "aggregation": "mean",
    "count_column": null,
    "count_mode": null,
    "top_n": 10,
    "sort_order": "desc"
}
"""

    # 7. 构建用户提示词
    user_prompt = f"""
当前数据集的字段结构如下：

{json.dumps(data_schema, ensure_ascii=False)}

用户的分析需求是：

{user_input}

请根据上述字段结构解析用户需求，并返回 JSON。
"""

    # 8. 调用 DeepSeek API
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0,
            max_tokens=500
        )

        # 9. 获取模型返回内容
        content = response.choices[0].message.content

        if not content or not content.strip():
            raise ValueError("DeepSeek 返回了空内容！")

        # 10. 将 JSON 转换为 Python 字典
        instruction = json.loads(content)

        if not isinstance(instruction, dict):
            raise ValueError("模型返回的指令格式不正确！")

        return instruction

    except json.JSONDecodeError as e:
        raise ValueError(
            "DeepSeek 返回的 JSON 格式无法解析！"
        ) from e

    except ValueError:
        raise

    except Exception as e:
        raise RuntimeError(
            f"DeepSeek API 调用失败：{type(e).__name__}"
        ) from e
