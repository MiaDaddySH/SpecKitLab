---
description: "DataMatch Lite CSV 数据对账的依赖有序开发任务"
---

# Tasks: DataMatch Lite CSV 数据对账

**Input**: `specs/001-csv-reconciliation/` 中已确认的规格、设计与契约。
**Prerequisites**: [spec.md](spec.md)、[plan.md](plan.md)、[research.md](research.md)、
[data-model.md](data-model.md)、[模块契约](contracts/module-interfaces.md)、
[CSV 契约](contracts/csv-format.md)、[UI 契约](contracts/ui-flow.md)、
[quickstart.md](quickstart.md) 及 [项目宪法](../../.specify/memory/constitution.md) v1.0.0。
**Tests**: 用户明确要求核心自动化测试，宪法也要求正常、边界及错误输入覆盖；本列表包含单元、集成及 UI 契约测试。
**Organization**: 共享基础 → US1（P1）→ US2（P1）→ US3（P2）→ US4（P2）→ 跨故事验收。
**Status**: T001–T040 全部完成；149 项自动化测试通过，真实浏览器上传下载与输入容量边界已验收，详见 [validation.md](validation.md)。用户已授权在自定义需求质量清单未勾选的情况下继续，清单标记保持不变。

## Format: `[ID] [P?] [Story] Description`

每项均给出目标文件、前置任务及完成标准。`[P]` 仅表示前置任务完成后，可与不修改相同文件的就绪任务并行；
不表示跳过依赖、阶段门槛或测试。测试任务先编写契约与预期失败，相关实现任务负责跑通测试；
环境或依赖错误不能作为有效业务红灯，也不能把未实现用例标记为通过。

## Path Conventions

源码与测试路径相对仓库根；设计文档引用相对本功能目录。
单包布局为 `app.py`、`datamatch_lite/`、`tests/`，采用 plan.md 指定技术栈，
不创建数据库、独立 Web API、微服务、部署设施或规格外业务。
约束引用中的 `Entity.field` 均指向 data-model.md 的同名实体及字段，引用其定义而不另造规则。

## Phase 1: Setup（共享初始化）

**Goal**: 建立最小包布局、可重复依赖环境及测试数据工厂。

- [X] T001 创建计划中的包入口与测试目录，不提前填入业务实现或额外框架，涉及 `datamatch_lite/__init__.py`、`tests/unit/`、`tests/integration/`、`tests/ui/`。依赖：无。完成标准：根目录布局与 plan.md 一致，包可从仓库根导入；不创建数据库、API 或微服务骨架。依据：plan.md §Project Structure。
- [X] T002 [P] 在干净 Python 3.12 虚拟环境验证研究基线并固定直接及传递依赖，涉及 `requirements.txt`。依赖：T001。完成标准：依赖可重新安装，python -m pip check 无冲突，记录 Python 版本；不增加规格外工具或可选依赖。依据：research.md §R1；plan.md §Technical Context。
- [X] T003 [P] 建立仅生成 bytes 和临时文件的共享样例工厂，覆盖基准、合法引用、错误及容量边界数据，涉及 `tests/conftest.py`。依赖：T001。完成标准：数据生成可重复，大小与逻辑记录数可独立控制；无需提交大 CSV 文件，不依赖尚未实现的业务函数。依据：quickstart.md §基准文件与用户流程、§容量边界验证。

**Checkpoint**: T001–T003 完成后进入 Foundation，不以安装成功代替功能验证。

---

## Phase 2: Foundational（阻塞所有用户故事）

**Goal**: 建立共享不可变模型、错误及会话状态类型；不提前编写业务算法。

- [X] T004 定义输入、列选择及结构化错误模型，建立 FileRole、InputValidationError、ExportError，涉及 `datamatch_lite/models.py`。依赖：T002、T003。完成标准：类型、可空字段、不可变性及错误载荷符合规范；公共模型不依赖 Streamlit 或 Pandas。依据：data-model.md §1–§3、§5；contracts/module-interfaces.md §结构化错误码。
  规范字段引用：[Source.role](data-model.md)、[Source.filename](data-model.md)、[Source.size_bytes](data-model.md)、[Source.content_sha256](data-model.md)、[RawRow.record_number](data-model.md)、[RawRow.cells](data-model.md)、[ParsedCsv.source](data-model.md)、[ParsedCsv.headers](data-model.md)、[ParsedCsv.rows](data-model.md)、[Selection.id_field](data-model.md)、[Selection.amount_field](data-model.md)、[ErrorIssue.code](data-model.md)、[ErrorIssue.message](data-model.md)、[ErrorIssue.role](data-model.md)、[ErrorIssue.filename](data-model.md)、[ErrorIssue.record_numbers](data-model.md)、[ErrorIssue.field](data-model.md)、[ErrorIssue.physical_line](data-model.md)。
- [X] T005 补充验证后记录、分类枚举、对账结果和统计模型，涉及 `datamatch_lite/models.py`。依赖：T004。完成标准：类型与关系符合规范，集合成员不可变，缺失侧与金额零分离，零条记录仍可表达成功结果。依据：data-model.md §1、§3–§4。
  规范字段引用：[ValidatedRecord.record_number](data-model.md)、[ValidatedRecord.key](data-model.md)、[ValidatedRecord.amount_raw](data-model.md)、[ValidatedRecord.amount_value](data-model.md)、[ValidatedFile.source](data-model.md)、[ValidatedFile.selection](data-model.md)、[ValidatedFile.records](data-model.md)、[ResultRow.key](data-model.md)、[ResultRow.category](data-model.md)、[ResultRow.file1_record](data-model.md)、[ResultRow.file2_record](data-model.md)、[Summary.matched](data-model.md)、[Summary.amount_mismatch](data-model.md)、[Summary.only_file1](data-model.md)、[Summary.only_file2](data-model.md)、[Summary.total](data-model.md)、[ReconciliationResult.file1](data-model.md)、[ReconciliationResult.file2](data-model.md)、[ReconciliationResult.rows](data-model.md)、[ReconciliationResult.summary](data-model.md)。
- [X] T006 按会话模型定义 InputSignature 与 AppState，并约定输入错误与导出错误分开保存，涉及 `datamatch_lite/models.py`。依赖：T005。完成标准：字段覆盖 data-model.md §6 中全部当前输入、选择、签名、结果、导出与错误状态；不建立历史存储或框架依赖。依据：data-model.md §6；contracts/ui-flow.md §结果失效与签名。

**Checkpoint**: T004–T006 完成后所有公共类型可导入，用户故事任务才开始。

---

## Phase 3: User Story 1 — 完成对账并查看分类数量（P1）

**Goal**: 交付双文件选择、精确对账和四类汇总的核心演示。

**Independent Test**: 基准四类各 1、总数 4；相同、不相交及单/双侧零记录符合三项计数关系，核心可脱离 Streamlit 验证。

**Tests before implementation**: 先编写下列测试；实现后逐项跑通并在本故事检查点回归。

- [X] T007 [P] [US1] 先编写 parse_csv 输入契约测试，覆盖合法格式、仅表头、来源序号、文本保留和基本结构拒绝，涉及 `tests/unit/test_csv_io.py`。依赖：T006。完成标准：覆盖 quickstart V8、V10 与引用内多行、末尾终止符；明确预期值，记录实现前契约未满足的失败。依据：FR-004–FR-005、FR-015；contracts/csv-format.md §输入格式。
- [X] T008 [P] [US1] 先编写 validate_file 及金额精度测试，参数化合法键、列选择、金额文本及精确比较前提，涉及 `tests/unit/test_validation.py`。依赖：T006。完成标准：覆盖 V3、V5 及 V4 的构造前提，断言低 context 精度下超长金额原文与有限 Decimal 数字不丢失，标识 NA 和前导零不变；实际分类断言由 T009 负责。依据：FR-002、FR-006–FR-007；data-model.md §3。
- [X] T009 [P] [US1] 先编写纯算法及结果模型测试，覆盖四类、空集、相同/不相交、交换输入、重复性和计数不变量，涉及 `tests/unit/test_reconciliation.py`。依赖：T006。完成标准：基准逐个标识归类且四类各 1；结果关联正确来源、输入不可变；在低精度 localcontext（如 prec=3）内调用真实 reconcile，分别断言超过 28 位但数值相等的金额为 matched、仅低位不同的金额为 amount_mismatch，并与默认 context 分类一致；不能只验证 Decimal 构造。依据：FR-007–FR-009、FR-015；SC-001–SC-002；quickstart.md §V4；data-model.md §3–§4。
- [X] T010 [P] [US1] 先编写 bytes→解析→选择验证→对账的处理链契约测试，涉及 `tests/integration/test_reconciliation_flow.py`。依赖：T006。完成标准：使用真实基准文件及不同列名，核对结果和双方来源；全相同、不相交及单/双侧零记录均有明确预期。依据：SC-001–SC-002；contracts/module-interfaces.md §输入读取与验证顺序。
- [X] T011 [US1] 实现 parse_csv 的字节检查、严格解码、轻量引用检查及标准库解析，独立校验表头、记录结构和容量，涉及 `datamatch_lite/csv_io.py`。依赖：T007。完成标准：T007 通过；原始文本和逻辑来源保留，不截断、不静默跳过；初始化字段限额符合 R3，按规范返回 ParsedCsv。依据：FR-004–FR-005；data-model.md §2；research.md §R2–R3；contracts/csv-format.md §输入格式。
- [X] T012 [US1] 实现 validate_file 的列选择、原始标识唯一性、金额格式及 Decimal 字符串构造验证，涉及 `datamatch_lite/validation.py`。依赖：T008、T011。完成标准：T008 通过；只在全部记录合规后返回 ValidatedFile；字段约束以规范为准，不新增舍入、清洗或业务上限。依据：FR-002–FR-003、FR-006–FR-007；data-model.md §3；research.md §R4。
- [X] T013 [US1] 实现纯 reconcile，按原始键连接、直接比较有限 Decimal，构造结果并校验三项计数关系，涉及 `datamatch_lite/reconciliation.py`。依赖：T009、T012。完成标准：T009、T010 通过；无 Streamlit/Pandas/float 依赖、无源文件副作用；ResultRow 与 Summary 约束由规范驱动。依据：FR-008–FR-009、FR-015；data-model.md §4；contracts/module-interfaces.md §函数契约。
- [X] T014 [US1] 先编写 US1 AppTest，按稳定 key 上传双文件、选择各自列、发起对账并检查统计，涉及 `tests/ui/test_summary.py`。依赖：T013。完成标准：基准、不同列名、零数量类别及仅表头结果都有断言，不依赖明细或导出；测试失败不归因于依赖安装问题。依据：User Story 1；contracts/ui-flow.md §上传与字段选择、§测试可观察信号。
- [X] T015 [US1] 实现最小上传、字段选择、对账编排及分类汇总界面，捕获输入失败且不发布部分成功结果，涉及 `app.py`。依赖：T010、T013、T014。完成标准：T007–T010、T014 全部通过；基准四类各 1，零结果有效，源文件未改变；US1 可独立演示。依据：FR-001–FR-009、FR-013、FR-015；User Story 1；contracts/ui-flow.md。

**Checkpoint**: US1 独立验收：基准四类各 1、总数 4；相同、不相交及单/双侧零记录符合三项计数关系，核心可脱离 Streamlit 验证。

---

## Phase 4: User Story 2 — 识别无效输入并修正（P1）

**Goal**: 交付完整错误定位、容量边界、状态失效及修正重试；补齐 US1 基础拒绝行为的诊断和恢复。

**Independent Test**: 错误样例明确失败且无部分成功；超限分别拒绝；修正后成功，同名替换/字段变化/移除输入后旧结果失效，无需明细与导出。

**Tests before implementation**: 先编写下列测试；实现后逐项跑通并在本故事检查点回归。

- [X] T016 [P] [US2] 编写读取、编码、引用结构、表头和记录错误的参数化契约测试，涉及 `tests/unit/test_csv_errors.py`。依赖：T015。完成标准：覆盖 V9 与 EC-01、EC-02、EC-09、EC-10，显式包含引用外孤立 CR、裸双引号、结束引号后多字符，断言错误码、可用位置及无部分成功返回。依据：FR-004–FR-005、FR-013；contracts/module-interfaces.md §结构化错误码。
- [X] T017 [P] [US2] 编写缺失/相同/不存在列、空或重复键、非法金额及全部重复行的错误测试，涉及 `tests/unit/test_validation_errors.py`。依赖：T015。完成标准：覆盖 V6–V7，明确拒绝全角数字、非 U+0020 两端空白、下划线、.5 和 1.；重复键包含首次与重复序号；错误含规范要求的角色、名称、字段和位置，原输入不变。依据：FR-003、FR-006–FR-007、FR-013；data-model.md §3、§5。
- [X] T018 [P] [US2] 先编写 make_signature、invalidate、is_current 的纯函数及状态迁移测试，涉及 `tests/unit/test_app_state.py`。依赖：T015。完成标准：涵盖同名异内容、角色/字段变化、清空输入、再次处理失败、零记录成功及旧导出失效，导出错误独立于处理错误。依据：FR-014；SC-006；data-model.md §6；contracts/module-interfaces.md §状态一致性约束。
- [X] T019 [P] [US2] 编写并运行容量及大字段回归测试，动态构造 quickstart C1、C3–C7，涉及 `tests/integration/test_capacity.py`。依赖：T015。完成标准：每个限额及超限独立验证，原始字节包含元数据与终止符；大字段和多行引用不被误拒绝；结果计数与错误定位均有断言。依据：FR-004；SC-002–SC-003；quickstart.md §容量边界验证。
- [X] T020 [P] [US2] 先编写错误提示、修正重试及文件/字段变化后清除旧结果的 AppTest，涉及 `tests/ui/test_errors_and_state.py`。依赖：T015。完成标准：覆盖 User Story 2 全部场景和 V12–V13 的处理失败部分，包含同名替换及清空上传；失败不得残留成功统计。依据：FR-013–FR-014；SC-003、SC-006；contracts/ui-flow.md。
- [X] T021 [P] [US2] 补齐 CSV 输入失败的结构化定位、首错规则和限额诊断，使所有输入错误使用约定错误码，涉及 `datamatch_lite/csv_io.py`。依赖：T016、T019。完成标准：T016 及 T019 的 CSV/容量场景通过；可定位的文件、逻辑记录和诊断物理行正确，不将表头伪造成数据记录。依据：FR-013；data-model.md §2、§5；contracts/module-interfaces.md §结构化错误码。
- [X] T022 [P] [US2] 补齐字段验证失败的结构化错误及重复来源信息，不改变既定合法输入规则，涉及 `datamatch_lite/validation.py`。依赖：T017。完成标准：T017 通过，非法格式和重复标识整次拒绝，错误字段符合 ErrorIssue 规范；不合并、覆盖或跳过问题记录。依据：FR-006–FR-007、FR-013；data-model.md §3、§5。
- [X] T023 [P] [US2] 实现签名构造、失效及有效性判断的纯辅助函数，遵守 InputSignature/AppState 迁移约束，涉及 `datamatch_lite/app_state.py`。依赖：T018。完成标准：T018 通过；无 Streamlit 依赖，缺少结果与空记录成功可区分，签名包含规范列出的两侧输入及选择。依据：data-model.md §6；contracts/module-interfaces.md §函数契约。
- [X] T024 [US2] 接入输入变化回调、重新渲染前签名检查、明确错误与重试；分离处理错误和导出错误状态，涉及 `app.py`。依赖：T019、T020、T021、T022、T023。完成标准：T020 和 US1 回归通过，US2 所有测试通过；替换/移除文件清除该侧解析和选择及旧结果，不做全局数据缓存。依据：FR-013–FR-014；SC-006；data-model.md §6；contracts/ui-flow.md §结果失效与签名。

**Checkpoint**: US2 独立验收：错误样例明确失败且无部分成功；超限分别拒绝；修正后成功，同名替换/字段变化/移除输入后旧结果失效，无需明细与导出。

---

## Phase 5: User Story 3 — 查看可追溯的详细结果（P2）

**Goal**: 交付四类明细、原始金额和双方来源；只读投影不改变算法结果。

**Independent Test**: 给定基准结果，四个标识归属、金额原文和来源序号可核对；空类别与缺失侧明确，无需导出。

**Tests before implementation**: 先编写下列测试；实现后逐项跑通并在本故事检查点回归。

- [X] T025 [P] [US3] 先编写结果到六列文本 DataFrame 的契约测试，覆盖所有类别、来源序号、空状态及特殊原值，涉及 `tests/unit/test_presentation.py`。依赖：T024。完成标准：断言原始金额与标识保留、缺失不变成零、类别筛选不改完整结果，六列不含重复文件名/选列元数据，未发生浮点或 NA 推断。依据：FR-010；SC-004；contracts/module-interfaces.md §函数契约。
- [X] T026 [P] [US3] 先编写分类明细与可追溯信息的 AppTest，涉及 `tests/ui/test_details.py`。依赖：T024。完成标准：基准四个标识各自归类、明细数量和统计对应，空类别有明确空状态；双方文件名与选列在共享上下文各显示一次，与六列记录表结合后来源信息完整。依据：User Story 3；FR-010；contracts/ui-flow.md §对账与明细。
- [X] T027 [US3] 实现只读 to_dataframe，使用契约规定的六列文本投影当前结果和可选类别，不逐行重复长元数据，涉及 `datamatch_lite/presentation.py`。依赖：T025。完成标准：T025 通过；保留 ResultRow 的来源关系和原文语义，空表列定义完整，不改变业务结果。依据：data-model.md §4；FR-010；research.md §R5；contracts/module-interfaces.md。
- [X] T028 [US3] 接入分类选择、六列记录表、共享文件/选列上下文、缺失侧和空状态提示，展示前执行签名检查，涉及 `app.py`。依赖：T026、T027。完成标准：T026 及 US1/US2 回归通过；仅改变视图，源结果和其他类别数量不变，不增加搜索或自定义排序范围。依据：User Story 3；FR-010、FR-014；contracts/ui-flow.md。

**Checkpoint**: US3 独立验收：给定基准结果，四个标识归属、金额原文和来源序号可核对；空类别与缺失侧明确，无需导出。

---

## Phase 6: User Story 4 — 导出完整对账结果（P2）

**Goal**: 交付完整 CSV、无损往返及可重试的准备/下载流程。

**Independent Test**: 给定基准结果，导出含约定表头及 4 条数据，各类 1 条，筛选不改变导出；零结果仅表头，失败/失效状态不提供旧下载。

**Tests before implementation**: 先编写下列测试；实现后逐项跑通并在本故事检查点回归。

- [X] T029 [P] [US4] 先编写 export_csv 文件接口契约测试，核对列顺序、类别、文本、来源、空结果与显式 max_bytes 上限，涉及 `tests/unit/test_csv_export.py`。依赖：T028。完成标准：按 CSV 契约核对全部字段、编码、引用与记录终止符，缺失侧与零值可区分；断言完整结果而非筛选表；预检字节数等于实际输出，上限相等允许、多一字节拒绝且不进入完整序列化，非正字节上限明确拒绝，覆盖中文/引号/换行计量。依据：FR-011–FR-012；data-model.md §4；contracts/csv-format.md §导出格式。
- [X] T030 [P] [US4] 先编写完整处理链的 CSV 往返测试，使用 tmp_path 验证文件重读，涉及 `tests/integration/test_csv_roundtrip.py`。依赖：T028。完成标准：按新接口显式传入 max_bytes，覆盖 V11、空结果表头、中文/前导零/金额空格/逗号/引号/换行及同名来源；限额内逐字段对应、实际大小与预检一致且原输入未改。依据：SC-004；FR-015；contracts/csv-format.md §往返与范围。
- [X] T031 [P] [US4] 先编写准备/下载、失效签名、筛选无关、超限/失败重试的 AppTest，以及导出配置解析单元测试，涉及 `tests/ui/test_export.py`、`tests/unit/test_export_config.py`。依赖：T028。完成标准：覆盖 User Story 4 的应用侧场景、V13 及 C9；验证未设置时 64 MiB、提高/降低的正整数 ASCII MiB 值及非法配置，不静默回退；配置提高后按新限额判断；CSV 超限/生成/下载入口失败不发布部分数据，保留有效结果；不把“准备完成”标成“本地保存成功”，浏览器保存由 T037 人工验收。依据：FR-011–FR-014；SC-004–SC-006；contracts/ui-flow.md §导出交互。
- [X] T032 [US4] 实现 export_csv(result, *, max_bytes)，先准确计量最终 CSV 字节数，再在限额内按行写 UTF-8 字节缓冲区；超限在完整输出分配前拒绝，涉及 `datamatch_lite/csv_io.py`。依赖：T029、T030。完成标准：T029、T030 通过；计量包含固定方言全部字节，长元数据长度仅算一次并复用，计量和序列化共享逻辑行投影；实际大小等于预检；超限用 EXPORT_LIMIT，不丢原值、不发布部分 bytes，不把输入限额套到结果。依据：FR-011–FR-012；data-model.md §4–§5；contracts/csv-format.md。
- [X] T033 [US4] 实现 parse_export_limit 纯辅助函数，由界面读取 DATAMATCH_EXPORT_MAX_MIB 并显式传入字节上限；接入准备、下载及配置/超限错误重试，涉及 `app.py`、`datamatch_lite/app_state.py`。依赖：T031、T032。完成标准：T031 及 US1–US3 回归通过；按配置显示当前上限，未设置采用 64 MiB，非法值禁用导出但允许对账；不超过当前上限且签名匹配才提供下载，配置变更清除旧 bytes，超限提示调大运行配置后重试，不增加设置页面或撤销有效对账。依据：User Story 4；FR-011–FR-014；data-model.md §6；contracts/ui-flow.md §导出交互。

**Checkpoint**: US4 独立验收：给定基准结果，导出含约定表头及 4 条数据，各类 1 条，筛选不改变导出；零结果仅表头，失败/失效状态不提供旧下载。

---

## Phase 7: Polish & Cross-Cutting Concerns

**Goal**: 完成跨模块边界、最大容量到导出、运行说明与实际验收证据，不做无依据优化。

- [X] T034 [P] 增加模型/输入/验证/核心/状态模块依赖边界回归，检查核心不导入 UI 或展示层，涉及 `tests/unit/test_dependency_boundaries.py`。依赖：T033。完成标准：依赖约束有自动断言，核心可直接单元调用；只有界面入口依赖 Streamlit，无独立 API、存储或数据缓存层。依据：plan.md §Architecture & Data Flow；contracts/module-interfaces.md §依赖边界。
- [X] T035 [P] 整合跨故事的容量到导出回归，覆盖最大不相交并集与原始输入完整性，涉及 `tests/integration/test_full_mvp.py`。依赖：T033。完成标准：quickstart C2 与支持上限输入全部对账；当前导出限额内完整导出可重读，C8–C10 验证边界、配置调整与长字段名膨胀预检；约 39.1 GiB 的输出在默认限额下被拒绝且未生成，原结果和六列明细有效，不以截断或新增输入限制通过。依据：SC-002–SC-004；quickstart.md §容量边界验证。
- [X] T036 [P] 编写实际可用的安装、启动、测试和使用说明，反映固定依赖及 CSV 支持边界，涉及 `README.md`。依赖：T033。完成标准：命令与 quickstart 一致，说明 DATAMATCH_EXPORT_MAX_MIB 默认 64 MiB、调整与重启方法、超限后的重试，以及本地运行和 MVP 排除项；不宣传历史持久化或未测性能。依据：plan.md §Technical Context；quickstart.md。
- [X] T037 执行完整自动化与真实浏览器验收并记录证据、环境、命令结果及需求对应关系，涉及 `specs/001-csv-reconciliation/validation.md`。依赖：T034、T035、T036。完成标准：pip check、pytest 和 quickstart V1–V13/C1–C10 均有实际结果；真实上传下载内容已由验收人员核对，浏览器保存证据不伪装成应用自动检测能力；T009 低精度下的真实分类回归有独立测试结果；所有 FR/SC 具备证据后才标完成；失败返回对应任务修复。依据：FR-001–FR-015；SC-001–SC-006；quickstart.md §真实浏览器检查与完成条件。

**Checkpoint**: 全部四个故事及最终验证完成才构成用户要求的完整 MVP。

---

## Dependencies & Execution Order

### Phase Dependencies

```mermaid
flowchart LR
    S[Setup T001–T003] --> F[Foundation T004–T006]
    F --> U1[US1 T007–T015 / P1]
    U1 --> U2[US2 T016–T024 / P1]
    U2 --> U3[US3 T025–T028 / P2]
    U3 --> U4[US4 T029–T033 / P2]
    U4 --> P[Polish T034–T037]
```

### User Story Dependencies

- US1 在共享基础完成后即可开发；US2 复用其输入、验证及核心，并完善错误诊断和恢复。
- US3/US4 的独立测试可从既定结果 fixture 开始，完整界面验收依赖 US1/US2。
  本执行顺序把 US3 放在 US4 前，是因为两者最终都修改 `app.py`，避免并行覆盖。
- 所有界面任务按 T015 → T024 → T028 → T033 顺序集成，不能以“不同故事”作为并行修改同一文件的理由。
- `models.py` 按 T004 → T005 → T006；`csv_io.py` 按 T011 → T021 → T032；
  `validation.py` 按 T012 → T022，后续不得覆盖先前实现或删除已通过测试。
- 每条任务的显式依赖是执行的最低条件，前一阶段的 Checkpoint 同时有效。

### Within Each User Story

先定义有客观预期的测试 → 实现对应模型使用/模块函数 → 接入界面 → 运行本故事及已完成故事回归。
测试先行不允许通过修改需求、弱化断言或静默跳过失败用例来获得通过。
正常输入在 US1 即需完整处理；拒绝错误输入也必须从最初实现，不能等 US2 才开始禁止部分成功。
US2 负责完善错误细节、容量回归与可恢复状态，不重复建设另一套解析或验证模块。

### Parallel Opportunities

只有列出的就绪任务组可以并行，组内写入文件不重叠；其他任务按依赖串行。

| 前置完成 | 可并行任务 | 文件边界 |
| --- | --- | --- |
| T001 | T002、T003 | requirements.txt 与 tests/conftest.py |
| T006 | T007、T008、T009、T010 | 四个独立测试文件 |
| T015 | T016、T017、T018、T019、T020 | CSV 错误、验证错误、状态、容量及 UI 测试分离 |
| T016–T020 | T021、T022、T023 | csv_io.py、validation.py、app_state.py |
| T024 | T025、T026 | 展示单元测试与明细 UI 测试 |
| T028 | T029、T030、T031 | 导出单元、往返集成、导出 UI 与配置解析测试 |
| T033 | T034、T035、T036 | 边界测试、完整 MVP 集成测试、README.md |

## Parallel Example: User Story 1

T006 完成后，分别编写 T007 的 `tests/unit/test_csv_io.py`、T008 的 `tests/unit/test_validation.py`、
T009 的 `tests/unit/test_reconciliation.py` 和 T010 的 `tests/integration/test_reconciliation_flow.py`。
测试文件互不重叠；后续 T011–T015 仍严格按依赖执行。

## Parallel Example: User Story 2

T015 完成后，T016–T020 的五个测试文件可并行编写。测试契约具备后，
T021、T022、T023 可在三个不同模块并行实现；T024 必须等待三者及相关测试完成。

## Parallel Example: User Story 3

T024 完成后，T025 的 `tests/unit/test_presentation.py` 与 T026 的 `tests/ui/test_details.py`
可并行编写；T027、T028 按各自依赖实现，不能同时修改 `app.py`。

## Parallel Example: User Story 4

T028 完成后，T029 的 `tests/unit/test_csv_export.py`、T030 的 `tests/integration/test_csv_roundtrip.py`
和 T031 的 `tests/ui/test_export.py`、`tests/unit/test_export_config.py` 可并行编写；T032 序列化完成后再接入 T033。

## Field Constraint Coverage

[data-model.md](data-model.md) 为唯一约束来源；实现任务引用每个具名字段，禁止用任务描述隐性增加长度、精度或可空性限制。

| 规范定义 | 实现任务 | 后续行为验证 |
| --- | --- | --- |
| §2 Source、RawRow、ParsedCsv 全部字段；§3 Selection 全部字段 | T004 定义，T011–T012 使用和验证 | T007–T008、T016–T019 |
| §3 ValidatedRecord、ValidatedFile 全部字段 | T005 定义，T012 验证后构造 | T008、T010、T017 |
| §4 ResultRow、Summary、ReconciliationResult 全部字段 | T005 定义，T013 构造并校验 | T009–T010、T025、T029–T030、T035 |
| §5 ErrorIssue 全部具名字段及异常载荷 | T004 定义，T021–T022、T024、T032–T033 填充和展示 | T016–T017、T020、T031 |
| §6 InputSignature/AppState 整体定义及全部状态关系；运行导出配置不新增模型字段 | T006 定义，T023–T024、T033 实现迁移及配置辅助 | T018、T020、T031 |

## Requirement & Acceptance Coverage

| 需求或验收范围 | 任务 |
| --- | --- |
| FR-001–FR-003 双文件/字段选择 | T008、T012、T014–T015、T017、T024 |
| FR-004–FR-005 CSV/结构/容量 | T007、T011、T016、T019、T021 |
| FR-006–FR-007 标识/金额 | T008、T012、T017、T022 |
| FR-008–FR-009 四类/计数 | T009–T010、T013、T015 |
| FR-010 明细与来源 | T025–T028 |
| FR-011–FR-012 CSV 完整导出/失败恢复 | T029–T033 |
| FR-013 错误显式化 | T004、T011–T012、T016–T017、T021–T024、T032–T033 |
| FR-014 失效和禁止旧导出 | T018、T020、T023–T024、T031、T033 |
| FR-015 源数据/追溯/重复性 | T007–T013、T027、T030、T035 |
| SC-001 基准四类各 1 | T009–T010、T014–T015、T026、T029–T031、T037 |
| SC-002 计数与容量 | T009–T010、T019、T035、T037 |
| SC-003 错误与合法边界 | T007–T008、T016–T022、T024、T037 |
| SC-004 原文及来源往返 | T025–T033、T035、T037 |
| SC-005 完整用户流程 | T014–T015、T020、T024、T026、T028、T031、T033、T037 |
| SC-006 失效及修正 | T018、T020、T023–T024、T031、T033、T037 |
| quickstart V1–V13、C1–C10 | 上述测试任务及 T037 的真实浏览器验收证据 |

## Implementation Strategy

### MVP First（先核心演示，再完成完整 MVP）

先完成 Setup、Foundation、US1，验证纯对账与分类汇总；此时只作为内部核心演示。
继续完成同为 P1 的 US2，再交付 US3 明细与 US4 导出，最后完成跨故事验收。
用户要求的完整 MVP 包含四个故事，不能把 US1 演示当作最终交付并删去错误处理、明细或导出。

### Incremental Delivery

每个故事在其 Checkpoint 回归，保留已通过用例；发现失败回到对应实现任务修复。
不引入登录、数据库、独立 Web API、微服务、云部署、AI、模糊匹配、批量或定时任务。
不另设未经需求确认的性能门槛或金额精度上限；导出使用 FR-011 的可配置运行上限，不将输入容量限额套到导出，也不以字段名长度限制缩小输入范围。

### Parallel Team Strategy

需要并行时只采用 Parallel Opportunities 表内的任务组；共享文件由其串行任务统一集成。
本文件描述可并行性，不启动开发、测试进程或其他代理。

## Notes

- 已按阶段实现并运行测试；环境、需求覆盖及真实浏览器验收记录见 [validation.md](validation.md)。T037 完成标准已逐项复核并关闭。
- 当前 `checklists/csv-quality.md` 为评审者持有的未勾选需求质量清单；
  后续实施按对应 Skill 的清单规则处理，本次不更改其标记或推定评审结论。
- 内置 `checklists/requirements.md` 与自定义清单分属不同生命周期，不能相互代替。
- 只有对应任务完成标准有证据时才可勾选，不能因创建空文件或存在函数名就标记完成。

## Phase 8: Convergence

- [X] T038 在 `datamatch_lite/validation.py` 的重复标识错误中明确给出重复的原始标识值，并在 `tests/unit/test_validation_errors.py` 增加断言：错误同时包含文件角色、文件名、字段、首次与重复记录序号及标识值；不改写或合并输入，运行相关测试。依据 EC-03、FR-006、US2/AC2（partial）。
- [X] T039 完成真实桌面浏览器的基准流程验收：上传两个 CSV、选择不同列名、核对四类明细与统计、下载并从磁盘重读完整 12 列和 4 条数据，验证改列与替换文件后旧结果及下载失效；将浏览器版本、验收时间、文件内容及结果记录到 `specs/001-csv-reconciliation/validation.md`，通过后再完成 T037。依据 SC-005、SC-001、SC-004、SC-006、T037（partial）。
- [X] T040 将 `app.py` 的上传控件限制与 FR-004 的每文件 5 MiB（5,242,880 字节）统一，验证恰好达到上限可处理、超过 1 字节及更大文件均明确显示正确上限和受影响文件；补充相应 UI/输入边界测试，继续由 `csv_io.py` 执行权威字节校验。依据 FR-004、US2/AC5（contradicts）。
