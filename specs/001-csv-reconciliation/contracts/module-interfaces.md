# Module Interfaces: CSV 数据对账

这是进程内模块契约，不是 HTTP API，也不引入服务框架。类型定义见 [data-model.md](../data-model.md)。
表中签名仅作接口设计，不包含函数体或实现代码。

## 依赖边界

- `models` 仅依赖标准库；`csv_io`、`validation`、`reconciliation`、`app_state` 依赖模型及标准库。
- `presentation` 依赖模型与 Pandas；只有 `app.py` 导入 Streamlit 并编排处理链。
- 核心函数不接受 UploadedFile、DataFrame 或 session_state，不读写用户文件，不进行网络请求。
- 不建立仓储、基类服务、插件系统或依赖注入容器。

## 函数契约

| 模块及概念签名 | 输入与成功结果 | 失败与副作用 |
| --- | --- | --- |
| `csv_io.parse_csv(data: bytes, role: FileRole, filename: str) -> ParsedCsv` | 检查字节、编码、引用结构、表头、行宽与逻辑记录数；全部正确返回原始字符串记录 | 输入错误抛 InputValidationError；不截断、不落盘；唯一进程级设置是初始化 CSV 字段长度限额 |
| `validation.validate_file(parsed: ParsedCsv, selection: Selection) -> ValidatedFile` | 两个列名精确存在且不同；全部记录的标识非空唯一、金额合规且有限；返回包含原文及 Decimal 的不可变模型 | 任一失败不返回部分记录；错误定位到输入角色/文件/记录/字段 |
| `reconciliation.reconcile(file1: ValidatedFile, file2: ValidatedFile) -> ReconciliationResult` | 前置：角色分别为 file1/file2，输入已完整验证；按原始键连接，直接比较 Decimal，计算四类及统计 | 不依赖 Streamlit/Pandas；不改输入；内部不变量失败应显式报错，不能伪装成零结果 |
| `csv_io.export_csv(result: ReconciliationResult, *, max_bytes: int) -> bytes` | 显式接收正整数字节上限，先按 CSV 契约准确计量；不超限才序列化完整 UTF-8 bytes，零记录仍有表头 | 无外部 I/O；超限用 EXPORT_LIMIT，配置或序列化失败用 ExportError；不生成超限完整输出，不发布部分 bytes |
| `presentation.to_dataframe(result: ReconciliationResult, category: Category 或 None) -> DataFrame` | 只读六列文本视图：key、category、file1_record_number、file1_amount_raw、file2_record_number、file2_amount_raw；None 表示全部；双方文件名及选列由界面在共享上下文各展示一次 | 不逐行重复长元数据，不重新比较金额、不反向改变结果，不将 Decimal 转 float；空表保留六列定义 |
| `app_state.parse_export_limit(raw: str 或 None) -> int` | 解析运行环境的正整数 ASCII MiB 字符串为字节数；None 返回 67,108,864；空串、零、负数及非法格式均拒绝 | 纯函数不读取环境；非法值抛携带 CONFIG_INVALID 的 ExportError，界面禁用导出并提示修正，不影响对账 |
| `app_state.make_signature(source1, selection1, source2, selection2) -> InputSignature` | 按角色固定顺序组成两侧文件名/内容摘要/选择的不可变签名 | 不导入 Streamlit，不依赖可变上传流当前位置 |
| `app_state.invalidate(state: AppState) -> AppState` | 返回清除结果/结果签名/导出 bytes/导出签名及旧错误的新状态 | 不变更输入文件；输入变化触发，文件替换的解析/列重置由 app.py 同时处理 |
| `app_state.is_current(state: AppState, signature: InputSignature) -> bool` | 只有结果存在且结果签名等于当前签名才为真；空结果仍视为存在 | 无副作用；导出还需独立核对导出签名 |

## 输入读取与验证顺序

1. `app.py` 从当前上传对象得到不可变 bytes；预检查可读取性，失败保留文件角色与名称。
2. 每侧 `parse_csv` 先检查字节限额，再严格解码和引用语法，最后结构与记录数量检查。
3. 两侧结构正确后展示表头；不对表头做 strip/重命名/类型转换。
4. 用户点击对账后两侧调用 `validate_file`；任何异常立刻终止本次运行，不提交任何新结果。
5. 两侧全部成功才调用 `reconcile`，验证总数和两侧记录数关系，再一次提交成功结果。

不要求一次列出全部错误；输入校验按文件一、文件二顺序，文件内按来源顺序报告首错。
物理行号仅为诊断信息；逻辑记录序号为追溯字段。

## 结构化错误码

| code | 典型场景 | 必需定位 |
| --- | --- | --- |
| INPUT_MISSING | 文件或选择不完整 | 缺少的文件角色或选择项 |
| READ_ERROR | 上传内容不可读取 | 可获得的角色、文件名 |
| SIZE_LIMIT | 原始文件超过 5,242,880 字节 | 角色、文件名、上限及已知大小 |
| ENCODING_ERROR | UTF-8 严格解码失败 | 角色、文件名；可用时字节位置 |
| CSV_SYNTAX | 引用结构、行终止符不合法 | 角色、文件名；可用时记录/物理位置 |
| HEADER_INVALID | 无表头、空白名称或重复名称 | 角色、文件名、可定位的表头字段 |
| ROW_INVALID | 空白数据记录或列数不符 | 角色、文件名、逻辑记录序号 |
| ROW_LIMIT | 第 10,001 条数据记录 | 角色、文件名、记录序号与上限 |
| SELECTION_INVALID | 列名不存在或两列相同 | 角色、文件名、字段选择 |
| KEY_EMPTY | 标识为空或全部空白 | 角色、文件名、记录序号、字段 |
| KEY_DUPLICATE | 文件内重复标识 | 角色、文件名、首次及重复记录序号、字段 |
| AMOUNT_INVALID | 非合规文本或非有限金额 | 角色、文件名、记录序号、字段 |
| PROCESSING_ERROR | 非预期计算/不变量失败 | 可获得的上下文和明确失败消息 |
| CONFIG_INVALID | DATAMATCH_EXPORT_MAX_MIB 不是正整数 ASCII MiB 值 | 配置名、允许格式及修正方法 |
| EXPORT_LIMIT | 预计最终 CSV 超过当前字节上限 | 当前上限、预计大小及调整运行配置后重试的提示 |
| EXPORT_ERROR | CSV 序列化/准备失败 | 当前有效结果对应的文件角色和名称，失败原因 |

预计错误展示面向用户的中文消息，不将内部异常对象直接当作成功值。
CSV 生成与应用下载入口失败属于应用错误；浏览器传输及本地保存由浏览器反馈，不能伪造其成功状态。
应用边界捕获非预期异常并清除本次结果，提供明确失败说明；开发诊断可记录错误码/异常类型，
不主动记录 CSV 全文、金额明细或上传 bytes。导出失败不破坏仍有效的对账结果，可重试。

## 状态一致性约束

- 任何展示和下载入口都不能仅检查“结果非空列表”；应检查成功结果对象存在及签名匹配。
- 准备导出时由完整 ReconciliationResult 生成，不能从筛选表导出。
- CSV bytes 完全生成后才能绑定下载控件。旧 bytes 在输入变化、导出失败或导出配置变更时必须清除。
- 容量预检和序列化必须共享同一个逻辑行投影与固定 CSV 方言；不要计量一个格式却输出另一个格式。
- 文件移除或替换首先清除旧解析对象与该侧选择，不能让旧列名意外应用到新文件。
