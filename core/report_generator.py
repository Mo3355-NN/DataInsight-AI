import pandas as pd

def generate_analysis_report(
    result,
    group_column,
    value_column,
    aggregation
):
    """
    根据分组统计结果，自动生成文字分析报告。
    """

    # 检查统计结果是否为空
    if result.empty:
        return "暂无统计数据，无法生成分析报告。"

    # 找出最高统计值
    highest_value = result[value_column].max()

    # 找出所有最高统计值对应的分组
    highest_rows = result.loc[
        result[value_column] == highest_value
    ]

    # 保留第一条最高记录，兼容后续原有计算
    highest_row = highest_rows.iloc[0]

    # 提取所有最高分组名称
    highest_group_names = "、".join(
        highest_rows[group_column].astype(str).tolist()
    )

    # 找出最低统计值
    lowest_value = result[value_column].min()

    # 找出所有最低统计值对应的分组
    lowest_rows = result.loc[
        result[value_column] == lowest_value
    ]

    # 保留第一条最低记录，兼容后续原有计算
    lowest_row = lowest_rows.iloc[0]

    # 提取所有最低分组名称
    lowest_group_names = "、".join(
        lowest_rows[group_column].astype(str).tolist()
    )

    # 统计分组数量
    group_count = len(result)

    # 计算TOP 5之外的其他分组数量
    other_group_count = max(group_count - 5, 0)

    # 计算各分组统计值的平均水平
    average_value = result[value_column].mean()

    # 计算最高分组与最低分组的差值
    value_difference = (
        highest_row[value_column]
        - lowest_row[value_column]
    )

    # 按统计值降序排列；统计值相同时，按分组字段升序排列
    top_5 = result.sort_values(
        by=[value_column, group_column],
        ascending=[False, True]
    ).head(5)

    # 计算全部分组统计值之和
    total_value = result[value_column].sum()

    # 判断占比是否可以计算
    if (result[value_column] < 0).any():
        percentage_message = "存在负数，无法计算有效占比。\n"

    elif total_value == 0:
        percentage_message = "统计值总和为0，无法计算占比。\n"

    else:
        percentage_message = ""

    # 初始化TOP 5排名报告
    ranking_report = percentage_message

    # 始终生成TOP 5排名
    for index, row in enumerate(
        top_5.itertuples(index=False, name=None),
        start=1
    ):
        group_index = result.columns.get_loc(group_column)
        value_index = result.columns.get_loc(value_column)

        group_name = row[group_index]
        group_value = row[value_index]

        # 占比可以计算时，显示占比
        if percentage_message == "":
            percentage = group_value / total_value * 100

            ranking_report += (
                f"    第{index}名：{group_name}，"
                f"统计值：{group_value:.2f}，"
                f"占比：{percentage:.2f}%\n"
            )

        # 占比不能计算时，只显示排名和统计值
        else:
            ranking_report += (
                f"    第{index}名：{group_name}，"
                f"统计值：{group_value:.2f}\n"
            )

    # 生成报告
    report = f"""
    数据分析报告

    一、基本信息
    分组字段：{group_column}
    统计字段：{value_column}
    统计方法：{aggregation}
    分组数量：{group_count}
    TOP 5之外的其他分组数量：{other_group_count}

    二、统计结果
    最高分组：{highest_group_names}（统计值：{highest_value:.2f}）

    最低分组：{lowest_group_names}（统计值：{lowest_value:.2f}）

    最高与最低统计值差值：{value_difference:.2f}

    各分组统计值平均水平：{average_value:.2f}

    三、TOP 5 分组排名
{ranking_report}
    """

    return report
