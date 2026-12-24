import pandas as pd

def filter_data(df, column, operator, value):
    """
    根据指定字段、运算符和值筛选数据。
    支持数值类型自动转换。
    """

    # 检查字段是否存在
    if column not in df.columns:
        raise ValueError(f"字段不存在：{column}")

    # 定义允许使用的运算符
    operators = {
        "==": lambda x, v: x == v,
        "!=": lambda x, v: x != v,
        ">": lambda x, v: x > v,
        ">=": lambda x, v: x >= v,
        "<": lambda x, v: x < v,
        "<=": lambda x, v: x <= v
    }

    # 检查运算符是否合法
    if operator not in operators:
        raise ValueError(f"不支持的运算符：{operator}")

    # 根据字段类型转换筛选值
    if pd.api.types.is_numeric_dtype(df[column]):
        try:
            value = float(value)
        except (ValueError, TypeError):
            raise ValueError("请输入有效的数字！")

    elif pd.api.types.is_datetime64_any_dtype(df[column]):
        try:
            value = pd.to_datetime(value)
        except (ValueError, TypeError):
            raise ValueError("请输入有效的日期！")

    elif pd.api.types.is_string_dtype(df[column]):
        value = str(value)

        if operator not in ["==", "!="]:
            raise ValueError("文本字段目前只支持等于和不等于！")

    # 执行筛选
    result = df[operators[operator](df[column], value)]

    return result


def filter_data_multi(df, conditions, logic="AND"):
    """
    根据多个条件进行数据筛选。
    支持 AND（并且）和 OR（或者）。
    """

    if logic not in ["AND", "OR"]:
        raise ValueError("筛选逻辑只支持 AND 和 OR！")

    # AND：所有条件都必须满足
    if logic == "AND":
        result = df.copy()

        for condition in conditions:
            result = filter_data(
                result,
                condition["column"],
                condition["operator"],
                condition["value"]
            )

        return result

    # OR：满足任意一个条件即可
    else:
        result = df.reset_index(drop=True)
        mask = [False] * len(result)

        for condition in conditions:
            filtered = filter_data(
                result,
                condition["column"],
                condition["operator"],
                condition["value"]
            )

            for index in filtered.index:
                mask[index] = True

        return df.iloc[mask]