import pandas as pd
import plotly.express as px
from ai.instruction_parser import (
    parse_analysis_instruction,
    validate_analysis_instruction
)

from ai.instruction_executor import execute_analysis_instruction
import streamlit as st
from io import BytesIO

from core.data_filter import filter_data, filter_data_multi
from core.data_quality import analyze_data_quality
from core.data_analysis import analyze_group_data
from core.report_generator import generate_analysis_report


@st.cache_data(show_spinner="正在读取数据文件...")
def load_uploaded_data(file_bytes, file_name):
    if file_name.endswith(".csv"):
        return pd.read_csv(BytesIO(file_bytes))

    return pd.read_excel(BytesIO(file_bytes))


# 设置网页基本信息
st.set_page_config(
    page_title="DataInsight AI",
    page_icon="📊",
    layout="wide",
)

# 网页标题
st.title("📊 DataInsight AI")

# 文件上传区域
st.markdown("---")
st.header("📁 上传你的数据文件")

uploaded_file = st.file_uploader(
    "请选择 Excel 或 CSV 文件",
    type=["xlsx", "xls", "csv"],
    help="支持上传 Excel 和 CSV 格式的数据文件",
)

if uploaded_file is not None:
    st.success("文件上传成功！")
    st.write("文件名称：", uploaded_file.name)

    # 读取数据，并缓存解析结果，避免每次交互都重新读取 Excel
    df = load_uploaded_data(
        uploaded_file.getvalue(),
        uploaded_file.name
    )

    # 展示数据预览
    st.subheader("📋 数据预览")
    st.dataframe(df.head(10), alt="上传数据的前 10 行预览")

    # 展示数据基本信息
    st.subheader("📊 数据基本信息")
    st.write("数据行数：", df.shape[0])
    st.write("数据列数：", df.shape[1])

    # 数据筛选区域
    st.markdown("---")
    st.header("🔎 智能数据筛选")
    st.write("选择字段和筛选条件，对上传的数据进行筛选。")

    # 选择筛选字段
    column = st.selectbox("请选择需要筛选的字段", options=df.columns.tolist())

    # 选择筛选运算符
    operator = st.selectbox(
        "请选择筛选条件",
        options=["==", "!=", ">", ">=", "<", "<="],
    )

    # 输入筛选值
    value = st.text_input("请输入筛选值", placeholder="例如：500 或 France")

    # 执行筛选
    if st.button("开始筛选"):
        try:
            result = filter_data(df, column, operator, value)

            st.success(f"筛选完成！共找到 {len(result)} 条记录。")

            st.subheader("📋 筛选结果")
            st.dataframe(
                result,
                width="stretch",
                alt=f"单条件筛选结果，共 {len(result)} 条记录",
            )

            # 下载筛选结果
            csv = result.to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                label="📥 下载筛选结果（CSV）",
                data=csv,
                file_name="筛选结果.csv",
                mime="text/csv",
            )
        except (ValueError, TypeError) as e:
            st.error(f"筛选失败：{e}")

    # 多条件筛选区域
    st.markdown("---")
    st.subheader("🔎 多条件筛选")
    st.write("你可以设置多个筛选条件，并选择 AND 或 OR 逻辑。")

    # 初始化筛选条件数量
    if "condition_count" not in st.session_state:
        st.session_state.condition_count = 2

    # 添加和删除筛选条件
    col_add, col_delete = st.columns(2)

    with col_add:
        if st.button("➕ 添加一个筛选条件"):
            st.session_state.condition_count += 1

    with col_delete:
        if st.button("➖ 删除最后一个条件"):
            if st.session_state.condition_count > 1:
                st.session_state.condition_count -= 1
            else:
                st.warning("至少需要保留一个筛选条件！")

    # 选择多条件筛选逻辑
    logic = st.radio(
        "请选择筛选逻辑",
        options=["AND", "OR"],
        horizontal=True,
        help="AND：所有条件都满足；OR：满足任意一个条件即可。",
    )

    # 动态生成筛选条件
    conditions = []

    for i in range(st.session_state.condition_count):
        st.markdown(f"#### 条件 {i + 1}")

        col1, col2, col3 = st.columns(3)

        with col1:
            column = st.selectbox(
                "选择字段",
                options=df.columns.tolist(),
                key=f"column_{i}",
            )

        with col2:
            operator = st.selectbox(
                "选择运算符",
                options=["==", "!=", ">", ">=", "<", "<="],
                key=f"operator_{i}",
            )

        with col3:
            value = st.text_input(
                "输入筛选值",
                key=f"value_{i}",
            )

        conditions.append(
            {
                "column": column,
                "operator": operator,
                "value": value,
            }
        )

    # 执行多条件筛选
    if st.button("开始多条件筛选"):
        if any(condition["value"].strip() == "" for condition in conditions):
            st.warning("请填写所有筛选条件的值！")

        else:
            try:
                result_multi = filter_data_multi(df, conditions, logic)

                st.success(f"多条件筛选完成！共找到 {len(result_multi)} 条记录。")

                st.subheader("📋 多条件筛选结果")

                st.dataframe(
                    result_multi,
                    width="stretch",
                    alt=f"多条件筛选结果，共 {len(result_multi)} 条记录",
                )

                # 下载多条件筛选结果
                csv_multi = result_multi.to_csv(index=False).encode("utf-8-sig")

                st.download_button(
                    label="📥 下载多条件筛选结果（CSV）",
                    data=csv_multi,
                    file_name="多条件筛选结果.csv",
                    mime="text/csv",
                    key="download_multi"
                )

            except (ValueError, TypeError) as e:
                st.error(f"筛选失败：{e}")

    # 数据统计与分组分析区域
    st.markdown("---")
    st.header("📊 数据统计与分组分析")
    st.write("选择分组字段和统计字段，自动生成数据统计结果。")

    # 选择分组字段
    group_column = st.selectbox(
        "请选择分组字段",
        options=df.columns.tolist(),
        key="group_column"
    )

    # 选择需要统计的数值字段
    numeric_columns = df.select_dtypes(
        include="number"
    ).columns.tolist()

    # 提供按数量和单价派生的销售额字段供手动统计使用
    if "Sales" not in numeric_columns and {"Quantity", "UnitPrice"}.issubset(
        df.columns
    ):
        numeric_columns.append("Sales")

    if numeric_columns:
        value_column = st.selectbox(
            "请选择需要统计的数值字段",
            options=numeric_columns,
            key="value_column"
        )
    else:
        st.warning("当前数据没有数值类型字段，无法进行统计分析。")

    # 选择统计方法
    aggregation = st.selectbox(
        "请选择统计方法",
        options=["sum", "mean", "count", "max", "min"],
        format_func=lambda x: {
            "sum": "求和（SUM）",
            "mean": "平均值（MEAN）",
            "count": "计数（COUNT）",
            "max": "最大值（MAX）",
            "min": "最小值（MIN）"
        }[x],
        key="aggregation"
    )

    # AI 自然语言分析模块
    st.divider()

    st.header("🤖 AI 智能数据分析")

    st.write(
        "直接输入你想分析的内容，例如："
        "按国家统计销售额总和，取前10名，降序排列。"
    )

    ai_user_input = st.text_input(
        "请输入你的分析需求",
        placeholder="例如：按国家统计销售额总和，取前5名",
        key="ai_user_input"
    )

    ai_start = st.button(
        "🤖 开始 AI 分析",
        key="ai_start"
    )

    # 点击按钮后，执行 AI 自然语言分析
    if ai_start:
        if not ai_user_input.strip():
            st.warning("请先输入你的分析需求！")

        else:
            try:
                # AI 分析数据：按需派生销售额字段
                ai_df = df

                if "Sales" not in ai_df.columns and {
                    "Quantity",
                    "UnitPrice"
                }.issubset(ai_df.columns):
                    ai_df = ai_df.assign(
                        Sales=ai_df["Quantity"] * ai_df["UnitPrice"]
                    )

                # 第一步：解析自然语言
                ai_instruction = parse_analysis_instruction(
                    ai_user_input,
                    ai_df.columns.tolist()
                )

                # 展示解析结果
                st.subheader("AI 解析出的分析指令")
                st.json(ai_instruction)

                # 第二步：校验分析指令
                validate_analysis_instruction(
                    ai_instruction,
                    ai_df
                )

                # 第三步：执行数据分析
                ai_full_result = execute_analysis_instruction(
                    ai_instruction,
                    ai_df,
                    apply_top_n=False
                )

                # 获取用于展示的 TOP N 结果
                ai_result = ai_full_result.head(
                    ai_instruction["top_n"]
                )

                # 展示最终分析结果
                st.subheader("📊 AI 分析结果")

                st.write(
                    f"共展示 {len(ai_result)} 组统计结果；"
                    f"分析报告基于全部 {len(ai_full_result)} 组。"
                )

                st.dataframe(
                    ai_result,
                    width="stretch"
                )

                # AI 分析结果可视化
                st.subheader("📈 AI 分析结果可视化")

                # 自动识别统计结果字段
                if ai_instruction["aggregation"] == "count":
                    ai_value_column = "Count"
                else:
                    ai_value_column = ai_instruction["value_column"]

                # 获取分组字段
                ai_group_column = ai_instruction["group_column"]

                # 生成柱状图
                ai_fig = px.bar(
                    ai_result,
                    x=ai_group_column,
                    y=ai_value_column,
                    title=f"{ai_group_column} 分组分析结果",
                    labels={
                        ai_group_column: ai_group_column,
                        ai_value_column: ai_value_column
                    },
                    text=ai_value_column
                )

                # 展示图表
                st.plotly_chart(
                    ai_fig,
                    width="stretch"
                )

                # AI 分析结果 CSV 下载
                ai_csv = ai_result.to_csv(
                    index=False
                ).encode("utf-8-sig")

                st.download_button(
                    label="📥 下载 AI 分析结果（CSV）",
                    data=ai_csv,
                    file_name="AI分析结果.csv",
                    mime="text/csv",
                    key="download_ai_csv",
                    on_click="ignore"
                )

                # AI 分析结果 Excel 下载
                ai_excel_buffer = BytesIO()

                with pd.ExcelWriter(
                    ai_excel_buffer,
                    engine="openpyxl"
                ) as writer:
                    ai_result.to_excel(
                        writer,
                        index=False,
                        sheet_name="AI分析结果"
                    )

                ai_excel_data = ai_excel_buffer.getvalue()

                st.download_button(
                    label="📊 下载 AI 分析结果（Excel）",
                    data=ai_excel_data,
                    file_name="AI分析结果.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key="download_ai_excel",
                    on_click="ignore"
                )

                # 生成 AI 自动分析报告
                ai_report = generate_analysis_report(
                    ai_full_result,
                    ai_group_column,
                    ai_value_column,
                    ai_instruction["aggregation"]
                )

                # 展示 AI 分析报告
                st.subheader("📝 AI 自动分析报告")

                st.text(ai_report)

                # 下载 AI 分析报告
                st.download_button(
                    label="📥 下载 AI 分析报告（TXT）",
                    data=ai_report.encode("utf-8-sig"),
                    file_name="AI分析报告.txt",
                    mime="text/plain",
                    key="download_ai_report",
                    on_click="ignore"
                )

                st.success("🎉 AI 分析完成！")

            except (ValueError, TypeError, KeyError) as e:
                st.error(f"AI 分析失败：{e}")

    # 执行分组统计
    if numeric_columns:
        analysis_file_id = getattr(uploaded_file, "file_id", None)
        analysis_config = (group_column, value_column, aggregation)

        # 配置或数据文件变化时，清空上一次的统计结果
        if (
            st.session_state.get("analysis_file_id") != analysis_file_id
            or st.session_state.get("analysis_config") != analysis_config
        ):
            st.session_state.pop("analysis_result", None)
            st.session_state.pop("analysis_config", None)
            st.session_state.pop("analysis_file_id", None)

        if st.button("开始统计分析"):
            try:
                analysis_df = df
                if value_column == "Sales" and "Sales" not in analysis_df.columns:
                    analysis_df = analysis_df.assign(
                        Sales=analysis_df["Quantity"] * analysis_df["UnitPrice"]
                    )

                result_analysis = analyze_group_data(
                    analysis_df,
                    group_column,
                    value_column,
                    aggregation
                )

                st.session_state["analysis_result"] = result_analysis
                st.session_state["analysis_config"] = analysis_config
                st.session_state["analysis_file_id"] = analysis_file_id

            except (ValueError, TypeError) as e:
                st.session_state.pop("analysis_result", None)
                st.session_state.pop("analysis_config", None)
                st.session_state.pop("analysis_file_id", None)
                st.error(f"统计失败：{e}")

        result_analysis = st.session_state.get("analysis_result")
        if result_analysis is not None:
            st.success(
                f"统计分析完成！共生成 {len(result_analysis)} 组数据。"
            )

            st.subheader("📊 分组统计结果")
            st.dataframe(
                result_analysis,
                width="stretch",
                alt="分组统计结果"
            )

            # 生成分组统计柱状图
            st.subheader("📈 分组统计可视化")

            chart_limit = st.selectbox(
                "选择图表显示范围",
                options=["全部数据", "TOP 10", "TOP 20"],
                key="chart_limit"
            )

            chart_type = st.selectbox(
                "选择图表类型",
                ["柱状图", "折线图", "饼图"]
            )

            sort_order = st.selectbox(
                "选择排序方式",
                ["降序排列", "升序排列"]
            )

            # 根据选择范围获取统计数据
            if chart_limit == "全部数据":
                chart_data = st.session_state.analysis_result.copy()

            elif chart_limit == "TOP 10":
                chart_data = st.session_state.analysis_result.head(10).copy()

            else:
                chart_data = st.session_state.analysis_result.head(20).copy()

            # 根据用户选择调整排序
            if sort_order == "降序排列":
                chart_data = chart_data.sort_values(
                    by=value_column,
                    ascending=False
                )

            else:
                chart_data = chart_data.sort_values(
                    by=value_column,
                    ascending=True
                )

            if chart_type == "柱状图":

                fig = px.bar(
                    chart_data,
                    x=group_column,
                    y=value_column,
                    title=f"{group_column} 分组统计结果",
                    labels={
                        group_column: group_column,
                        value_column: aggregation
                    }
                )

                st.plotly_chart(fig, width="stretch")

            elif chart_type == "折线图":

                fig = px.line(
                    chart_data,
                    x=group_column,
                    y=value_column,
                    title=f"{group_column} 分组统计结果",
                    labels={
                        group_column: group_column,
                        value_column: aggregation
                    },
                    markers=True
                )

                st.plotly_chart(fig, width="stretch")

            elif chart_type == "饼图":

                # 检查分类数量
                if len(chart_data) > 20:
                    st.warning("分类数量超过 20 个，不适合使用饼图，请选择柱状图或折线图。")

                # 检查是否存在负数
                elif (chart_data[value_column] < 0).any():
                    st.warning("统计结果存在负数，不适合使用饼图。")

                # 检查是否全部为 0
                elif chart_data[value_column].sum() == 0:
                    st.warning("统计结果全部为 0，无法生成有效饼图。")

                else:
                    fig = px.pie(
                        chart_data,
                        names=group_column,
                        values=value_column,
                        title=f"{group_column} 分组统计占比",
                        hole=0.3
                    )

                    st.plotly_chart(fig, width="stretch")

            # 下载分组统计结果
            csv_analysis = result_analysis.to_csv(
                index=False
            ).encode("utf-8-sig")

            st.download_button(
                label="📥 下载统计结果（CSV）",
                data=csv_analysis,
                file_name="分组统计结果.csv",
                mime="text/csv",
                key="download_analysis"
            )

            # 创建内存中的 Excel 文件
            excel_buffer = BytesIO()

            with pd.ExcelWriter(
                excel_buffer,
                engine="openpyxl"
            ) as writer:
                result_analysis.to_excel(
                    writer,
                    index=False,
                    sheet_name="统计结果"
                )

            # 获取 Excel 文件的二进制数据
            excel_data = excel_buffer.getvalue()

            st.download_button(
                label="📊 下载统计结果（Excel）",
                data=excel_data,
                file_name="分组统计结果.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="download_analysis_excel"
            )

            # 生成自动分析报告
            analysis_report = generate_analysis_report(
                result_analysis,
                group_column,
                value_column,
                aggregation
            )

            # 展示分析报告
            st.subheader("📝 自动分析报告")
            st.text(analysis_report)

            # 下载自动分析报告
            st.download_button(
                label="📥 下载分析报告（TXT）",
                data=analysis_report.encode("utf-8-sig"),
                file_name="数据分析报告.txt",
                mime="text/plain",
                key="download_analysis_report"
            )

    # 数据结构分析
    st.subheader("🔍 数据结构分析")

    (
        data_info,
        duplicate_count,
        missing_column_count,
        missing_data,
        completeness_rate,
        quality_level,
    ) = analyze_data_quality(df)

    st.dataframe(
        data_info,
        width="stretch",
        alt="各字段的数据类型、缺失值数量和缺失值比例",
    )

    # 缺失值分布图
    st.subheader("📉 缺失值分布")

    if not missing_data.empty:
        missing_df = missing_data.reset_index()
        missing_df.columns = ["字段名称", "缺失值数量"]

        fig = px.bar(
            missing_df,
            x="字段名称",
            y="缺失值数量",
            title="各字段缺失值分布",
            text="缺失值数量",
        )
        st.plotly_chart(
            fig,
            width="stretch",
            alt="各字段缺失值数量分布，柱子越高表示该字段缺失越多",
        )
    else:
        st.success("数据非常完整，没有发现缺失值！")

    # 数据质量概览
    st.subheader("📊 数据质量概览")
    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric(label="总记录数", value=f"{df.shape[0]:,}")
    with col2:
        st.metric(label="字段数量", value=df.shape[1])
    with col3:
        st.metric(label="重复记录数量", value=f"{duplicate_count:,}")
    with col4:
        st.metric(label="存在缺失值的字段", value=missing_column_count)
    with col5:
        st.metric(label="数据完整率", value=f"{completeness_rate}%")

    # 数据质量等级
    st.subheader("🏆 数据质量评价")
    if quality_level == "优秀":
        st.success(f"数据质量等级：{quality_level}")
    elif quality_level == "良好":
        st.info(f"数据质量等级：{quality_level}")
    elif quality_level == "一般":
        st.warning(f"数据质量等级：{quality_level}")
    else:
        st.error(f"数据质量等级：{quality_level}")

# 项目介绍
st.subheader("智能数据分析平台")

st.write(
    "欢迎使用 DataInsight AI！" "这是一个帮助用户分析 Excel 和 CSV 数据的智能平台。"
)

# 当前版本
st.info("当前版本：V1.0 | 核心功能已完成")

# 显示功能列表
st.markdown("### 🚀 已实现的核心功能")

st.write("1. Excel / CSV 文件上传")
st.write("2. 自动识别数据结构")
st.write("3. 智能数据筛选")
st.write("4. 数据统计与分析")
st.write("5. 交互式数据可视化")
st.write("6. AI 智能分析报告")
