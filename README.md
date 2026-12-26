# DataInsight AI

**Intelligent Data Analysis Platform | 智能数据分析平台**

**当前版本：V2.0**

[GitHub 仓库](https://github.com/Mo3355-NN/DataInsight-AI) · [完整测试报告](TEST_REPORT.md)

DataInsight AI 是一个基于 Python、Pandas 和 Streamlit 开发的交互式数据分析平台。用户可以上传 Excel 或 CSV 文件，完成数据质量检查、条件筛选、分组统计、图表分析、自动报告生成与结果导出。

V2.0 在 V1.0 的规则解析器之上增加了 **DeepSeek 语义解析增强层**：大语言模型负责理解自然语言意图并映射到字段、统计方法和排序参数，Python 负责安全校验与实际执行。V1.0 规则解析器仍然保留，作为 API 不可用时的回退路径。

> 设计原则：用户输入和模型输出都不会被直接当作代码执行。模型只生成受控 JSON 指令，字段、统计方法、排序方向、TOP N 和计数模式必须经过校验。

## 一、V2.0 主要更新

- **DeepSeek 可选增强解析**：支持把中文分析需求转换为结构化 JSON 指令。
- **Python 安全边界**：指令校验器限制可用的分组字段、统计字段、聚合方法、排序方向、TOP N 和计数模式。
- **自动回退**：API 请求失败、响应为空、非法 JSON 或非对象 JSON 会回退到 V1.0 规则解析器。
- **严格的拒绝策略**：模型返回合法 JSON 但字段或聚合方式不合法时，安全校验器直接拦截，不自动回退 V1.0。
- **页面会话级 API Key**：可以在 AI 分析页面临时输入 Key，仅保存在当前 Streamlit 会话中。
- **统一并列排序**：手动分组、AI 普通聚合、两种计数模式、图表和最高分组选择均使用“统计值按指定方向排序，统计值相同时按分组字段升序”的规则。
- **报表和导出完善**：TXT、CSV、Excel 均经过实际页面和文件内容校验。

## 二、核心功能

### 1. 数据上传与预览

- 支持 `.xlsx`、`.xls` 和 `.csv` 文件上传。
- 自动展示数据行数、字段数量、数据完整率、重复记录数。
- 展示上传数据的前 10 行、字段类型和缺失值信息。

### 2. 数据质量分析

- 检测各字段缺失值数量和比例。
- 统计重复数据。
- 计算数据完整率并给出质量评价。
- 以图表展示缺失值分布。

### 3. 数据筛选

- 支持单条件筛选。
- 支持动态添加、删除多条件。
- 支持 `AND` / `OR` 条件关系。
- 支持文本、数值和日期字段比较。
- 支持筛选结果导出为 CSV。

### 4. 分组统计

- 支持按任意字段分组。
- 支持 `sum`、`mean`、`count`、`max`、`min`。
- 支持 `count + rows` 和 `count + nunique` 两种计数模式。
- 支持 TOP N 展示和稳定排序。
- Online Retail 场景下会按需派生 `Sales = Quantity × UnitPrice`，但不会改变原始数据质量统计的 8 个字段。

### 5. 数据可视化

- 支持柱状图、折线图和饼图。
- 支持全部数据、TOP 10、TOP 20 显示范围。
- 图表按统计值排序，相同统计值时按分组字段升序。
- 折线图包含数据点标记。
- 饼图在以下情况会阻止渲染并给出提示：
  - 分类数量超过 20 个；
  - 统计值存在负数；
  - 统计值全部为 0。

> 显示范围只控制图表数据，统计表仍保留完整分组结果。例如 TOP 10 图表显示 10 个国家，但统计表仍保留 38 组。

### 6. AI 分析

- AI 标签页支持中文自然语言需求。
- 优先调用 DeepSeek 解析需求。
- API Key 可通过 `.env` 或页面当前会话输入提供。
- 解析结果会展示字段、统计方法、排序方向和 TOP N。
- 结果支持表格、图表、自动分析报告和 CSV / Excel 导出。
- 需求缺少分组字段或字段名时，会提示重新描述，不执行不合法指令。

示例需求：

```text
按国家统计销售额总和，降序排列，取前10名
```

```text
按国家统计销量（Quantity）最少的，升序排列，取前10名
```

### 7. 自动分析报告

- 自动识别最高值、最低值及对应分组。
- 计算最高值与最低值的差值。
- 计算各分组的平均值。
- 生成 TOP 5 排名及占比。
- 报告使用完整统计结果，而不是只使用图表展示的 TOP N。
- 正确展示 TOP 5 之外的分组数量。
- 支持 TXT 报告下载。

### 8. 导出

- CSV：UTF-8 BOM 编码，适合 Excel 直接打开。
- Excel：使用 `openpyxl` 导出。
- TXT：使用 UTF-8 BOM 编码导出分析报告。
- 导出数据与页面统计结果一致。

## 三、AI 分析流程与安全边界

```text
用户输入自然语言
        ↓
读取当前 DataFrame 的字段名和数据类型（不发送原始数据行）
        ↓
DeepSeek 返回 JSON 分析指令
        ↓
validate_analysis_instruction()
        ↓
execute_analysis_instruction()
        ↓
Pandas 分组统计
        ↓
页面表格、图表、报告与导出
```

异常处理原则：

| 场景 | 处理方式 |
| --- | --- |
| API 请求失败 | 回退到 V1.0 规则解析器 |
| 模型返回空内容 | 回退到 V1.0 规则解析器 |
| 模型返回非法 JSON | 回退到 V1.0 规则解析器 |
| 模型返回 JSON 数组而非对象 | 回退到 V1.0 规则解析器 |
| 模型返回合法 JSON，但字段不存在 | 安全校验器拦截，不自动回退 |
| 模型返回不支持的统计方法 | 安全校验器拦截，不自动回退 |
| 向执行器直接传入非法指令 | 执行器拒绝执行 |

系统不使用 `eval`、`exec` 或动态代码执行。DeepSeek 不会直接操作 DataFrame，也不会接触原始数据行。

## 四、API Key 配置

### 方式一：本地 `.env`（默认）

复制配置模板：

```powershell
Copy-Item .env.example .env
```

在 `.env` 中填写：

```text
DEEPSEEK_API_KEY=your_deepseek_api_key_here
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-flash
```

`.env` 已被 `.gitignore` 忽略，不会提交到 Git。请不要把真实 Key 写进源代码、README 或测试文件。

### 方式二：页面会话输入（临时）

启动页面后，进入 **AI 分析** 标签页，展开：

```text
DeepSeek API 设置（可选，仅当前会话）
```

- 输入框为密码类型，保存后不会回显。
- Key 仅保存在当前 Streamlit 会话内存中，不写入 `.env` 或日志。
- 保存后输入框自动清空。
- 可点击“清除当前会话 API Key”恢复使用 `.env`。
- 页面输入只覆盖 API Key；`DEEPSEEK_BASE_URL` 和 `DEEPSEEK_MODEL` 仍需在 `.env` 中配置。

> 页面输入的 Key 会经过浏览器和 Streamlit 服务端后再发送给 DeepSeek，因此只建议在本地可信环境或 HTTPS 部署中使用。不要在公共电脑或公开演示环境中输入个人 Key。

### 密钥保护检查

- `.env` 命中 `.gitignore` 规则。
- `git ls-files -- .env` 无输出，确认未被 Git 跟踪。
- Git 历史中未发现 `.env` 或长格式密钥字符串。
- 源码和测试脚本中未发现硬编码的真实 API Key。
- `.env` 文件权限仅授权给 SYSTEM、Administrators 和当前 Windows 用户。

## 五、技术栈与开发环境

| 技术 | 用途 |
| --- | --- |
| Python | 项目主要开发语言 |
| Streamlit | 交互式 Web 数据分析界面 |
| Pandas | 数据读取、筛选、分组与统计 |
| Plotly | 交互式图表 |
| openpyxl | `.xlsx` 处理与 Excel 导出 |
| xlrd | `.xls` 文件读取 |
| openai | OpenAI 兼容的 DeepSeek API 客户端 |
| python-dotenv | 读取本地 `.env` 配置 |

本地开发环境：

- 操作系统：Windows
- Python：3.14.6
- Streamlit：1.68.0
- Pandas：3.1.2
- Plotly：7.2.0
- DeepSeek 模型：`deepseek-flash`

## 六、项目目录结构

```text
DataInsight-AI/
│
├── ai/
│   ├── llm_parser.py            # DeepSeek 语义解析器
│   ├── instruction_parser.py    # 分析指令校验
│   └── instruction_executor.py  # 分析指令执行
│
├── core/
│   ├── data_quality.py          # 数据质量分析
│   ├── data_filter.py           # 数据筛选
│   ├── data_analysis.py         # 分组统计
│   └── report_generator.py      # 自动分析报告
│
├── screenshots/                 # README 功能截图
├── .streamlit/
│   └── config.toml              # 浅色 / 深色主题配置
│
├── main.py                      # Streamlit 入口
├── requirements.txt             # 项目依赖
├── .env.example                 # 环境变量模板
├── .gitignore                   # Git 忽略规则
├── TEST_REPORT.md               # 完整测试报告
├── test_deepseek.py             # DeepSeek 连通性测试
├── test_llm_parser.py           # 语义解析测试
├── test_llm_pipeline.py         # 自然语言到执行链路测试
├── test_llm_errors.py           # API 异常 Mock 测试
├── test_session_api_key.py      # 会话级 API Key 覆盖测试
├── test_security.py             # 安全边界测试
└── README.md
```

`app/`、`data/`、`outputs/`、`tests/` 和 `utils/` 目前保留为扩展目录。

## 七、安装与运行

### 1. 克隆项目

```powershell
git clone https://github.com/Mo3355-NN/DataInsight-AI.git
cd DataInsight-AI
```

### 2. 创建并激活 Python 虚拟环境

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. 安装依赖

```powershell
pip install -r requirements.txt
```

### 4. 配置 DeepSeek

复制 `.env.example` 为 `.env`，并填入自己的 API Key、服务地址和模型名称。

即使使用页面会话 Key，`DEEPSEEK_BASE_URL` 和 `DEEPSEEK_MODEL` 仍需要从 `.env` 读取。

### 5. 启动页面

```powershell
streamlit run main.py
```

打开：

```text
http://localhost:8501
```

## 八、使用说明

1. 上传 Excel 或 CSV 文件。
2. 在“数据概览”查看预览、字段类型和数据质量。
3. 在“数据筛选”设置单条件或多条件筛选。
4. 在“分组统计”选择分组字段、数值字段和统计方法。
5. 切换柱状图、折线图或饼图，并设置显示范围与排序方式。
6. 在“AI 分析”输入中文需求，或先设置当前会话 API Key。
7. 查看分析结果、图表和自动分析报告。
8. 下载 CSV、Excel 或 TXT 文件。

## 九、功能展示

### 9.1 项目首页（V2.0）

![DataInsight AI 首页（V2.0）](screenshots/01_home.png)

### 9.2 数据概览与质量检测

![数据概览与质量检测](screenshots/02_data_quality.png)

### 9.3 多条件数据筛选

![多条件数据筛选](screenshots/03_data_filter.png)

### 9.4 分组统计与可视化

![分组统计与可视化](screenshots/04_data_analysis.png)

### 9.5 AI 分析结果（DeepSeek V2.0）

![AI 分析结果（DeepSeek V2.0）](screenshots/05_ai_analysis.png)

### 9.6 页面会话级 API Key 设置

![页面会话级 API Key 设置](screenshots/07_api_key_settings.png)

### 9.7 图表边界提示

![负数统计值触发饼图提示](screenshots/08_chart_negative_guard.png)

### 9.8 深色主题

![深色主题数据预览](screenshots/06_dark_theme.png)

可在右上角菜单 **Settings → Theme** 中切换主题。

## 十、测试与质量

完整测试记录、测试环境、数据和边界说明见：

**[TEST_REPORT.md](TEST_REPORT.md)**

测试覆盖包括：

- Python 语法编译
- 安全边界测试
- DeepSeek API 异常 Mock 测试
- DeepSeek 真实 API 正常解析
- API 失败时 V1.0 自动降级
- 四份真实数据集页面测试
- 六种聚合分支
- 多条件 AND / OR 筛选
- 分组统计、图表、报告与导出
- 并列排序、TOP 10 / TOP 20、饼图正常与异常提示
- API Key 忽略、跟踪状态、历史记录、源码硬编码扫描和文件权限检查

### 只检查本地逻辑的安全测试

```powershell
.\.venv\Scripts\python.exe test_security.py
.\.venv\Scripts\python.exe test_llm_errors.py
.\.venv\Scripts\python.exe test_session_api_key.py
```

### 需要真实 DeepSeek API 的测试

以下脚本会发起真实 API 请求，需要先配置 `.env`：

```powershell
.\.venv\Scripts\python.exe test_deepseek.py
.\.venv\Scripts\python.exe test_llm_parser.py
.\.venv\Scripts\python.exe test_llm_pipeline.py
```

### 语法编译

```powershell
.\.venv\Scripts\python.exe -m compileall -q ai core main.py test_deepseek.py test_llm_errors.py test_llm_parser.py test_llm_pipeline.py test_security.py test_session_api_key.py
```

## 十一、已知限制与后续方向

### 已知限制

- DeepSeek 需要完整的需求描述。仅写“销量最少的”而不说明分组字段和统计指标时，规则解析器无法猜测分组字段，模型也可能无法生成可用指令。
- 当前提示词中，模型返回合法 JSON 但字段或统计方法不合法时会被安全校验拦截，不会自动回退到 V1.0。
- `TOP 10 / TOP 20` 目前从默认降序的完整结果中截取。图表排序方向只影响已选数据的展示顺序；例如“最小 UnitPrice + TOP 20 + 升序”，仍先截取默认降序结果的前 20 组。该语义如需调整，应在产品规则层面确认。
- 报告生成器中的最高、最低分组名称列表按传入结果的现有顺序提取；真实页面在调用前已经完成统一排序。
- 当前没有 CI 自动运行机制。
- 页面临时会话 Key 的完整真实 API 链路尚未单独做端到端测试；真实 API 正常路径和页面 Key 的覆盖顺序已分别验证。
- 尚未覆盖高并发访问、API 限流、网络超时重试等场景。

### 后续方向

- 增加 GitHub Actions，自动执行安全测试和 Mock 测试。
- 增加更多分析方法和图表类型。
- 支持 PDF 分析报告。
- 部署在线演示版本。
- 进一步优化大数据集加载与展示性能。

## 十二、作者与项目说明

- 作者：瑞小唯
- GitHub：<https://github.com/Mo3355-NN>
- 当前版本：V2.0
- 项目定位：个人数据分析与 AI 应用实践项目

本项目用于学习、实践和作品展示，欢迎提出问题和改进建议。
