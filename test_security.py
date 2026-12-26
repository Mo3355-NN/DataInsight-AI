import sys
import pandas as pd

from unittest.mock import patch

from ai.instruction_parser import validate_analysis_instruction
from ai.instruction_executor import execute_analysis_instruction
from ai.llm_parser import parse_with_deepseek


df = pd.DataFrame({
    "Country": ["France", "Germany", "Spain"],
    "Sales": [100, 200, 300],
    "Quantity": [10, 20, 30]
})

base_instruction = {
    "action": "group_analysis",
    "group_column": "Country",
    "value_column": "Sales",
    "aggregation": "sum",
    "count_column": None,
    "count_mode": None,
    "top_n": 10,
    "sort_order": "desc"
}

test_cases = [
    ("非法分组字段", {"group_column": "不存在的字段"}),
    ("非法统计字段", {"value_column": "不存在的字段"}),
    ("非法统计方法", {"aggregation": "median"}),
    ("非法排序方向", {"sort_order": "random"}),
    ("非法 TOP N", {"top_n": -1}),
    ("非法操作类型", {"action": "delete_data"}),
]

print("开始安全边界测试...\n")

# 测试缺少必要字段
print("\n开始指令结构安全测试...\n")

incomplete_instruction = base_instruction.copy()
del incomplete_instruction["aggregation"]

try:
    validate_analysis_instruction(
        incomplete_instruction,
        df
    )

    print("失败：缺少必要字段的指令通过了校验！")
    sys.exit(1)

except ValueError as exc:
    print("通过：缺少必要字段的指令已被拦截")
    print(f"      原因：{exc}")


# 测试合法指令
try:
    assert validate_analysis_instruction(base_instruction, df) is True
    print("通过：合法指令可以通过校验")
except Exception as exc:
    print(f"失败：合法指令未通过校验，原因：{exc}")
    sys.exit(1)

# 收集测试失败项
failed_cases = []

for test_name, changes in test_cases:
    instruction = base_instruction.copy()
    instruction.update(changes)

    try:
        validate_analysis_instruction(instruction, df)
        print(f"失败：{test_name} 没有被拦截！")
        failed_cases.append(test_name)

    except ValueError as exc:
        print(f"通过：{test_name} 已被拦截")
        print(f"      原因：{exc}")

# 测试文本字段不能执行数值平均统计
print("\n开始字段类型安全测试...\n")

invalid_type_instruction = base_instruction.copy()
invalid_type_instruction["value_column"] = "Country"
invalid_type_instruction["aggregation"] = "mean"

try:
    execute_analysis_instruction(
        invalid_type_instruction,
        df
    )

    print("失败：文本字段通过了平均值统计！")
    sys.exit(1)

except (ValueError, TypeError) as exc:
    print("通过：文本字段的平均值统计被拒绝")
    print(f"      原因：{exc}")


# 汇总结果
print("\n安全边界测试结束。")

if failed_cases:
    print(f"测试失败：{len(failed_cases)} 项")
    print("未被拦截的项目：", failed_cases)
    sys.exit(1)

# 测试执行器是否会拦截非法指令
print("\n开始执行器安全测试...\n")

malicious_instruction = base_instruction.copy()
malicious_instruction["group_column"] = "不存在的字段"

try:
    execute_analysis_instruction(
        malicious_instruction,
        df
    )

    print("失败：执行器没有拦截非法指令！")
    sys.exit(1)

except ValueError as exc:
    print("通过：执行器成功拦截非法指令")
    print(f"      原因：{exc}")

# 模拟 DeepSeek 返回合法 JSON，但字段非法
print("\n开始模型非法指令安全测试...\n")

invalid_model_instruction = base_instruction.copy()
invalid_model_instruction["group_column"] = "不存在的字段"

with patch(
    "__main__.parse_with_deepseek",
    return_value=invalid_model_instruction
) as mock_parser, patch(
    "__main__.execute_analysis_instruction"
) as mock_executor:

    try:
        # 模拟 main.py 中的解析步骤
        ai_instruction = parse_with_deepseek(
            "按国家统计销售额",
            df
        )

        # 模拟 main.py 中的安全校验步骤
        validate_analysis_instruction(
            ai_instruction,
            df
        )

        # 只有校验通过，才允许执行分析
        execute_analysis_instruction(
            ai_instruction,
            df
        )

    except ValueError as exc:
        print("通过：非法字段已被安全校验器拦截")
        print(f"      拦截原因：{exc}")

    else:
        print("失败：非法模型指令没有被拦截！")
        sys.exit(1)

    # 确认 Mock 解析器确实被调用
    mock_parser.assert_called_once()

    # 确认非法指令没有进入执行器
    mock_executor.assert_not_called()

print("通过：非法模型指令没有进入执行器")
print("全部测试通过！")
sys.exit(0)
