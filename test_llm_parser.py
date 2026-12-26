import pandas as pd

from ai.llm_parser import parse_with_deepseek


# 构造 Palmer Penguins 数据集的字段结构
# 不传入真实数据行，只模拟字段名称和数据类型
penguins_schema = pd.DataFrame({
    "species": pd.Series([None], dtype="object"),
    "bill_length_mm": pd.Series([None], dtype="float64"),
    "bill_depth_mm": pd.Series([None], dtype="float64"),
    "flipper_length_mm": pd.Series([None], dtype="float64"),
    "body_mass_g": pd.Series([None], dtype="float64"),
    "island": pd.Series([None], dtype="object")
})


# 用户的自然语言分析需求
user_input = "按物种统计喙长平均值，取前10名，降序排列"


print("正在测试 DeepSeek 企鹅数据集字段识别...")
print("测试需求：", user_input)

try:
    result = parse_with_deepseek(user_input, penguins_schema)

    print("\nDeepSeek 返回的分析指令：")
    print(result)

    print("\n字段识别结果：")
    print("分组字段：", result.get("group_column"))
    print("统计字段：", result.get("value_column"))
    print("统计方法：", result.get("aggregation"))

except Exception as e:
    print("\n测试失败：")
    print(type(e).__name__, str(e))
