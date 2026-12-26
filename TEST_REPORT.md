# DataInsight AI V2.0 测试报告

| 项目 | 内容 |
| --- | --- |
| 测试日期 | 2026-12-26 |
| 测试范围 | V2.0 DeepSeek 接入、安全校验、降级机制、页面会话 API Key、图表边界与 V1.0 核心功能回归 |
| 运行环境 | Windows、Python 3.14.6、Streamlit 本地开发服务 |
| 测试方式 | Streamlit 真实页面测试、Playwright + Edge 自动化、真实 DeepSeek API、Python 自动化测试 |
| 测试结论 | 本轮范围内功能、降级、安全、密钥保护与发布前回归测试通过；保留产品语义与后续扩展事项 |

> 本报告与 V2.0 代码、README、测试脚本和选定截图一同纳入 GitHub 仓库；测试在本地 Streamlit 页面和真实 DeepSeek API 上完成。

## 1. 测试摘要

| 测试类别 | 结果 |
| --- | --- |
| Python 文件语法编译 | 通过 |
| 自动化安全边界测试 | 通过 |
| DeepSeek API 异常 Mock 测试 | 通过 |
| DeepSeek 真实 API 正常解析 | 通过 |
| API 认证失败时 V1.0 自动降级 | 通过 |
| 4 份真实数据集页面测试 | 通过 |
| 6 种主要聚合分支页面测试 | 通过 |
| V1.0 AND / OR 筛选回归 | 通过 |
| V1.0 分组统计、图表、报告、导出回归 | 通过 |
| TOP 10 / TOP 20 图表显示范围 | 通过 |
| 饼图正常渲染与 3 类异常提示 | 通过 |
| 页面会话级 API Key 设置 | 通过（UI + Mock） |
| API Key 安全审计 | 通过 |
| 发布前最终编译与安全检查 | 通过 |

## 2. 测试环境

| 组件 | 版本 / 配置 |
| --- | --- |
| Python | 3.14.6 |
| Streamlit | 1.68.0 |
| Pandas | 3.1.2 |
| NumPy | 2.5.5（Pandas / Streamlit 传递依赖） |
| Plotly | 7.2.0 |
| openpyxl | 3.1.5 |
| xlrd | 2.0.2 |
| openai | 3.76.1 |
| python-dotenv | 1.2.5 |
| DeepSeek 模型 | `deepseek-flash` |
| DeepSeek API 地址 | `https://api.deepseek.com` |

默认情况下，API Key 保存在本地 `.env` 中；页面也支持仅当前会话有效的临时 Key 输入。`.env` 已被 `.gitignore` 忽略，真实密钥未写入测试报告或输出到测试日志。页面会话 Key 仅保存在 Streamlit 会话内存中，不写入磁盘。

## 3. 测试数据

| 数据集 | 规模 | 主要用途 |
| --- | --- | --- |
| `Online Retail.xlsx` | 541,909 行、8 个原始字段 | 销售额求和、去重计数、最大值、最小值、筛选、报告、导出 |
| `iris.csv` | 150 行、5 个字段、每物种 50 行 | 英文动态字段、物种分组均值 |
| `北京2019气温数据.xlsx` | 12 行、3 个字段 | 中文字段、带单位字段、数值型分组 |
| `tips.csv` | 244 行、7 个字段 | `count + rows` 记录数统计 |
| `negative_test.csv` | 3 行、2 个字段 | 饼图负数提示 |
| `zero_test.csv` | 3 行、2 个字段、统计值全为 0 | 饼图全零提示 |
| 排序与计数测试 DataFrame | 5 个国家 | 并列排序、`count + rows`、`count + nunique` |
| 自动化测试数据 | 小型 DataFrame | 指令安全校验、字段类型校验、Mock 异常处理 |

真实数据集上传到 Streamlit 后，DeepSeek 解析只接收字段名称和数据类型，不发送原始数据行。

## 4. 自动化测试结果

### 4.1 Python 静态编译

对 `main.py`、`ai/`、`core/` 及测试脚本执行语法编译：

```text
compile exit code: 0
```

### 4.2 安全边界测试：`test_security.py`

结果：

```text
全部测试通过！
security test exit code: 0
```

已验证的 11 项场景：

| 场景 | 结果 |
| --- | --- |
| 缺少必要字段 | 拦截 |
| 合法指令 | 通过 |
| 非法分组字段 | 拦截 |
| 非法统计字段 | 拦截 |
| 非法统计方法 | 拦截 |
| 非法排序方向 | 拦截 |
| 非法 TOP N | 拦截 |
| 非法 `action` | 拦截 |
| 文本字段用于平均值计算 | 在执行层拦截 |
| 向执行器直接传入非法指令 | 拦截 |
| Mock 模型返回非法字段 | 校验器拦截，执行器未调用 |

另外通过 Mock 验证了 `execute_analysis_instruction()` 在非法模型指令进入 Pandas 统计前不会被调用。

### 4.3 DeepSeek 异常 Mock 测试：`test_llm_errors.py`

结果：

```text
全部异常测试通过！
LLM error test exit code: 0
```

| Mock 场景 | 异常类型 | 结果 |
| --- | --- | --- |
| 模型返回空内容 | `ValueError` | 通过 |
| 模型返回非法 JSON | `ValueError` | 通过 |
| 模型返回 JSON 数组 | `ValueError` | 通过 |
| API 请求异常 | `RuntimeError` | 通过 |

本测试使用 Mock API 客户端和虚假 API Key，不连接 DeepSeek 服务。

### 4.4 会话级 API Key 覆盖测试

使用项目根目录的 `test_session_api_key.py`，通过 `unittest.mock` 替换 OpenAI 客户端，验证解析器对 Key 的选择优先级：

| 场景 | 结果 |
| --- | --- |
| 传入页面会话 Key | 客户端收到会话 Key，优先于 `.env` |
| 不传入会话 Key | 客户端收到 `.env` 中的 Key |
| 传入会话 Key 后的返回结果 | 合法 JSON 对象，解析器返回字典 |
| 不传入会话 Key 时的返回结果 | 合法 JSON 对象，解析器返回字典 |

本测试不连接 DeepSeek 服务，也不传入真实 API Key。

### 4.5 发布前最终复跑

在完成页面会话 API Key 功能后，重新执行以下检查：

```text
compile exit code: 0
security test exit code: 0
llm error test exit code: 0
session api key test exit code: 0
```

## 5. DeepSeek 真实 API 测试

### 5.1 正常解析

数据集：Online Retail，需求：

```text
按国家统计销售额总和，显示前10名，降序排列
```

页面显示：

```text
本次解析方式：DeepSeek V2.0
```

解析指令：

```json
{
  "action": "group_analysis",
  "group_column": "Country",
  "value_column": "Sales",
  "aggregation": "sum",
  "count_column": null,
  "count_mode": null,
  "top_n": 10,
  "sort_order": "desc"
}
```

结果：United Kingdom 排名第一，销售额为 `8,187,806.36`，页面显示完整统计 38 组、展示前 10 组。

### 5.2 API 失败时的 V1.0 降级

通过临时无效 API Key 触发 DeepSeek 认证失败：

```text
DeepSeek 暂时不可用（RuntimeError），正在尝试使用 V1.0 规则解析器。
本次解析方式：V1.0 规则解析器
```

V1.0 规则解析器成功接管，统计结果与正常 DeepSeek 路径一致：

```text
展示前 10 组，完整统计共 38 组。
United Kingdom: 8,187,806.36
```

降级路径验证了从 API 异常捕获、警告提示、规则解析回退、安全校验到 Pandas 执行的完整过程。

### 5.3 独立 API 链路测试

此前独立脚本还验证了：

- DeepSeek API 连通性
-  Iris 字段结构到 `species` / `petal_length` / `mean` 的 JSON 映射
- Palmer Penguins 字段结构到 `species` / `bill_length_mm` / `mean` 的映射
- 自然语言 → DeepSeek → 安全校验 → Pandas 执行的完整链路

### 5.4 页面会话级 API Key 设置

在 AI 标签页的“DeepSeek API 设置（可选，仅当前会话）”面板中验证：

| 检查项 | 结果 |
| --- | --- |
| API Key 输入框数量 | 1 |
| 输入框类型 | `password` |
| 保存后状态提示 | 显示“当前会话已设置临时 API Key，将优先使用。” |
| 清除按钮 | 显示并可点击 |
| 保存后输入框是否清空 | 是 |
| 页面文本是否显示原始 Key | 否 |
| 清除后状态 | 恢复为使用服务器 `.env` 配置 |
| 页面错误 | 无 |

该 UI 测试使用虚假测试值，没有点击“开始 AI 分析”，未调用真实 DeepSeek API。

[4.4 会话级 API Key 覆盖测试](#44-会话级-api-key-覆盖测试) 使用 Mock 客户端验证了“页面会话 Key 优先、缺省回退到 `.env`”的解析器行为。

说明：真实 DeepSeek API 的正常路径此前通过 `.env` 验证；页面会话 Key 的完整真实 API 端到端路径本轮没有单独重跑。

## 6. 真实数据集与聚合分支覆盖

### 6.1 四份真实数据集

| 数据集 | 页面测试结果 |
| --- | --- |
| Online Retail | 字段识别、求和、过滤、报告、导出通过 |
| Iris | 真实 CSV 上传、动态字段识别、物种均值通过 |
| 北京气温数据 | 中文与带单位字段识别、数值型分组通过 |
| Tips | 动态字段识别、`count + rows` 通过 |

### 6.2 六种主要聚合分支

| 聚合分支 | 数据集 | 结果 |
| --- | --- | --- |
| `sum` | Online Retail | 通过 |
| `mean` | Iris | 通过 |
| `count + rows` | Tips | 通过 |
| `count + nunique` | Online Retail | 通过 |
| `max` | Online Retail | 通过 |
| `min` | Online Retail | 通过 |

关键交叉验证：

- `sum`：United Kingdom `8,187,806.36`
- `mean`：Iris-virginica `5.55`、Iris-versicolor `4.26`、Iris-setosa `1.46`
- `count + rows`：Sat `87`、Sun `76`、Thur `62`、Fri `19`
- `count + nunique`：United Kingdom `23,494`，与直接 Pandas 去重计数一致
- `max`：United Kingdom `38,970.00`，与直接 Pandas 最大值一致
- `min`：United Kingdom `-11,062.06`，其余前 10 名国家的最低单价均为 `0.00`

`min` 测试中曾发现：多个国家的 `0.00` 并列时，页面排序与 Pandas 默认排序的并列项顺序不同，但前 10 名国家集合一致。该问题属于排序稳定性与次级排序规则问题，不是聚合计算错误。

后续已统一增加次级排序规则：统计值按指定方向排列，统计值相同时按分组字段升序排列。手动分组、AI 普通聚合、两种计数模式、图表及最高分组选择均已完成验证，详见本报告“已修复问题”部分。

北京气温数据每个月只有一条记录，因此该数据集主要验证中文字段、带单位字段和数值型分组，并未充分验证同组多行取平均值；该能力已由 Iris 的每物种 50 行记录验证。

## 7. V1.0 原有功能回归

### 7.1 多条件筛选

AND 条件：

```text
Country == France
UnitPrice > 10
Quantity > 5
```

结果：

```text
多条件筛选完成，共找到 62 条记录。
```

OR 条件：

```text
Country == France OR Country == Germany
```

结果：

```text
多条件筛选完成，共找到 18,052 条记录。
```

独立 Pandas 核对：

```text
France: 8,557 行
Germany: 9,495 行
合计: 18,052 行
```

### 7.2 分组统计

设置：

```text
分组字段：Country
数值字段：Sales
统计方法：sum
```

结果：

```text
统计分析完成，共生成 38 组数据。
```

United Kingdom 排序第一，销售额为 `8,187,806.36`。动态派生的 `Sales = Quantity × UnitPrice` 字段仍可被手动统计使用。

### 7.3 图表与显示范围

- 柱状图：正常显示，按销售额降序排列。
- 折线图：正常显示，数据点圆形标记存在。
- 图表排序与统计表使用相同的“统计值 + 分组字段升序”规则。
- `TOP 10`：图表 10 个分类，统计表仍为 38 组。
- `TOP 20`：图表 20 个分类，统计表仍为 38 组。
- 饼图正常渲染：使用 TOP 20 数据，20 个分类及销售额与统计表一致。
- 饼图分类数量限制：显示范围为全部数据（38 组）时提示“分类数量超过 20 个，不适合使用饼图，请选择柱状图或折线图。”，不渲染图表。
- 饼图负数限制：使用 `negative_test.csv`（United Kingdom 为 `-11062.06`）时提示“统计结果存在负数，不适合使用饼图。”，不渲染图表。
- 饼图全零限制：使用 `zero_test.csv`（3 个分组均为 0）时提示“统计结果全部为 0，无法生成有效饼图。”，不渲染图表。
- 上述 3 种饼图限制场景中，统计表均保持正常显示。

补充观察：使用 Online Retail 的 `min UnitPrice` + TOP 20 + 升序设置时，英国负数位于完整统计结果的末尾，未进入 TOP 20，因此实际没有触发负数分支；随后使用独立的三国负数数据验证了负数提示。该现象涉及 TOP N 的截取顺序语义，见第 8 节。

### 7.4 自动分析报告

自动分析报告使用完整 38 组统计结果，而不是只使用表格展示的前 10 组。

关键指标：

```text
分组数量：38
TOP 5之外的其他分组数量：33
最高分组：United Kingdom（统计值：8187806.36）
最低分组：Saudi Arabia（统计值：131.17）
最高与最低统计值差值：8187675.19
各分组统计值平均水平：256519.68
```

TOP 5 排名：

```text
第1名：United Kingdom，占比：84.00%
第2名：Netherlands，占比：2.92%
第3名：EIRE，占比：2.70%
第4名：Germany，占比：2.27%
第5名：France，占比：2.03%
```

### 7.5 TXT 报告下载

- 文件名：`AI分析报告.txt`
- 内容完整，包含基本信息、统计结果和 TOP 5 排名
- 使用 UTF-8 BOM 编码
- 文件大小：773 字节

说明：原无头浏览器会话关闭后无法直接复用页面状态。为遵守“不重复调用 DeepSeek”的要求，TXT 下载测试使用临时的 V1.0 回退实例重新生成同一份报告，再点击实际下载按钮。该文本与 DeepSeek 正常路径生成的内容一致。

### 7.6 CSV 分组结果导出

- 文件名：`分组统计结果.csv`
- 38 行数据
- 表头：`Country,Sales`
- 38 个不同国家
- 与 Pandas 分组结果字段和数据一致
- 使用 UTF-8 BOM 编码
- 页面显示 2 位小数，CSV 保留原始浮点精度，这属于展示格式差异

### 7.7 Excel 分组结果导出

- 文件名：`分组统计结果.xlsx`
- 工作表：`统计结果`
- 39 行 × 2 列（含表头）
- 表头：`Country`、`Sales`
- 38 个不同国家
- 使用 `openpyxl` 重新打开验证通过
- 与 CSV 数据逐项对比，销售额最大差异为 `0.0`

## 8. 已知问题与观察

### 已修复问题

1. **并列值排序不稳定**
   - 手动分组统计：按统计值排序；统计值相同时，按分组字段升序排列。
   - AI 普通聚合：升序、降序均采用统一的次级排序规则。
   - count + rows：Count 相同时，按分组字段升序排列。
   - count + nunique：Count 相同时，按分组字段升序排列。
   - 图表：柱状图和折线图采用相同的排序规则。
   - 最高分组选择：最高统计值并列时，按分组字段升序选择。
   - 页面验证：已通过真实 Streamlit 页面验证统计表、图表及最高分组选择；图表无障碍属性 aria-label 也确认正确。
   - 验证结论：并列值排序规则已统一，相关模块测试通过。

2. **TXT 报告缩进与 TOP 5 排序问题**
   - TOP 5 每一行统一使用 4 个空格缩进。
   - TOP 5 排序统一为统计值降序，统计值相同时按分组字段升序。
   - 使用独立 DataFrame 完成报告生成测试，缩进、并列排序和占比计算均通过。
   - 本次测试未调用 DeepSeek API。

### 当前已知问题与观察

1. **TOP N 截取顺序语义需要产品确认**
   - 当前图表数据先生成 `result_analysis.head(N)`，再按图表排序方向排序。
   - `result_analysis` 本身按统计值降序生成，因此 `TOP N` 实际按默认降序结果截取。
   - 当图表选择“升序排列”时，展示顺序会改变，但选中的仍然是默认降序结果的前 N 组。
   - 该规则已在负数测试中观察到；本轮按既有规则保留，未修改截取逻辑。

2. **报告最高/最低分组名称顺序**
   - `generate_analysis_report()` 按传入统计结果的现有顺序提取并列最高、最低分组名称。
   - 正常页面路径传入的是已排序结果；若直接调用函数并传入未排序结果，名称顺序可能反映输入顺序。
   - 本轮未修改该行为，因为真实页面路径未复现顺序异常。

3. **自动化测试覆盖仍有边界**
   - 未覆盖网络超时、限流、并发会话、长上下文和 API 超时重试。
   - 页面会话 API Key 的完整真实 API 端到端路径尚未单独重跑。
   - 未建立 CI 自动运行机制。

4. **错误处理取舍**
   - API 请求失败、空内容、非法 JSON 会触发 V1.0 降级。
   - JSON 合法但字段或统计方法非法时，会由安全校验拦截，不自动回退 V1.0。这是有意保留的安全边界。
   - 底层 API 异常被包装为 RuntimeError，页面提示不展示详细信息，避免暴露敏感错误细节。

## 9. 测试产物、API Key 安全审计与发布状态

### 9.1 纳入 GitHub 的测试与文档

- `TEST_REPORT.md`
- `README.md`
- `ai/llm_parser.py`
- 6 个项目测试脚本：`test_deepseek.py`、`test_llm_errors.py`、`test_llm_parser.py`、`test_llm_pipeline.py`、`test_security.py`、`test_session_api_key.py`
- `screenshots/` 中最新的 V2.0 展示截图和页面边界提示截图
- `.env.example` 配置模板（仅占位符，不含真实 Key）

大型测试数据集、导出的 CSV / Excel / TXT、临时下载文件以及 `negative_test.csv`、`zero_test.csv` 这类本地测试数据不纳入仓库。

### 9.2 API Key 安全审计

| 检查项 | 结果 |
| --- | --- |
| `.env` 是否命中忽略规则 | `.gitignore:15:.env` |
| `.env` 是否被 Git 跟踪 | 否 |
| `.env` 是否出现在 Git 历史中 | 否 |
| Git 历史中是否存在长格式密钥字符串 | 未发现 |
| 当前项目文件是否存在硬编码密钥 | 未发现 |
| `.env` 本地文件权限 | 仅 SYSTEM、Administrators 和当前登录用户 |
| 页面会话 API Key 是否写入磁盘 | 否，仅保存在 `st.session_state` |
| 页面会话 API Key 是否回显 | 否，输入框为密码类型，保存后清空 |
| 是否在日志或测试报告中输出真实 Key | 否 |

`.env` 仍保留在本地，不会被正常 `git add`、`git commit` 纳入版本库。页面会话 Key 只覆盖 API Key；`DEEPSEEK_BASE_URL` 和 `DEEPSEEK_MODEL` 仍由本地配置提供。

### 9.3 发布状态

- 分支：`main`
- 远程仓库：`https://github.com/Mo3355-NN/DataInsight-AI`
- V2.0 代码、测试脚本、README、本次测试报告和选定截图作为本轮发布内容提交并推送到 GitHub
- 页面版本标识已更新为 `v2.0`
- README 已完整介绍 V2.0 的 DeepSeek 接入、V1.0 回退、API Key 配置、图表边界和测试入口
- `.env` 不包含在发布内容中
- 发布提交的具体哈希以 GitHub `main` 分支最新提交记录为准

## 10. 结论与建议

### 结论

本轮范围内的 V2.0 测试结果是：

- DeepSeek 正常解析通过
- 动态字段识别覆盖四份真实数据集
- 六种聚合分支均通过页面验证
- API 失败时 V1.0 降级通过
- 非法模型指令不会进入执行器
- V1.0 筛选、统计、图表、报告、CSV、Excel、TXT 回归通过
- TOP 10 / TOP 20、饼图正常渲染和三类饼图边界提示通过
- 页面会话级 API Key 设置通过 UI 和 Mock 验证
- API Key 忽略、历史、源码扫描和本地文件权限审计通过
- 原有 V1.0 页面启动正常

V2.0 已完成测试与发布准备，并作为当前版本发布到 GitHub。

### 后续建议

1. 在需要时确认 TOP N 的截取顺序语义，并决定是否将“先按默认降序截取、再按图表排序”调整为“先按当前排序方向取 TOP N”。
2. 如需函数级确定性，可进一步固定报告最高/最低分组名称的并列顺序。
3. 使用真实 DeepSeek API 完整复跑一次“页面会话 Key → 解析 → 执行 → 报告”的端到端链路。
4. 增加 GitHub Actions，自动运行语法、安全和 Mock 异常测试。
5. 补充 API 超时、限流、并发会话和长上下文场景测试。
6. 继续扩展 PDF 报告、在线演示和更多分析方法。
