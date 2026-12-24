import pandas as pd

def analyze_data_quality(df):
    """
    分析数据质量，统计缺失值、重复值和数据完整率。
    """

    # 统计每列缺失值数量
    missing_values = df.isnull().sum()

    # 计算每列缺失值比例
    if len(df) > 0:
        missing_rate = (missing_values / len(df) * 100).round(2)
    else:
        missing_rate = missing_values.astype(float)

    # 筛选出存在缺失值的字段
    missing_data = missing_values[missing_values > 0]

    # 统计重复行数量
    duplicate_count = df.duplicated().sum()

    # 统计存在缺失值的字段数量
    missing_column_count = (missing_values > 0).sum()

    # 计算数据完整率
    total_cells = df.size

    if total_cells > 0:
        completeness_rate = round(
            (df.notnull().sum().sum() / total_cells) * 100, 2
        )
    else:
        completeness_rate = 0.0

    # 根据数据完整率判断等级
    if completeness_rate >= 99:
        quality_level = "优秀"
    elif completeness_rate >= 95:
        quality_level = "良好"
    elif completeness_rate >= 90:
        quality_level = "一般"
    else:
        quality_level = "较差"

    # 整理数据质量信息
    data_info = pd.DataFrame({
        "字段名称": df.columns,
        "数据类型": df.dtypes.astype(str).values,
        "缺失值数量": missing_values.values,
        "缺失值比例(%)": missing_rate.values
    })

    # 返回分析结果
    return (
        data_info,
        duplicate_count,
        missing_column_count,
        missing_data,
        completeness_rate,
        quality_level
    )