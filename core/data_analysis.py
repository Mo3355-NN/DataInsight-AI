import pandas as pd

def analyze_group_data(
    df,
    group_column,
    value_column,
    aggregation="sum"
):
    """
    按指定字段分组，并对数值字段进行统计。
    """

    # 检查分组字段是否存在
    if group_column not in df.columns:
        raise ValueError(f"分组字段不存在：{group_column}")

    # 检查统计字段是否存在
    if value_column not in df.columns:
        raise ValueError(f"统计字段不存在：{value_column}")

    # 检查统计字段是否为数值类型
    if not pd.api.types.is_numeric_dtype(df[value_column]):
        raise ValueError("统计字段必须是数值类型！")

    # 定义允许使用的统计方法
    aggregations = {
        "sum": "sum",
        "mean": "mean",
        "count": "count",
        "max": "max",
        "min": "min"
    }

    # 检查统计方法是否合法
    if aggregation not in aggregations:
        raise ValueError("不支持该统计方法！")

    # 执行分组统计
    result = (
        df.groupby(group_column, dropna=False)[value_column]
        .agg(aggregations[aggregation])
        .reset_index()
    )

    # 按统计值降序排列；统计值相同时，按分组字段升序排列
    result = result.sort_values(
        by=[value_column, group_column],
        ascending=[False, True]
    )

    return result