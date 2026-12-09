# Data Model: CSV 数据对账

本文件定义内存模型，不生成数据库表或持久化方案。参见 [spec.md](spec.md) 与
[模块契约](contracts/module-interfaces.md)。以下为类型与约束说明，不包含实现代码。

## 1. 基础类型

| 类型 | 定义 |
| --- | --- |
| FileRole | `file1` 或 `file2`，以角色区分同名文件 |
| Category | `matched`、`amount_mismatch`、`only_file1`、`only_file2` |
| RecordNumber | 从 1 起的逻辑数据记录序号；不含表头，不是物理行号 |
| Key | 原始 CSV 字段文本，非空且不全为空白，保留前导零、大小写及非全空白文本中的空白 |
| AmountRaw | CSV 解析后的原始金额字段文本，完整保留 |
| AmountValue | 从合规文本构造的有限 `Decimal`，仅用于相等比较 |

模型优先使用标准库 `dataclass(frozen=True, slots=True)`、`Enum`、tuple；
不使用 DataFrame 或 Streamlit 对象作为模块公共模型。元组内部也仅放不可变对象。

## 2. Source 与 ParsedCsv

| 实体 | 字段 | 约束 |
| --- | --- | --- |
| Source | role: FileRole；filename: str；size_bytes: int；content_sha256: str | 原始 bytes 的大小及摘要；文件名仅显示，不作为磁盘路径 |
| RawRow | record_number: int；cells: tuple[str, ...] | 与表头等宽；保留原始字段文本；不跳过空白记录 |
| ParsedCsv | source: Source；headers: tuple[str, ...]；rows: tuple[RawRow, ...] | 表头非空、名称不全为空白且无精确重复；数据记录数最多 10,000 |

上传字节由会话持有，解析函数不修改输入。`ParsedCsv` 不再次复制 bytes。
`size_bytes <= 5,242,880`，包含 BOM、表头、所有数据及行终止符；正好达到上限允许。
空 bytes 或缺少有效表头失败；只有有效表头可产生空 rows。
表头只对空白性使用 Unicode 空白判断，其余名称原样保留、不裁剪或自动改名；重复性按精确文本判断。

## 3. Selection 与 ValidatedFile

| 实体 | 字段 | 约束 |
| --- | --- | --- |
| Selection | id_field: str；amount_field: str | 精确匹配本文件表头中的两个不同名称 |
| ValidatedRecord | record_number: int；key: str；amount_raw: str；amount_value: Decimal | 同一文件内 key 唯一；金额格式合规且有限 |
| ValidatedFile | source: Source；selection: Selection；records: tuple[ValidatedRecord, ...] | 验证全部成功才返回；保留输入顺序 |

- 标识与表头的“全空白”使用 `str.isspace()` 语义；空串也拒绝。对合法标识不做 strip、casefold 或 Unicode 归一化。
- 金额仅移除解析副本两端 U+0020，接受 ASCII 语法 `[+-]?[0-9]+(?:\.[0-9]+)?`。
  不接受制表符、指数、千位分隔、货币符号、下划线、特殊值、全角数字、`.5` 或 `1.`。
  该字符集合与拒绝规则由规格 FR-007 明确规定，不增加清洗规则。
- 直接从合规字符串创建 Decimal 并检查有限性。`10 == 10.00`，`-0 == 0`；
  无两位小数上限、无固定有效位上限，允许范围受文件大小限制。
- 不使用 float、算术求差、量化或规范化；即使当前 Decimal context 精度较低，分类也不能改变。
- 重复标识错误至少包含首次出现及再次出现的来源记录序号。

## 4. ResultRow、Summary 与 ReconciliationResult

| 实体 | 字段 | 约束 |
| --- | --- | --- |
| ResultRow | key: str；category: Category；file1_record: ValidatedRecord 或 None；file2_record: ValidatedRecord 或 None | 必须至少一侧存在；存在侧 key 必须与结果 key 相同 |
| Summary | matched: int；amount_mismatch: int；only_file1: int；only_file2: int；total: 派生 int | 四类均显式存在、均非负 |
| ReconciliationResult | file1: ValidatedFile；file2: ValidatedFile；rows: tuple[ResultRow, ...]；summary: Summary | 两侧角色正确；每个并集 key 恰好出现一次 |

结果引用不可变已验证记录，不重复复制金额/来源。Pandas 表、筛选视图和 CSV bytes 均为派生产物，
不能成为结果真实性的来源。明细表只含 key、category、双方 record_number 和 amount_raw；
文件名及 Selection 作为共享明细上下文各展示一次，不能按结果行复制长元数据用于界面传输。
即使 rows 为空，结果仍是成功结果，不能用记录列表真假值判断成功。

分类不变量：

| 条件 | category |
| --- | --- |
| 两侧存在且有限 Decimal 数值相等 | matched |
| 两侧存在且数值不等 | amount_mismatch |
| 仅文件一存在 | only_file1 |
| 仅文件二存在 | only_file2 |

计数不变量：四类之和 = total = key 并集大小；
matched + amount_mismatch + only_file1 = 文件一记录数；
matched + amount_mismatch + only_file2 = 文件二记录数。
匹配采用字典索引，按文件一输入顺序输出其结果，再按文件二顺序补入独有记录，
这只是稳定的实现选择，不增加用户可配置排序要求。

## 5. ErrorIssue 与处理失败

结构化字段：`code`、`message`、`role`（可选）、`filename`（可选）、
`record_numbers`（tuple，可空）、`field`（可空）、`physical_line`（可选诊断）。
可定位的文件/记录/字段必须提供；表头错误不虚构数据记录 0。
预计输入错误通过 `InputValidationError(issue)` 抛出；导出配置、容量及序列化错误通过 `ExportError(issue)`。
导出限额是运行配置，不是输入记录、金额或字段名的新约束；不增加实体字段。
未设置时采用 64 MiB，超限只使本次导出失败，已有 ReconciliationResult 保持有效。
错误码与函数失败语义在 [模块契约](contracts/module-interfaces.md) 中列出。

只报告首个明确错误即可。解析和验证不得返回“成功部分 + 被跳过行”；
应用边界可将未预期异常转换为明确的处理失败状态，不能用空结果代替失败。

## 6. 会话状态与失效

`InputSignature` 是两侧（按角色固定顺序）的文件名、内容 SHA-256、字段选择组成的不可变元组。
摘要用于识别本次输入，不是认证凭据。相同文件名但不同内容必须产生不同签名。

`AppState` 仅包含当前解析输入、字段选择、当前签名、成功结果/结果签名、导出 bytes/导出签名、
输入处理错误及导出错误；不保存历史结果列表。该状态只放当前 Streamlit session。

| 事件 | 状态变化 |
| --- | --- |
| 上传不足或选择不完整 | 等待输入；无有效结果或下载 |
| 两侧结构和选择就绪 | 可发起对账；尚无成功结果 |
| 点击对账 | 先清除旧结果及导出，验证全部记录后同步计算 |
| 对账成功且计数不变量成立 | 一次发布结果及其签名；允许查看及准备导出 |
| 输入或计算失败 | 清除结果及导出，显示明确错误，允许修正重试 |
| 任一上传替换/清空或字段改变 | 立即清除结果/导出；文件变化还清除该侧列选择及解析数据 |
| 导出失败 | 清除导出 bytes，保留当前有效结果，展示导出错误并允许重试 |
| 导出成功 | 发布完整 bytes 及匹配签名；允许下载 |

任何明细、导出准备及下载控件渲染前都必须核对结果签名与当前签名。
已下载到浏览器的文件不受后续会话失效控制。
