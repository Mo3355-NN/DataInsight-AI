import pandas as pd

from ai.llm_parser import parse_with_deepseek
from ai.instruction_parser import validate_analysis_instruction
from ai.instruction_executor import execute_analysis_instruction


# 1. 构造一份模拟企鹅数据
# 这里只使用少量测试数据，不需要下载完整数据集

df = pd.DataFrame({
    "species": [
        "Adelie",
        "Adelie",
        "Chinstrap",
        "Chinstrap",
        "Gentoo",
        "Gentoo"
    ],
    "bill_length_mm": [
        38.0,
        40.0,
        48.0,
        50.0,
        46.0,
        48.0
    ],
    "bill_depth_mm": [
        18.0,
        19.0,
        18.5,
        19.0,
        15.0,
        14.5
    ]
})


# 2. 设置用户的自然语言分析需求

user_input = "按物种统计喙长平均值，取前10名，降序排列"


print("========== DataInsight AI 完整链路测试 ==========")

try:

    # 第一步：DeepSeek 自然语言解析

    print("\n第一步：调用 DeepSeek 解析需求...")

    instruction = parse_with_deepseek(user_input, df)

    print("DeepSeek 返回的指令：")
    print(instruction)


    # 第二步：安全校验

    print("\n第二步：执行安全校验...")

    validate_analysis_instruction(instruction, df)

    print("安全校验通过！")


    # 第三步：执行 Pandas 分析

    print("\n第三步：执行 Pandas 数据分析...")

    result = execute_analysis_instruction(instruction, df)

    print("分析执行成功！")


    # 第四步：展示最终结果

    print("\n第四步：最终统计结果")

    print(result)

    print("\n========== 测试完成 ==========")


except Exception as e:

    print("\n========== 测试失败 ==========")

    print(type(e).__name__, str(e))
