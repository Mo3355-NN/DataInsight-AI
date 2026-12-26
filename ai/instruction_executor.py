from ai.instruction_parser import validate_analysis_instruction
from core.data_analysis import analyze_group_data


def execute_analysis_instruction(instruction, df, apply_top_n=True):
    """
    执行经过校验的自然语言分析指令。

    参数：
        instruction：结构化分析指令
        df：用户上传的 DataFrame
        apply_top_n：是否按照 top_n 截取结果

    返回：
        分析结果
    """

    # 检查数据是否为空
    if df.empty:
        raise ValueError("当前数据为空，无法执行分析！")

    # 检查指令是否为字典
    if not isinstance(instruction, dict):
        raise ValueError("分析指令必须是字典！")

    # 校验结构化分析指令
    validate_analysis_instruction(instruction, df)

    # 获取统计方法
    aggregation = instruction["aggregation"]

    # 执行普通分组统计
    if aggregation != "count":
        result = analyze_group_data(
            df,
            instruction["group_column"],
            instruction["value_column"],
            aggregation
        )

        # 获取排序方向
        ascending = instruction["sort_order"] == "asc"

        # 按统计值排序；统计值相同时，按分组字段升序排列
        result = result.sort_values(
            by=[instruction["value_column"], instruction["group_column"]],
            ascending=[ascending, True]
        )

        # 根据用户指定的数量截取结果
        if apply_top_n:
            result = result.head(instruction["top_n"])

        return result

    # 执行计数统计
    if aggregation == "count":

        # 获取分组字段
        group_column = instruction["group_column"]

        # 获取计数模式
        count_mode = instruction["count_mode"]

        # 按行数统计
        if count_mode == "rows":
            result = (
                df.groupby(group_column, dropna=False)
                .size()
                .reset_index(name="Count")
            )

            # 获取排序方向
            ascending = instruction["sort_order"] == "asc"

            # 按计数结果排序；计数相同时，按分组字段升序排列
            result = result.sort_values(
                by=["Count", group_column],
                ascending=[ascending, True]
            )

            # 根据指定数量截取结果
            if apply_top_n:
                result = result.head(instruction["top_n"])

            return result

        # 按字段去重计数
        elif count_mode == "nunique":

            # 获取需要去重计数的字段
            count_column = instruction["count_column"]

            result = (
                df.groupby(group_column, dropna=False)[count_column]
                .nunique()
                .reset_index(name="Count")
            )

            # 获取排序方向
            ascending = instruction["sort_order"] == "asc"

            # 按计数结果排序；计数相同时，按分组字段升序排列
            result = result.sort_values(
                by=["Count", group_column],
                ascending=[ascending, True]
            )

            # 根据指定数量截取结果
            if apply_top_n:
                result = result.head(instruction["top_n"])

            return result

        # 模糊计数，要求用户补充选择
        else:
            raise ValueError(
                "请先选择计数方式：按行数统计或按字段去重计数！"
            )
