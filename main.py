from io import BytesIO

import pandas as pd
import plotly.express as px
import streamlit as st

from ai.instruction_executor import execute_analysis_instruction
from ai.instruction_parser import (
    parse_analysis_instruction,
    validate_analysis_instruction,
)
from ai.llm_parser import parse_with_deepseek
from core.data_analysis import analyze_group_data
from core.data_filter import filter_data, filter_data_multi
from core.data_quality import analyze_data_quality
from core.report_generator import generate_analysis_report


OPERATORS = ["==", "!=", ">", ">=", "<", "<="]
AGGREGATION_LABELS = {
    "sum": "求和",
    "mean": "平均值",
    "count": "计数",
    "max": "最大值",
    "min": "最小值",
}
QUALITY_STYLES = {
    "优秀": (":material/verified:", "green"),
    "良好": (":material/thumb_up:", "blue"),
    "一般": (":material/info:", "orange"),
    "较差": (":material/warning:", "red"),
}
FEATURES = [
    (
        ":material/fact_check:",
        "数据质量检查",
        "字段类型、缺失值、重复记录与完整率一览。",
    ),
    (
        ":material/filter_alt:",
        "灵活筛选",
        "单条件或多条件组合，支持 AND / OR。",
    ),
    (
        ":material/query_stats:",
        "分组统计",
        "任意字段分组，求和、平均、计数与极值。",
    ),
    (
        ":material/bar_chart:",
        "交互式图表",
        "柱状图、折线图与饼图，随时切换。",
    ),
    (
        ":material/auto_awesome:",
        "AI 分析",
        "用一句中文描述需求，自动解析并执行。",
    ),
    (
        ":material/download:",
        "报告导出",
        "结果与报告可导出为 CSV、Excel、TXT。",
    ),
]

DEEPSEEK_SESSION_API_KEY = "deepseek_session_api_key"
DEEPSEEK_API_KEY_INPUT = "deepseek_api_key_input"


def clear_deepseek_session_api_key():
    """清除当前会话中的临时 DeepSeek API Key。"""
    st.session_state.pop(DEEPSEEK_SESSION_API_KEY, None)
    st.session_state.pop(DEEPSEEK_API_KEY_INPUT, None)


def to_display_frame(data: pd.DataFrame) -> pd.DataFrame:
    """把混合类型的 object 列转为字符串，便于前端表格展示。"""
    display = data.copy()
    for column in display.columns:
        if not pd.api.types.is_object_dtype(display[column]):
            continue
        if pd.api.types.infer_dtype(
            display[column],
            skipna=True,
        ).startswith("mixed"):
            display[column] = display[column].astype("string")
    return display


@st.cache_data(show_spinner="正在读取数据文件...")
def load_uploaded_data(file_bytes, file_name):
    if file_name.lower().endswith(".csv"):
        return pd.read_csv(BytesIO(file_bytes))

    return pd.read_excel(BytesIO(file_bytes))


@st.cache_data(show_spinner=False)
def load_data_quality(file_id, _df):
    return analyze_data_quality(_df)


st.set_page_config(
    page_title="DataInsight AI",
    page_icon=":material/analytics:",
    layout="wide",
)

st.title("DataInsight AI", icon=":material/analytics:")
st.caption(
    "上传 Excel 或 CSV，完成数据质量检查、筛选、分组统计与 AI 分析。"
)
with st.container(horizontal=True):
    st.badge("Excel / CSV", icon=":material/table_view:", color="blue")
    st.badge("v2.0", color="gray")

with st.container(border=True):
    st.subheader("上传数据文件", icon=":material/upload_file:")
    uploaded_file = st.file_uploader(
        "选择 Excel 或 CSV 文件",
        type=["xlsx", "xls", "csv"],
        help="支持 .xlsx、.xls、.csv 格式，单个文件最大 200 MB。",
    )

if uploaded_file is None:
    st.subheader("功能一览", icon=":material/widgets:")
    with st.grid(3, border=True, min_column_width=260):
        for icon, title, description in FEATURES:
            with st.container(gap="xsmall"):
                st.markdown(f"**{icon} {title}**")
                st.caption(description)
    st.stop()

try:
    df = load_uploaded_data(
        uploaded_file.getvalue(),
        uploaded_file.name,
    )
except Exception as exc:
    st.error(f"读取文件失败：{exc}", icon=":material/error:")
    st.stop()

quality_key = getattr(uploaded_file, "file_id", None) or uploaded_file.name
(
    data_info,
    duplicate_count,
    missing_column_count,
    missing_data,
    completeness_rate,
    quality_level,
) = load_data_quality(quality_key, df)

with st.grid(4):
    st.metric(
        "数据记录",
        f"{df.shape[0]:,}",
        border=True,
        icon=":material/table_rows:",
    )
    st.metric(
        "字段数量",
        f"{df.shape[1]:,}",
        border=True,
        icon=":material/view_column:",
    )
    st.metric(
        "数据完整率",
        f"{completeness_rate}%",
        border=True,
        icon=":material/check_circle:",
    )
    st.metric(
        "重复记录",
        f"{duplicate_count:,}",
        border=True,
        icon=":material/content_copy:",
    )

quality_icon, quality_color = QUALITY_STYLES.get(
    quality_level,
    (":material/info:", "gray"),
)
with st.container(horizontal=True, vertical_alignment="center"):
    st.badge(
        f"数据质量：{quality_level}",
        icon=quality_icon,
        color=quality_color,
    )
    if missing_column_count:
        st.caption(f"{missing_column_count} 个字段存在缺失值")
    else:
        st.caption("没有缺失值")

overview_tab, filter_tab, stats_tab, ai_tab = st.tabs(
    ["数据概览", "数据筛选", "分组统计", "AI 分析"]
)

with overview_tab:
    st.subheader("数据预览", icon=":material/table_chart:")
    st.caption("显示上传数据的前 10 行。")
    st.dataframe(
        to_display_frame(df.head(10)),
        hide_index=True,
        alt="上传数据的前 10 行预览",
    )

    st.subheader("数据结构", icon=":material/schema:")
    st.caption("各字段的数据类型、缺失值数量与缺失比例。")
    st.dataframe(
        data_info,
        hide_index=True,
        alt="各字段的数据类型、缺失值数量和缺失值比例",
        column_config={
            "缺失值比例(%)": st.column_config.NumberColumn(
                format="%.2f%%",
            ),
        },
    )

    st.subheader("缺失值分布", icon=":material/monitoring:")
    if missing_data.empty:
        st.success(
            "数据非常完整，没有发现缺失值。",
            icon=":material/check_circle:",
        )
    else:
        missing_df = missing_data.reset_index()
        missing_df.columns = ["字段名称", "缺失值数量"]
        missing_df = missing_df.sort_values("缺失值数量")

        missing_fig = px.bar(
            missing_df,
            x="缺失值数量",
            y="字段名称",
            orientation="h",
            text="缺失值数量",
            height=340,
            labels={
                "字段名称": "字段名称",
                "缺失值数量": "缺失值数量",
            },
        )
        missing_fig.update_traces(
            textposition="outside",
            cliponaxis=False,
        )
        missing_fig.update_layout(
            margin={"l": 0, "r": 24, "t": 8, "b": 0},
        )

        top_missing = missing_df.iloc[-1]
        missing_alt = (
            f"缺失值最多的字段是 {top_missing['字段名称']}，"
            f"共 {top_missing['缺失值数量']:,} 个缺失值。"
        )
        st.plotly_chart(
            missing_fig,
            width="stretch",
            alt=missing_alt,
        )

with filter_tab:
    st.caption("支持单条件与多条件组合筛选，筛选结果可导出为 CSV。")
    filter_mode = st.segmented_control(
        "筛选模式",
        ["单条件", "多条件"],
        default="单条件",
        key="filter_mode",
        required=True,
    ) or "单条件"

    if filter_mode == "单条件":
        with st.container(border=True):
            (
                col_field,
                col_operator,
                col_value,
                col_action,
            ) = st.columns(
                [2, 1, 2, 1],
                vertical_alignment="bottom",
            )
            with col_field:
                column = st.selectbox(
                    "字段",
                    options=df.columns.tolist(),
                    key="single_filter_column",
                )
            with col_operator:
                operator = st.selectbox(
                    "运算符",
                    options=OPERATORS,
                    key="single_filter_operator",
                )
            with col_value:
                value = st.text_input(
                    "筛选值",
                    placeholder="例如：500 或 France",
                    key="single_filter_value",
                )
            with col_action:
                apply_single = st.button(
                    "应用筛选",
                    key="single_filter_apply",
                    type="primary",
                    icon=":material/filter_alt:",
                    width="stretch",
                )

        if apply_single:
            if not value.strip():
                st.warning("请先输入筛选值。", icon=":material/warning:")
            else:
                try:
                    result = filter_data(
                        df,
                        column,
                        operator,
                        value,
                    )
                    with st.container(border=True):
                        st.success(
                            f"筛选完成，共找到 {len(result):,} 条记录。",
                            icon=":material/check_circle:",
                        )
                        st.dataframe(
                            to_display_frame(result),
                            hide_index=True,
                            width="stretch",
                            alt=(
                                f"单条件筛选结果，共 {len(result):,} 条记录"
                            ),
                        )
                        csv = result.to_csv(
                            index=False,
                        ).encode("utf-8-sig")
                        st.download_button(
                            label="下载筛选结果",
                            data=csv,
                            file_name="筛选结果.csv",
                            mime="text/csv",
                            icon=":material/download:",
                            on_click="ignore",
                            key="download_single",
                        )
                except (ValueError, TypeError) as exc:
                    st.error(
                        f"筛选失败：{exc}",
                        icon=":material/error:",
                    )
    else:
        st.session_state.setdefault("condition_count", 2)

        with st.container(horizontal=True):
            if st.button(
                "添加条件",
                icon=":material/add:",
                key="add_condition",
            ):
                st.session_state.condition_count += 1
            if st.button(
                "删除最后一个",
                icon=":material/remove:",
                key="remove_condition",
            ):
                if st.session_state.condition_count > 1:
                    st.session_state.condition_count -= 1
                else:
                    st.warning(
                        "至少需要保留一个筛选条件。",
                        icon=":material/warning:",
                    )

        logic = st.segmented_control(
            "条件关系",
            ["AND", "OR"],
            format_func=lambda option: (
                "全部满足 (AND)"
                if option == "AND"
                else "任意满足 (OR)"
            ),
            default="AND",
            key="filter_logic",
            required=True,
            help="AND：所有条件都满足；OR：满足任意一个条件即可。",
        ) or "AND"

        conditions = []
        with st.container(border=True):
            for i in range(st.session_state.condition_count):
                st.markdown(f"**条件 {i + 1}**")
                col_field, col_operator, col_value = st.columns(
                    [2, 1, 2],
                )
                with col_field:
                    column = st.selectbox(
                        "字段",
                        options=df.columns.tolist(),
                        key=f"column_{i}",
                    )
                with col_operator:
                    operator = st.selectbox(
                        "运算符",
                        options=OPERATORS,
                        key=f"operator_{i}",
                    )
                with col_value:
                    value = st.text_input(
                        "筛选值",
                        key=f"value_{i}",
                    )
                conditions.append(
                    {
                        "column": column,
                        "operator": operator,
                        "value": value,
                    }
                )

        if st.button(
            "开始多条件筛选",
            key="multi_filter_apply",
            type="primary",
            icon=":material/filter_alt:",
        ):
            if any(
                condition["value"].strip() == ""
                for condition in conditions
            ):
                st.warning(
                    "请填写所有筛选条件的值。",
                    icon=":material/warning:",
                )
            else:
                try:
                    result_multi = filter_data_multi(
                        df,
                        conditions,
                        logic,
                    )
                    with st.container(border=True):
                        st.success(
                            f"多条件筛选完成，共找到 "
                            f"{len(result_multi):,} 条记录。",
                            icon=":material/check_circle:",
                        )
                        st.dataframe(
                            to_display_frame(result_multi),
                            hide_index=True,
                            width="stretch",
                            alt=(
                                f"多条件筛选结果，共 "
                                f"{len(result_multi):,} 条记录"
                            ),
                        )
                        csv_multi = result_multi.to_csv(
                            index=False,
                        ).encode("utf-8-sig")
                        st.download_button(
                            label="下载多条件筛选结果",
                            data=csv_multi,
                            file_name="多条件筛选结果.csv",
                            mime="text/csv",
                            icon=":material/download:",
                            on_click="ignore",
                            key="download_multi",
                        )
                except (ValueError, TypeError) as exc:
                    st.error(
                        f"筛选失败：{exc}",
                        icon=":material/error:",
                    )

with stats_tab:
    st.caption("按字段分组并聚合数值字段，随后可生成图表与分析报告。")

    numeric_columns = df.select_dtypes(include="number").columns.tolist()
    if "Sales" not in numeric_columns and {"Quantity", "UnitPrice"}.issubset(
        df.columns
    ):
        numeric_columns.append("Sales")

    if numeric_columns:
        with st.container(border=True):
            col_group, col_value = st.columns(2)
            with col_group:
                group_column = st.selectbox(
                    "分组字段",
                    options=df.columns.tolist(),
                    key="group_column",
                )
            with col_value:
                value_column = st.selectbox(
                    "数值字段",
                    options=numeric_columns,
                    key="value_column",
                )
            aggregation = st.segmented_control(
                "统计方法",
                options=list(AGGREGATION_LABELS),
                format_func=AGGREGATION_LABELS.get,
                default="sum",
                key="aggregation",
                required=True,
            ) or "sum"
            run_stats = st.button(
                "开始统计",
                key="run_stats",
                type="primary",
                icon=":material/play_arrow:",
            )

        analysis_file_id = getattr(uploaded_file, "file_id", None)
        analysis_config = (group_column, value_column, aggregation)

        if (
            st.session_state.get("analysis_file_id") != analysis_file_id
            or st.session_state.get("analysis_config") != analysis_config
        ):
            st.session_state.pop("analysis_result", None)
            st.session_state.pop("analysis_config", None)
            st.session_state.pop("analysis_file_id", None)

        if run_stats:
            try:
                analysis_df = df
                if (
                    value_column == "Sales"
                    and "Sales" not in analysis_df.columns
                ):
                    analysis_df = analysis_df.assign(
                        Sales=(
                            analysis_df["Quantity"]
                            * analysis_df["UnitPrice"]
                        )
                    )
                result_analysis = analyze_group_data(
                    analysis_df,
                    group_column,
                    value_column,
                    aggregation,
                )
                st.session_state["analysis_result"] = result_analysis
                st.session_state["analysis_config"] = analysis_config
                st.session_state["analysis_file_id"] = analysis_file_id
            except (ValueError, TypeError) as exc:
                st.session_state.pop("analysis_result", None)
                st.session_state.pop("analysis_config", None)
                st.session_state.pop("analysis_file_id", None)
                st.error(
                    f"统计失败：{exc}",
                    icon=":material/error:",
                )

        result_analysis = st.session_state.get("analysis_result")
        if result_analysis is not None:
            st.success(
                f"统计分析完成，共生成 {len(result_analysis):,} 组数据。",
                icon=":material/check_circle:",
            )
            st.subheader("分组统计结果", icon=":material/table_chart:")
            value_format = (
                "%d"
                if pd.api.types.is_integer_dtype(
                    result_analysis[value_column]
                )
                else "%.2f"
            )
            st.dataframe(
                to_display_frame(result_analysis),
                hide_index=True,
                width="stretch",
                alt=f"分组统计结果，共 {len(result_analysis):,} 组",
                column_config={
                    value_column: st.column_config.NumberColumn(
                        format=value_format,
                    ),
                },
            )

            st.subheader("分组统计可视化", icon=":material/bar_chart:")
            with st.container(border=True):
                col_limit, col_type, col_sort = st.columns(3)
                with col_limit:
                    chart_limit = st.segmented_control(
                        "显示范围",
                        ["全部数据", "TOP 10", "TOP 20"],
                        default="全部数据",
                        key="chart_limit",
                        required=True,
                    ) or "全部数据"
                with col_type:
                    chart_type = st.segmented_control(
                        "图表类型",
                        ["柱状图", "折线图", "饼图"],
                        default="柱状图",
                        key="chart_type",
                        required=True,
                    ) or "柱状图"
                with col_sort:
                    sort_order = st.segmented_control(
                        "排序方式",
                        ["降序排列", "升序排列"],
                        default="降序排列",
                        key="sort_order",
                        required=True,
                    ) or "降序排列"

            chart_data = result_analysis.copy()
            if chart_limit == "TOP 10":
                chart_data = chart_data.head(10).copy()
            elif chart_limit == "TOP 20":
                chart_data = chart_data.head(20).copy()

            if sort_order == "降序排列":
                chart_data = chart_data.sort_values(
                    by=[value_column, group_column],
                    ascending=[False, True],
                )
            else:
                chart_data = chart_data.sort_values(
                    by=[value_column, group_column],
                    ascending=[True, True],
                )

            if chart_data.empty:
                st.info(
                    "暂无可可视化的数据。",
                    icon=":material/info:",
                )
            else:
                # 获取最高统计值的分组；最高值并列时，按分组字段升序选择
                top_row = chart_data.sort_values(
                    by=[value_column, group_column],
                    ascending=[False, True],
                ).iloc[0]
                chart_alt = (
                    f"{group_column} 分组统计，"
                    f"{top_row[group_column]} 最高，为 "
                    f"{top_row[value_column]:,.2f}。"
                )
                if chart_type == "柱状图":
                    fig = px.bar(
                        chart_data,
                        x=group_column,
                        y=value_column,
                        labels={
                            group_column: group_column,
                            value_column: (
                                f"{value_column}（"
                                f"{AGGREGATION_LABELS[aggregation]}）"
                            ),
                        },
                        height=400,
                    )
                    st.plotly_chart(
                        fig,
                        width="stretch",
                        alt=chart_alt,
                    )
                elif chart_type == "折线图":
                    fig = px.line(
                        chart_data,
                        x=group_column,
                        y=value_column,
                        labels={
                            group_column: group_column,
                            value_column: (
                                f"{value_column}（"
                                f"{AGGREGATION_LABELS[aggregation]}）"
                            ),
                        },
                        markers=True,
                        height=400,
                    )
                    st.plotly_chart(
                        fig,
                        width="stretch",
                        alt=chart_alt,
                    )
                else:
                    if len(chart_data) > 20:
                        st.warning(
                            "分类数量超过 20 个，不适合使用饼图，"
                            "请选择柱状图或折线图。",
                            icon=":material/warning:",
                        )
                    elif (chart_data[value_column] < 0).any():
                        st.warning(
                            "统计结果存在负数，不适合使用饼图。",
                            icon=":material/warning:",
                        )
                    elif chart_data[value_column].sum() == 0:
                        st.warning(
                            "统计结果全部为 0，无法生成有效饼图。",
                            icon=":material/warning:",
                        )
                    else:
                        fig = px.pie(
                            chart_data,
                            names=group_column,
                            values=value_column,
                            hole=0.35,
                            height=400,
                        )
                        st.plotly_chart(
                            fig,
                            width="stretch",
                            alt=chart_alt,
                        )

            analysis_report = generate_analysis_report(
                result_analysis,
                group_column,
                value_column,
                aggregation,
            )
            with st.container(border=True):
                st.subheader(
                    "自动分析报告",
                    icon=":material/description:",
                )
                st.text(analysis_report)

            csv_analysis = result_analysis.to_csv(
                index=False,
            ).encode("utf-8-sig")
            excel_buffer = BytesIO()
            with pd.ExcelWriter(
                excel_buffer,
                engine="openpyxl",
            ) as writer:
                result_analysis.to_excel(
                    writer,
                    index=False,
                    sheet_name="统计结果",
                )
            excel_data = excel_buffer.getvalue()

            with st.container(horizontal=True):
                st.download_button(
                    "下载 CSV",
                    data=csv_analysis,
                    file_name="分组统计结果.csv",
                    mime="text/csv",
                    icon=":material/download:",
                    on_click="ignore",
                    key="download_analysis",
                )
                st.download_button(
                    "下载 Excel",
                    data=excel_data,
                    file_name="分组统计结果.xlsx",
                    mime=(
                        "application/vnd.openxmlformats-officedocument."
                        "spreadsheetml.sheet"
                    ),
                    icon=":material/download:",
                    on_click="ignore",
                    key="download_analysis_excel",
                )
                st.download_button(
                    "下载报告",
                    data=analysis_report.encode("utf-8-sig"),
                    file_name="数据分析报告.txt",
                    mime="text/plain",
                    icon=":material/download:",
                    on_click="ignore",
                    key="download_analysis_report",
                )
    else:
        st.warning(
            "当前数据没有数值类型字段，无法进行统计分析。",
            icon=":material/warning:",
        )

with ai_tab:
    st.caption(
        "用一句中文描述分析需求，系统会解析字段、统计方法、"
        "排序方向和 TOP N。"
    )
    with st.expander(
        "DeepSeek API 设置（可选，仅当前会话）",
        icon=":material/key:",
    ):
        st.caption(
            "默认读取服务器 .env 配置。这里填写的 API Key 仅保存在当前"
            "浏览器会话中，刷新或关闭页面后失效，不会写入 .env 或日志。"
        )
        with st.form(
            "deepseek_api_key_form",
            border=False,
            clear_on_submit=True,
        ):
            api_key_input = st.text_input(
                "临时 DeepSeek API Key",
                type="password",
                placeholder="sk-...",
                key=DEEPSEEK_API_KEY_INPUT,
                help="仅保存在当前 Streamlit 会话内存中，不会写入磁盘。",
            )
            save_api_key = st.form_submit_button(
                "保存到当前会话",
                icon=":material/key:",
            )

        if save_api_key:
            cleaned_api_key = api_key_input.strip()
            if cleaned_api_key:
                st.session_state[DEEPSEEK_SESSION_API_KEY] = cleaned_api_key
            else:
                st.warning(
                    "请输入 API Key；如需清除已保存的临时 Key，请使用下方按钮。"
                )

        if st.session_state.get(DEEPSEEK_SESSION_API_KEY):
            st.success("当前会话已设置临时 API Key，将优先使用。")
            st.button(
                "清除当前会话 API Key",
                on_click=clear_deepseek_session_api_key,
                icon=":material/delete:",
            )
        else:
            st.caption("当前未设置临时 API Key，将使用服务器 .env 配置。")

    with st.form("ai_analysis_form", border=True):
        ai_user_input = st.text_input(
            "分析需求",
            placeholder="例如：按国家统计销售额总和，显示前 5 名",
            key="ai_user_input",
        )
        ai_start = st.form_submit_button(
            "开始 AI 分析",
            type="primary",
            icon=":material/auto_awesome:",
        )
        st.caption(
            "优先使用 DeepSeek AI 动态识别数据字段；"
            "API 不可用时自动尝试 V1.0 规则解析器。"
        )

    if ai_start:
        if not ai_user_input.strip():
            st.warning(
                "请先输入分析需求。",
                icon=":material/warning:",
            )
        else:
            try:
                ai_df = df
                if "Sales" not in ai_df.columns and {
                    "Quantity",
                    "UnitPrice",
                }.issubset(ai_df.columns):
                    ai_df = ai_df.assign(
                        Sales=ai_df["Quantity"] * ai_df["UnitPrice"]
                    )

                # 优先使用 V2.0 DeepSeek 进行动态字段识别
                try:
                    ai_instruction = parse_with_deepseek(
                        ai_user_input,
                        ai_df,
                        api_key_override=st.session_state.get(
                            DEEPSEEK_SESSION_API_KEY
                        )
                        or None,
                    )
                    ai_parser_source = "DeepSeek V2.0"

                except (RuntimeError, ValueError, TypeError) as llm_exc:

                    # DeepSeek 不可用时，回退到 V1.0 规则解析器
                    st.warning(
                        f"DeepSeek 暂时不可用（{type(llm_exc).__name__}），"
                        "正在尝试使用 V1.0 规则解析器。"
                    )

                    ai_instruction = parse_analysis_instruction(
                        ai_user_input,
                        ai_df.columns.tolist(),
                    )

                    ai_parser_source = "V1.0 规则解析器"

                st.caption(f"本次解析方式：{ai_parser_source}")

                with st.expander(
                    "AI 解析出的分析指令",
                    icon=":material/data_object:",
                ):
                    st.json(ai_instruction, expanded=1)

                validate_analysis_instruction(
                    ai_instruction,
                    ai_df,
                )

                ai_full_result = execute_analysis_instruction(
                    ai_instruction,
                    ai_df,
                    apply_top_n=False,
                )
                ai_result = ai_full_result.head(
                    ai_instruction["top_n"]
                )

                ai_value_column = (
                    "Count"
                    if ai_instruction["aggregation"] == "count"
                    else ai_instruction["value_column"]
                )
                ai_group_column = ai_instruction["group_column"]
                ai_value_format = (
                    "%d"
                    if pd.api.types.is_integer_dtype(
                        ai_result[ai_value_column]
                    )
                    else "%.2f"
                )

                st.subheader(
                    "AI 分析结果",
                    icon=":material/insights:",
                )
                st.caption(
                    f"展示前 {len(ai_result)} 组，完整统计共 "
                    f"{len(ai_full_result)} 组。"
                )
                st.dataframe(
                    to_display_frame(ai_result),
                    hide_index=True,
                    width="stretch",
                    alt=(
                        f"AI 分组统计结果，共展示 "
                        f"{len(ai_result)} 组"
                    ),
                    column_config={
                        ai_value_column: st.column_config.NumberColumn(
                            format=ai_value_format,
                        ),
                    },
                )

                ai_fig = px.bar(
                    ai_result,
                    x=ai_group_column,
                    y=ai_value_column,
                    labels={
                        ai_group_column: ai_group_column,
                        ai_value_column: (
                            f"{ai_value_column}（"
                            f"{AGGREGATION_LABELS[ai_instruction['aggregation']]}"
                            "）"
                        ),
                    },
                    height=400,
                )
                ai_top_row = ai_result.sort_values(
                    by=ai_value_column,
                    ascending=False,
                ).iloc[0]
                ai_chart_alt = (
                    f"{ai_group_column} 分组统计，"
                    f"{ai_top_row[ai_group_column]} 最高，为 "
                    f"{ai_top_row[ai_value_column]:,.2f}。"
                )
                st.subheader(
                    "AI 分析结果可视化",
                    icon=":material/bar_chart:",
                )
                st.plotly_chart(
                    ai_fig,
                    width="stretch",
                    alt=ai_chart_alt,
                )

                ai_report = generate_analysis_report(
                    ai_full_result,
                    ai_group_column,
                    ai_value_column,
                    ai_instruction["aggregation"],
                )
                with st.container(border=True):
                    st.subheader(
                        "AI 自动分析报告",
                        icon=":material/description:",
                    )
                    st.text(ai_report)

                ai_csv = ai_result.to_csv(
                    index=False,
                ).encode("utf-8-sig")
                ai_excel_buffer = BytesIO()
                with pd.ExcelWriter(
                    ai_excel_buffer,
                    engine="openpyxl",
                ) as writer:
                    ai_result.to_excel(
                        writer,
                        index=False,
                        sheet_name="AI分析结果",
                    )
                ai_excel_data = ai_excel_buffer.getvalue()

                with st.container(horizontal=True):
                    st.download_button(
                        "下载 CSV",
                        data=ai_csv,
                        file_name="AI分析结果.csv",
                        mime="text/csv",
                        icon=":material/download:",
                        on_click="ignore",
                        key="download_ai_csv",
                    )
                    st.download_button(
                        "下载 Excel",
                        data=ai_excel_data,
                        file_name="AI分析结果.xlsx",
                        mime=(
                            "application/vnd.openxmlformats-officedocument."
                            "spreadsheetml.sheet"
                        ),
                        icon=":material/download:",
                        on_click="ignore",
                        key="download_ai_excel",
                    )
                    st.download_button(
                        "下载报告",
                        data=ai_report.encode("utf-8-sig"),
                        file_name="AI分析报告.txt",
                        mime="text/plain",
                        icon=":material/download:",
                        on_click="ignore",
                        key="download_ai_report",
                    )

                st.success(
                    "AI 分析完成",
                    icon=":material/check_circle:",
                )
            except (ValueError, TypeError, KeyError) as exc:
                st.error(
                    f"AI 分析失败：{exc}",
                    icon=":material/error:",
                )
