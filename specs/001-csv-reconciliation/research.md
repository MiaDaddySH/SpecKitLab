# Research: CSV 数据对账

**Date**: 2026-12-08
**Scope**: 为 [spec.md](spec.md) 选择最简单的实现方式，止于设计，不安装依赖或编写业务代码。
本阶段结合官方文档和两项只读研究归纳决策；文档核查不等于已通过运行测试。

## R1. 单进程模块化应用与依赖版本

- **Decision**: Python 3.12；Streamlit 负责界面，标准库负责 CSV 与核心模型，
  Decimal 比较金额，Pandas 仅用于展示，pytest 用于验证。
  设计基线为 Streamlit 1.67.0、Pandas 3.1.2、pytest 9.0.2；
  实现阶段在 Python 3.12 环境解析并锁定完整依赖，执行 `pip check` 与测试后才认定组合兼容。
- **Rationale**: 用户已指定技术栈，不需要另建 Web API、数据库或服务层框架。
  发行元数据均声明支持 Python 3.12；没有额外业务依赖的必要。
- **Alternatives considered**: 前后端分离、数据库持久化、任务队列均超出 MVP；
  不为追求最新版而自动升级基线。
- **Evidence**: [Streamlit 发行元数据](https://pypi.org/project/streamlit/1.67.0/)、
  [Pandas 发行元数据](https://pypi.org/project/pandas/3.1.2/)、
  [pytest 发行元数据](https://pypi.org/project/pytest/9.0.2/)。

## R2. CSV 使用标准库读取，显式校验结构与容量

- **Decision**: 先检查原始字节数，再以 `utf-8-sig`、严格解码和 `newline=''` 读取。
  使用 `csv.reader`，固定逗号、双引号、`doublequote=True`、`skipinitialspace=False`、`strict=True`。
  解析前做轻量引用语法检查，实际分列仍交给标准库。
  表头、空白记录、列数和逻辑记录数分别校验；第 10,001 条必须报错，不用 `nrows` 截断。
- **Rationale**: 需要保留文本、字段内换行、空值与重复表头证据。
  `reader.line_num` 是物理行数，不能充当来源记录序号。
  设计推论：仅设置 strict 无法保证本项目所有输入约束；还需独立验证。
- **Alternatives considered**: `split(',')` 不支持引用字段；直接用字典读取会丢失重复表头证据；
  `pandas.read_csv` 的类型推断、缺失值和空行处理不适合作为本功能的唯一校验入口。
- **Evidence**: [Python 3.12 csv](https://docs.python.org/3.12/library/csv.html)、
  [TextIOWrapper](https://docs.python.org/3.12/library/io.html#io.TextIOWrapper)、
  [UTF-8 BOM](https://docs.python.org/3.12/library/codecs.html#encodings.utf_8_sig)、
  [Pandas read_csv](https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html)。

## R3. 消除隐含字段长度限制

- **Decision**: 在 CSV 模块的一次性初始化中将 `csv.field_size_limit` 至少提升至 5,242,880 字符，
  不降低宿主已有更高配置，也不按请求临时改值后恢复。原始字节上限仍独立限制为 5 MiB。
- **Rationale**: CPython 3.12 默认字段限制为 128 Ki 字符，低于规格允许的单文件容量；
  UTF-8 文件中的单个字段字符数不会大于文件原始字节数。
  该设置为进程级解析配置，不存放任何用户数据。
- **Alternatives considered**: 沿用默认值会误拒绝合法大字段；另加 128 Ki 字符业务上限与规格冲突。
- **Evidence**: [field_size_limit](https://docs.python.org/3.12/library/csv.html#csv.field_size_limit)、
  [CPython 3.12 CSV 实现](https://github.com/python/cpython/blob/3.12/Modules/_csv.c)。
  源码也表明非引用字段内的双引号可能作为普通字符接受，因此引用检查不能只依靠 strict。

## R4. 金额以原始文本和 Decimal 双重表示

- **Decision**: 保留 `amount_raw`；只对解析副本移除两端 U+0020 空格，
  用 `[+-]?[0-9]+(?:\.[0-9]+)?` 做全文匹配，再从字符串构造有限 Decimal。
  数字限定 ASCII 及 CSV 引用拒绝规则已同步到规格 FR-007、FR-004 和 EC-02，不再仅作为设计层默认；不改写或归一化输入原文。
  相等性使用两个有限 Decimal 的直接 `==`，不做差值或金额汇总。
- **Rationale**: 字符串构造保留数字信息；构造及有限数比较无需人为提高 context 精度。
  Decimal 本身还允许指数、特殊值等形式，所以构造成功不能代替格式验证。
- **Alternatives considered**: float、转换到整数分、固定两位小数、`quantize`、`normalize`、
  一元正号或 `compare_total` 都可能引入规格不要求的转换、舍入或表示差异。
- **Evidence**: [Python 3.12 Decimal](https://docs.python.org/3.12/library/decimal.html)。

## R5. Pandas 作为结果展示适配器

- **Decision**: 纯核心使用不可变标准库数据模型及字典匹配；展示层从已验证结果创建显式文本列的 DataFrame。
  不把 Decimal 转成 float，不从显示表反向构造导出，空侧由展示层显示“无记录”。
  明细表只含六列逐条数据，双方文件名及选列在共享上下文各展示一次，避免长字段名重复传输。
  CSV 文件接口仍按独立契约定义，不能从筛选明细表直接导出。
- **Rationale**: 既使用指定的 Pandas，又避免自动类型、NA 识别和界面格式影响业务正确性。
- **Alternatives considered**: Pandas merge 可实现连接，但本规模下标准字典更直接；
  没有必要引入 DataFrame 作为全部模块的公共数据模型。
- **Evidence**: [DataFrame](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.html)、
  [Pandas read_csv](https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html)。

## R6. 会话状态、结果失效和下载

- **Decision**: 输入控件置于 form 外；文件或字段变化时通过回调清除结果和导出字节。
  每次展示与准备下载前再次核对输入签名。文件内容与结果只放当前 `st.session_state`，不做全局数据缓存。
  导出分为“准备 CSV”和“下载 CSV”，准备成功后才提供完整 bytes，下载使用 `on_click='ignore'`。
- **Rationale**: Streamlit 会重新运行脚本，不能把“变量仍存在”当作结果有效的证据。
  签名包含文件角色、文件名、内容摘要和字段选择，避免同名替换及字段变更复用旧结果。
- **Alternatives considered**: 在 form 内延迟提交字段会延迟失效；全局缓存可能跨会话保留数据；
  在下载按钮回调临时计算 CSV 使错误和成功状态不易区分。
- **Evidence**: [Session State](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.session_state)、
  [file_uploader](https://docs.streamlit.io/develop/api-reference/widgets/st.file_uploader)、
  [download_button](https://docs.streamlit.io/develop/api-reference/widgets/st.download_button)。
  上传控件的大小/类型限制不能替代业务校验；已发送给浏览器的文件不能被撤回。

## R7. pytest 分层测试与 UI 验证边界

- **Decision**: pytest 参数化覆盖纯函数；字节流测试无需 Streamlit 进程或磁盘。
  使用 `tmp_path` 验证导出文件可重读；Streamlit AppTest 覆盖控件与重跑流程，
  真实浏览器上传及下载另按 quickstart 手工验收。
- **Rationale**: 核心逻辑可独立测试，UI 测试不替代真实浏览器文件传输验证。
  当前 AppTest 已支持 FileUploader 和 DownloadButton，不能沿用“均不支持”的旧假设。
  金额验证测试核对原文及 Decimal 构造；金额分类测试必须在低 context 精度下调用真实 reconcile，断言相等与低位不同两种结果。
- **Alternatives considered**: 本阶段不增加浏览器自动化框架、测试数据库或额外测试插件。
- **Evidence**: [pytest 参数化](https://docs.pytest.org/en/stable/how-to/parametrize.html)、
  [tmp_path](https://docs.pytest.org/en/stable/how-to/tmp_path.html)、
  [AppTest 元素](https://docs.streamlit.io/develop/api-reference/app-testing/testing-element-classes)、
  [Streamlit 2026 发布记录](https://docs.streamlit.io/develop/quick-reference/release-notes/2026)。
  选定基线覆盖 1.56 增加的上传测试能力及 1.59 增加的下载控件测试能力。

## R8. 导出容量采用可调整的运行参数

- **Decision**: 按用户确认采用“容量不足时调大上限”的方案；默认 64 MiB，
  `DATAMATCH_EXPORT_MAX_MIB` 可设为正整数 MiB。应用解析配置并显式传入纯导出函数，
  不新增输入字段长度限制、设置页面、磁盘持久化或额外服务。
- **Rationale**: 保持既定输入范围，以小型 MVP 的可配置资源边界处理元数据重复导致的导出膨胀。
  按最终 UTF-8/QUOTE_ALL/CRLF 格式先准确计量，超限前不构造完整输出；
  共享元数据计量结果复用，合法输出才逐行写字节缓冲区。
- **Alternatives considered**: 固定不可调整的导出上限不符合用户偏好；
  为文件名/列名另设长度上限会缩小输入范围；新增流式服务或文件存储超出当前 MVP 所需。
- **Validation**: 大小等于上限、超过一字节、配置提高后允许、更低配置及非法配置、
  长字段名膨胀拒绝均已由 T029、T031–T033、T035 验收；实际结果见 [validation.md](validation.md)。

## 研究出口

所有设计决策已明确，无待澄清的架构问题。下一步产物为数据模型、模块/CSV/UI 契约及验证指南。
依赖安装、运行时兼容测试和业务代码均属于后续实现，不是本研究已完成的工作。
