import re


def parse_analysis_instruction(user_input, available_columns=None):
    """
    解析用户的自然语言分析需求。

    第一版先使用规则解析，
    暂时不连接大模型 API。
    """

    # 检查用户输入是否为空
    if not isinstance(user_input, str) or not user_input.strip():
        raise ValueError("请输入有效的分析需求！")

    # 去除输入内容前后的空格
    user_input = user_input.strip()

    # 定义字段关键词映射
    group_keywords = {
        "国家": "Country",
        "商品": "Description",
        "产品": "Description",
        "客户": "CustomerID"
    }

    value_keywords = {
        "销售额": "Sales",
        "销售金额": "Sales",
        "数量": "Quantity",
        "单价": "UnitPrice"
    }

    # 定义统计方法关键词映射
    aggregation_keywords = {
        "sum": ["总和", "总计", "合计"],
        "mean": ["平均值", "平均"],
        "count": ["计数", "次数", "记录数", "条数"],
        "max": ["最大值", "最高值"],
        "min": ["最小值", "最低值"]
    }

    # 默认统计方法为 sum
    aggregation = "sum"

    count_column = None
    count_mode = None

    count_keywords = {
        "订单次数": "InvoiceNo",
        "客户人数": "CustomerID",
        "商品记录数": None
    }

    ambiguous_count_keywords = [
        "次数",
        "计数"
    ]

    for keyword, column in count_keywords.items():
        if keyword in user_input:
            count_column = column
            aggregation = "count"

            if column is None:
                count_mode = "rows"
            else:
                count_mode = "nunique"

            break

    if (
        count_column is None
        and count_mode is None
        and any(
            keyword in user_input
            for keyword in ambiguous_count_keywords
        )
    ):
        aggregation = "count"

    # 优先识别统计方法
    for method, keywords in aggregation_keywords.items():
        if any(keyword in user_input for keyword in keywords):
            aggregation = method
            break

    # 初始化分组字段和统计字段
    group_column = None
    value_column = None

    # 识别分组字段
    for keyword, column in group_keywords.items():
        if keyword in user_input:
            group_column = column
            break

    # 识别统计字段
    for keyword, column in value_keywords.items():
        if keyword in user_input:
            value_column = column
            break

    # 如果字段仍未识别，尝试匹配当前数据中的真实列名
    if available_columns:
        matched_columns = []

        for column in available_columns:
            column_name = str(column)
            pattern = re.compile(
                rf"(?<![A-Za-z0-9_]){re.escape(column_name)}(?![A-Za-z0-9_])",
                re.IGNORECASE
            )
            match = pattern.search(user_input)

            if match:
                matched_columns.append((match.start(), column_name))

        matched_columns.sort(key=lambda item: item[0])

        # 识别分组字段
        if group_column is None:
            for _, column_name in matched_columns:
                if column_name not in (value_column, count_column):
                    group_column = column_name
                    break

        # 普通统计才需要识别统计字段
        if aggregation != "count" and value_column is None:
            for _, column_name in matched_columns:
                if column_name != group_column:
                    value_column = column_name
                    break

    # 默认返回前10名
    top_n = 10

    # 识别用户指定的排名数量
    top_n_match = re.search(
        r"(?:前|取前|TOP\s*)(\d+)\s*(?:名|个|条)?",
        user_input,
        re.IGNORECASE
    )

    if top_n_match:
        top_n = int(top_n_match.group(1))

    # 默认使用降序排列
    sort_order = "desc"

    # 识别用户指定的排序方向
    if "升序" in user_input:
        sort_order = "asc"
    elif "降序" in user_input:
        sort_order = "desc"

    # 返回结构化分析指令
    instruction = {
        "action": "group_analysis",
        "group_column": group_column,
        "value_column": value_column,
        "aggregation": aggregation,
        "count_column": count_column,
        "count_mode": count_mode,
        "top_n": top_n,
        "sort_order": sort_order
    }

    return instruction


def validate_analysis_instruction(instruction, df):
    """
    校验结构化分析指令是否合法。
    """

    # 检查指令是否为字典
    if not isinstance(instruction, dict):
        raise ValueError("分析指令必须是字典！")

    # 检查操作类型
    if instruction.get("action") != "group_analysis":
        raise ValueError("暂不支持该分析操作！")

    # 检查必要字段是否存在
    required_fields = [
        "group_column",
        "value_column",
        "aggregation",
        "count_column",
        "count_mode",
        "top_n",
        "sort_order"
    ]

    for field in required_fields:
        if field not in instruction:
            raise ValueError(f"缺少必要指令字段：{field}")

    # 检查分组字段是否为空
    group_column = instruction["group_column"]
    if not isinstance(group_column, str) or not group_column.strip():
        raise ValueError("未能识别分组字段，请重新描述分析需求！")

    # 检查分组字段是否存在
    if group_column not in df.columns:
        raise ValueError(f"分组字段不存在：{group_column}")

    # 检查统计方法
    allowed_aggregations = ["sum", "mean", "count", "max", "min"]
    aggregation = instruction["aggregation"]

    if aggregation not in allowed_aggregations:
        raise ValueError("不支持该统计方法！")

    # 获取计数对象和计数模式
    count_column = instruction["count_column"]
    count_mode = instruction["count_mode"]

    if aggregation == "count":

        # count 不使用普通统计字段
        if instruction["value_column"] is not None:
            raise ValueError("计数统计不需要填写普通统计字段！")

        # 检查计数模式
        if count_mode not in [None, "rows", "nunique"]:
            raise ValueError("不支持该计数模式！")

        # 行数统计
        if count_mode == "rows":
            if count_column is not None:
                raise ValueError("行数统计不需要指定计数字段！")

        # 字段去重计数
        elif count_mode == "nunique":
            if not isinstance(count_column, str) or not count_column.strip():
                raise ValueError("去重计数必须指定计数字段！")

            if count_column not in df.columns:
                raise ValueError(f"计数字段不存在：{count_column}")

        # 模糊计数，等待用户选择
        else:
            if count_column is not None:
                raise ValueError("未确定计数模式时不能指定计数字段！")

    else:
        # 普通统计不能携带计数对象
        if count_column is not None or count_mode is not None:
            raise ValueError("普通统计不能指定计数对象！")

        # 检查普通统计字段
        value_column = instruction["value_column"]

        if not isinstance(value_column, str) or not value_column.strip():
            raise ValueError("未能识别统计字段，请重新描述分析需求！")

        if value_column not in df.columns:
            raise ValueError(f"统计字段不存在：{value_column}")

    # 检查 TOP N
    top_n = instruction["top_n"]
    if isinstance(top_n, bool) or not isinstance(top_n, int) or top_n <= 0:
        raise ValueError("TOP N 必须是正整数！")

    # 检查排序方向
    if instruction["sort_order"] not in ["asc", "desc"]:
        raise ValueError("排序方向只支持 asc 或 desc！")

    # 所有检查通过
    return True
