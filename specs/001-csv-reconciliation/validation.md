# DataMatch Lite 实现验收记录

**记录日期**：2026-12-09（Europe/Berlin）
**状态**：T001–T040 全部完成；自动化验证、真实浏览器基准流程及输入容量边界均通过。T037 已完成最终规格符合性复核。

## 环境与运行结果

- 根目录：`/Users/yuangang/PycharmProjects/SpecKitLab`。
- macOS 26.7.3，arm64；Python 3.12.16，项目内 `.venv`。
- Streamlit 1.67.0、Pandas 3.1.2、pytest 9.0.2；直接与传递依赖固定于根目录 `requirements.txt`。
- Python 3.12 运行时及虚拟环境保留在本地，`.python/`、`.venv/`、缓存已加入忽略规则；不提交运行时或大 CSV 样例。

从仓库根执行的最终结果：

```text
$ .venv/bin/python -m pip check
No broken requirements found.

$ .venv/bin/python -m pytest -q
........................................................................ [ 48%]
........................................................................ [ 96%]
.....                                                                    [100%]
149 passed in 5.47s

$ .venv/bin/python -m pytest tests/unit/test_reconciliation.py::test_real_algorithm_is_precision_independent -q
....                                                                     [100%]
4 passed in 0.01s
```

三个命令退出码均为 0。pip 对用户缓存目录不可写给出提示，禁用缓存后完成依赖检查，无依赖冲突。
本地 Streamlit 服务于 2026-12-09 成功绑定 `127.0.0.1:8501`；下文另记真实 Safari 交互与磁盘文件核验。

开发采用各故事先测试、后实现的顺序，最初核心测试针对未实现函数出现预期失败，完成实现后回归通过。
本记录的通过数来自最终实际执行，不将测试收集、依赖安装或函数存在当作业务通过。

## 需求与自动化证据

下表文件路径相对仓库根。所有列出的自动化测试均包含在上述 149 项通过结果中。
AppTest 检验正常控件值和重跑，不证明浏览器已将文件保存到磁盘。

| 需求 | 验证证据 |
| --- | --- |
| FR-001–FR-003 双文件及选列 | `tests/ui/test_summary.py`、`tests/unit/test_validation_errors.py`；独立列名、缺少或相同字段阻止执行 |
| FR-004–FR-005 CSV 及输入容量 | `tests/unit/test_csv_io.py`、`test_csv_errors.py`、`tests/integration/test_capacity.py`；UTF-8/BOM、结构、合法引用、记录及字节边界 |
| FR-006 唯一原文标识 | `tests/unit/test_validation.py`、`test_validation_errors.py`；空白及重复拒绝，重复包含来源序号 |
| FR-007 精确金额 | `tests/unit/test_validation.py`、`test_validation_errors.py`、`test_reconciliation.py`；ASCII 语法、原文保留及低精度 context 下的真实分类 |
| FR-008–FR-009 四类及计数 | `tests/unit/test_reconciliation.py`、`tests/integration/test_reconciliation_flow.py`、`tests/ui/test_summary.py`；四类各 1、集合边界、三项计数关系 |
| FR-010 明细与来源 | `tests/unit/test_presentation.py`、`tests/ui/test_details.py`；六列文本、共享双方来源、缺失侧、空类别、只读筛选 |
| FR-011–FR-012 完整导出及恢复 | `tests/unit/test_csv_export.py`、`test_export_config.py`、`tests/integration/test_csv_roundtrip.py`、`tests/ui/test_export.py`；12 列、UTF-8/QUOTE_ALL/CRLF、完整导出、错误重试、容量预检 |
| FR-013 明确错误、无部分成功 | `tests/unit/test_csv_errors.py`、`test_validation_errors.py`、`tests/ui/test_errors_and_state.py`、`test_export.py`；错误码、定位、处理失败清空成功结果、导出失败保留对账 |
| FR-014 旧结果及下载失效 | `tests/unit/test_app_state.py`、`tests/ui/test_errors_and_state.py`、`test_export.py`；内容/角色/名称/字段签名，以及已准备下载后的清空、同名替换、标识列/金额列变更 |
| FR-015 原输入及追溯 | `tests/integration/test_csv_roundtrip.py`、`test_reconciliation_flow.py`；磁盘临时文件往返、来源序号及原文不变、重复运行确定性 |
| SC-001 | 基准摘要、明细、导出测试：4 个标识、四类各 1；Safari 页面及下载 CSV 复核通过 |
| SC-002 | 集合与计数不变量、双侧各 10,000 条且各 5 MiB 的 20,000 条完整导出通过 |
| SC-003 | CSV、标识、金额、选列及容量错误测试通过；结构正确的空结果及边界值有效 |
| SC-004 | 原文、来源及当前限额内 12 列导出重读通过；Safari 实际下载文件逐字段核验通过 |
| SC-005 | AppTest 完整控件流程及 Safari 基准上传、选列、对账、筛选、下载流程通过 |
| SC-006 | 输入更改后立即移除统计、明细和旧下载，修正错误可重新执行；Safari 改列与替换文件复核通过 |

架构约束由 `tests/unit/test_dependency_boundaries.py` 验证：公共模型、读取、验证、对账及状态模块只使用标准库和模型，不依赖 Streamlit 或 Pandas；仅展示层使用 Pandas，仅应用入口依赖 Streamlit。未加入数据库、独立 API、微服务或范围外业务。

## Quickstart 验收矩阵对应

| 场景 | 自动化位置及结果 |
| --- | --- |
| V1 基准 | `test_reconciliation_flow.py`、`test_summary.py`、`test_details.py`、`test_export.py`：通过 |
| V2 集合边界 | `test_reconciliation.py`、`test_summary.py`、`test_csv_export.py`：通过 |
| V3 金额数值 | `test_validation.py`、`test_reconciliation.py`：通过 |
| V4 低精度真实分类 | `test_reconciliation.py::test_real_algorithm_is_precision_independent`：4 个参数通过；prec=3 下直接调用 reconcile，超 28 位相等/不等及 -0 等分类与默认一致 |
| V5 原文标识 | `test_validation.py`、`test_presentation.py`、`test_csv_roundtrip.py`：通过 |
| V6–V7 业务错误及金额格式 | `test_validation_errors.py`：通过，不跳过错误行 |
| V8 合法 CSV | `test_csv_io.py`、`test_csv_roundtrip.py`：通过 |
| V9 非法 CSV | `test_csv_errors.py`、`test_errors_and_state.py`：通过 |
| V10 来源与选列 | `test_validation.py`、`test_reconciliation_flow.py`、`test_details.py`：通过 |
| V11 往返 | `test_csv_roundtrip.py`、`test_csv_export.py`：通过；磁盘往返使用 tmp_path，不修改用户源文件 |
| V12 交互失效 | `test_errors_and_state.py`、`test_export.py`：AppTest 通过 |
| V13 错误恢复 | `test_errors_and_state.py`、`test_export.py`：处理/序列化/下载入口失败与重试通过 |
| C1 记录上限 | `test_capacity.py::test_ten_thousand_rows_each`：通过 |
| C2 最大并集 | `test_full_mvp.py::test_both_maximum_byte_and_record_inputs_export_twenty_thousand_results`：通过；20,000 条完整导出 |
| C3 字节上限、C6 大字段 | `test_capacity.py::test_exact_byte_limit_and_big_field`：通过；恰好 5,242,880 字节 |
| C4 超记录、C5 超字节 | `test_capacity.py`：10,001 条及 5,242,881 字节分别拒绝，通过 |
| C7 多行字段 | `test_capacity.py::test_many_physical_lines_are_one_logical_record`：通过 |
| C8 导出边界 | `test_csv_export.py`：上限相等允许、多一字节拒绝，包含中文/引号/换行精确计量，通过 |
| C9 可调配置 | `test_export_config.py`、`test_export.py`：默认/提高/降低/非法值通过；同一真实结果先在 1 MiB 超限，再提高为 4 MiB 成功 |
| C10 元数据膨胀 | `test_full_mvp.py::test_metadata_expansion_is_rejected_without_full_allocation`：4 MiB 字段名与 10,000 条结果通过对账和六列展示；默认 64 MiB 预检拒绝约 39.1 GiB 导出，替身断言未进入完整序列化 |

## T039 真实浏览器验收

- 验收人：Codex，通过 Safari 原生界面操作；时间：2026-12-09 07:31–07:37 CET；浏览器：Safari 27.2 (21625.2.8.18.4)，macOS 26.7.3 arm64。应用地址为 `http://127.0.0.1:8501`。
- 从磁盘上传 `/private/tmp/datamatch-lite-validation/file1.csv`（34 字节）与 `file2.csv`（43 字节）；文件一选 `id` / `amount`，文件二选 `record_id` / `total`。页面显示四类各 1，总数 4。
- 明细表显示 A100 `matched`（两侧金额原文 `10` / `10.00`，序号 1 / 1）、A200 `amount_mismatch`（`20` / `25`，序号 2 / 2）、A300 `only_file1`（文件二“无记录”）、A400 `only_file2`（文件一“无记录”）；共享上下文显示两侧文件名及选列。筛选“仅文件一”后表中只有 A300，统计保持不变。
- 在“仅文件一”筛选状态下点击“准备 CSV”及“下载 CSV”。Safari 首次询问是否允许本地地址下载，允许后其下载列表显示 `datamatch-result.csv` 589 字节。实际保存路径：`/Users/yuangang/Downloads/datamatch-result.csv`；SHA-256：`8a40f6173e1a3130c7e7a2239b8b88d4b1dc50bda2ef49ff26b2dbf9add6eac5`。
- 用 Python 3.12 标准库 `csv.DictReader` 从该磁盘文件按 UTF-8 严格重读并断言：12 列、4 条数据，类别依次 `matched`、`amount_mismatch`、`only_file1`、`only_file2`，各 1；A100/A200/A300/A400 的原始金额和来源序号符合上文，双方文件名、标识列、金额列均为所选值。核验脚本退出码 0。这是浏览器保存成功后读取文件的证据，不是应用自身确认磁盘保存。
- 清空文件一金额列后，旧统计、明细和“下载 CSV”入口立即消失；恢复该列并重新对账得到四类各 1。随后在文件一上传控件中直接用 `file2.csv` 替换 `file1.csv`，旧结果和下载再次消失，文件一选列重置，按钮禁用。

T039 验收通过。

## T040 输入容量边界验收

- 2026-12-09，Safari 27.2：先把上传控件设为 `5` 验证，Streamlit 将其解释为十进制 5 MB，导致恰好 5,242,880 字节的合法 `exact5.csv` 被浏览器拒绝。该配置未保留。
- 最终控件传输上限为 6 MB，页面在两个文件标签及说明文字中明确声明实际数据上限为 5 MiB（5,242,880 字节），并解释 6 MB 仅用于传输；`csv_io.py` 继续执行精确原始字节校验。该设置允许 5 MiB 边界值上传，同时避免浏览器先行误拒。
- 真实上传 5,242,880 字节的 `exact5.csv` 后，浏览器显示文件且出现字段选择控件，无错误。上传 5,242,881 字节的 `over5.csv` 后，页面显示 `[SIZE_LIMIT] 文件一 / over5.csv：文件为 5242881 字节，超过 5242880 字节上限`，无对账结果或下载。
- 真实选择 7,340,032 字节的 `over7.csv` 后，Streamlit 上传控件在该文件旁显示传输上限错误 `File must be 6.0MB or smaller.`；同一页面的文件一标签和说明仍明确给出实际可对账上限 5 MiB。文件未作为有效输入发布。
- 新增 `tests/ui/test_errors_and_state.py` 测试控件标签/传输设置、恰好 5 MiB 成功以及超过 1 字节和更大文件的 `SIZE_LIMIT` 路径；`tests/integration/test_capacity.py` 继续覆盖字节级权威校验。完整 149 项 pytest 通过。

## T037 最终关闭复核

- 2026-12-09 从仓库根重新执行依赖检查、完整测试和 T009 低精度真实分类回归，结果及退出码见上文。
- Quickstart V1–V13/C1–C10 均有实际自动化结果；FR-001–FR-015 和 SC-001–SC-006 均有上表对应证据。T038–T040 发现的问题已修复并复验。
- Safari 上传、四类明细、状态失效及下载文件的磁盘重读证据见 T039；浏览器保存由验收操作及磁盘文件核验确认，应用仅提供下载入口。
- T037 完成标准逐项满足，任务已标记完成。

## 范围、清单与已知限制

- 本次保持 MVP 范围与既定输入规则；每文件最多 5 MiB、10,000 条数据记录。
- 导出默认 64 MiB，可通过 `DATAMATCH_EXPORT_MAX_MIB` 正整数 MiB 配置提高并重启，重新上传/对账后重试；仍取决于实际内存资源，不截断输出。
- 会话仅内存保存，不提供历史恢复；浏览器磁盘保存不属于应用可检测的状态。
- 用户已确认在自定义 `checklists/csv-quality.md` 未勾选时继续实现；没有修改清单标记，也没有把实现完成推定为需求评审完成。
- `.specify/extensions.yml` 不存在，无 before/after implement 扩展钩子待执行。
