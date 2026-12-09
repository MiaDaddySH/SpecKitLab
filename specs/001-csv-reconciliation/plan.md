# Implementation Plan: DataMatch Lite CSV 数据对账

**Branch**: 当前 Git 分支 `main`；功能标识 `001-csv-reconciliation`（未创建或切换分支）
**Date**: 2026-12-08 | **Spec**: [spec.md](spec.md)
**Input**: `specs/001-csv-reconciliation/spec.md` 与项目宪法 v1.0.0。
**Stage**: Phase 0 研究及 Phase 1 设计完成；不包含任务生成、依赖安装或业务实现。

## Summary

以本地运行的单进程 Streamlit 应用完成两个 CSV 的选择、验证、四类对账、明细及 CSV 导出。
核心接收经过验证的标准库数据模型，以原始标识建立字典并直接比较有限 Decimal；
Pandas 仅用于结果展示。输入、验证、核心算法与界面单向依赖，使用 pytest 独立验证核心。
每文件容量为 10,000 条逻辑数据记录、5,242,880 原始字节，达到上限允许，超过任一上限整次失败。

## Technical Context

**Language/Version**: CPython 3.12.x；具体补丁版本在实现环境记录。

**Primary Dependencies**: Streamlit 1.67.0、Pandas 3.1.2；Decimal、csv、dataclasses、enum、
re、hashlib、io 使用 Python 标准库。pytest 9.0.2 为测试依赖。
以上为已核查发行元数据的设计基线，组合安装兼容性尚未实测；实现阶段在干净 Python 3.12
虚拟环境解析、测试并生成完整固定版本的 `requirements.txt`，不引入依赖管理工具。

**Storage**: 当前会话内存中的上传 bytes、解析记录、结果及经容量预检的导出 bytes；
导出默认最多 64 MiB，可通过运行参数调整；无数据库、应用持久化或数据全局缓存。

**Testing**: pytest 参数化单元/集成测试；Streamlit AppTest 验证上传、控件及重跑状态；
真实浏览器上传下载按 [quickstart.md](quickstart.md) 手工验收。

**Target Platform**: 本地 macOS/Linux/Windows 的 Python 3.12 环境及现代桌面浏览器；
Streamlit 绑定回环地址。不设计远程开放访问或云部署。

**Project Type**: 单一 Python 应用，根目录入口加一个小型包，不引入独立 Web API 或微服务。

**Performance Goals**: 两文件各达到支持上限仍完整处理；平均字典查找下记录匹配 O(n+m)，
另含 O(B) 读取、文本验证与摘要成本；B 为总输入字节量。
空间为输入与输出总文本加记录索引/展示表的规模，不承诺固定字节的峰值内存。
金额比较成本还与文本位数相关，不承诺常数时间；无固定延迟、并发或高可用指标。

**Constraints**: 不使用 float 处理标识或金额，不舍入，不截断输入，不隐藏错误，不增加登录、
数据库、云部署、AI、定时任务、模糊匹配或批处理；核心不依赖 Streamlit 或 Pandas。

**Scale/Scope**: 单用户交互一次两个文件；每文件最多 10,000 条数据记录且最多 5 MiB，
最多 20,000 条结果；导出可能因双方来源信息重复超过 5 MiB，输入限额不能错误套用于导出。
导出上限由 `DATAMATCH_EXPORT_MAX_MIB` 指定正整数 MiB，未设置时为 64；
`app.py` 读取环境变量并将解析后的字节限额显式传给导出函数。配置变化后重启应用，按新上限重试，
不需要修改规格或增加设置页面；非法配置明确提示并禁止导出，不影响对账。
调大上限不代表承诺任何机器均有足够内存；运行失败仍须按 FR-012 明确反馈。

## Constitution Check

*GATE: Phase 0 前检查通过；Phase 1 设计完成后再次检查通过。*

| 原则 | 设计前检查 | 设计后证据 | 结果 |
| --- | --- | --- | --- |
| Specification First | 已有经澄清的规格及验收标准 | 本方案引用 FR/SC；没有业务代码 | PASS |
| Simplicity First | 用户技术栈足够实现 MVP | 单进程、函数模块，无数据库/API/额外框架 | PASS |
| Separation of Concerns | 明确输入、算法、界面边界 | 模块契约及下述依赖方向 | PASS |
| Testability | 必须覆盖正常、边界及错误输入 | pytest 单元、往返与容量验收矩阵 | PASS |
| Data Integrity | 明确禁止静默丢弃和隐藏错误 | 原文保留、整次失败、来源序号、计数不变量 | PASS |
| Specification Consistency | 保留稳定 FR/SC 标识 | 本文需求追溯表及契约，规格和宪法不改动 | PASS |
| Incremental Development | 先交付核心 MVP | 先核心对账，再明细导出与交互验证，不引入新业务 | PASS |

## Project Structure

### Documentation (this feature)

```text
specs/001-csv-reconciliation/
├── spec.md
├── checklists/requirements.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── module-interfaces.md
    ├── csv-format.md
    └── ui-flow.md
```

本阶段不创建 `tasks.md`；其由后续 `$speckit-tasks` 生成。

### Source Code (repository root)

以下为拟议结构，本次不创建其中的源码、配置、依赖文件或测试文件。

```text
app.py                         # 唯一 Streamlit 入口与调用编排
requirements.txt               # 实现阶段锁定直接及传递依赖，含 pytest
README.md                      # 实现阶段运行说明
datamatch_lite/                 # 模块包
├── __init__.py
├── models.py                  # 不可变记录、结果与结构化错误
├── csv_io.py                  # 字节/CSV 读取、结构验证及 CSV 序列化
├── validation.py              # 列选择、唯一性、金额文本与 Decimal
├── reconciliation.py          # 纯对账函数与计数不变量
├── presentation.py            # 已验证结果到 Pandas 文本表
└── app_state.py               # 输入签名、结果失效及运行配置解析的纯辅助函数
tests/
├── unit/                      # CSV、验证、算法、文本展示、失效状态
├── integration/               # 完整处理链、CSV 往返、容量边界
└── ui/                        # AppTest 控件及重跑流程
```

**Structure Decision**: 使用根目录包布局，`python -m pytest` 与 `python -m streamlit run app.py`
均从仓库根执行，不需要安装项目自身或单独构建前端。

## Architecture & Data Flow

```mermaid
flowchart LR
    UI[app.py / Streamlit] --> IO[csv_io: 解析与序列化]
    UI --> V[validation: 字段和业务验证]
    UI --> R[reconciliation: 纯对账]
    UI --> S[app_state: 签名与失效]
    UI --> P[presentation: Pandas 文本表]
    IO --> M[models: 标准库模型]
    V --> M
    R --> M
    S --> M
    P --> M
```

1. 上传后按文件角色提取文件名和不可变 bytes；先限制字节数，再解析结构以提供列选项。
2. 文件结构解析成功后选择各自的唯一标识/金额字段，选择变化即清除结果和导出。
3. 点击对账：清除旧成功状态，验证两侧全部记录；任一失败就不调用或不提交核心结果。
4. 纯算法一次生成全部结果及统计，校验三项计数关系后，连同输入签名原子发布到会话。
5. 展示适配器仅将 key、类别、双方来源序号与金额原文投影为六列文本表；
   文件名与选列信息在共享明细上下文各展示一次，避免按记录重复传输长元数据。
   类别筛选仅改变视图，不改变完整结果。
6. 准备 CSV 前核对签名和导出配置，先计算最终 CSV 的准确 UTF-8 字节数；
   元数据长度只计量一次并按结果数相乘，不为重复的长字段名构造完整输出或逐行重复编码。
   超限立即抛出导出错误；上限内才按行写入 UTF-8 字节缓冲区，避免同时保存完整 Unicode CSV。
   序列化完成后核对实际大小，成功后显示下载控件，失败只清除导出，保留有效对账结果。

核心边界：[模块契约](contracts/module-interfaces.md)；输入输出格式：[CSV 契约](contracts/csv-format.md)；
状态及交互：[UI 契约](contracts/ui-flow.md)；实体及不变量：[数据模型](data-model.md)。

## Validation & Requirement Traceability

| 需求 | 技术设计及未来验证 |
| --- | --- |
| FR-001–FR-003 | 双上传、独立字段选择、列选择验证及 AppTest 操作 |
| FR-004–FR-005 | 字节限额、引用语法、csv.reader、表头/行结构/记录限额；LF/CRLF/BOM/大字段/容量测试 |
| FR-006 | 原始文本键、全空白拒绝、重复键及来源序号测试 |
| FR-007 | 文本语法与 Decimal 构造测试；低 context 精度内调用真实 reconcile，核对超 28 位相等金额及低位不同金额的实际分类 |
| FR-008–FR-009 | 原始键字典连接、四类枚举及三项计数不变量；基准/交换/空集/不相交测试 |
| FR-010 | 文本 DataFrame、无记录标记及双方来源测试 |
| FR-011–FR-012 | 显式 CSV 列、原文转义、配置上限、准确大小预检、边界/膨胀拒绝、完整导出及失败重试往返测试 |
| FR-013 | 结构化错误，首错失败，不返回部分结果；损坏/编码/超限测试 |
| FR-014 | 回调失效加渲染前签名检查；同名替换/字段修改/清空上传后的 AppTest |
| FR-015 | 不可变 bytes/模型、不写源文件；重复性与来源回查测试 |
| SC-001–SC-006 | quickstart 验收矩阵及 UI 完整用户流程 |

## Phase Outputs & Exit Gates

- Phase 0：[research.md](research.md) 记录决策、理由、替代方案与官方来源，无待澄清项。
- Phase 1：[data-model.md](data-model.md)、`contracts/` 和 [quickstart.md](quickstart.md) 已形成设计契约。
- 设计出口：七项宪法检查通过，输入容量和无损导出有明确边界，未引入规格外业务。
- 实现出口（后续执行）：固定依赖安装及 `pip check` 通过，pytest 通过，真实上传下载验收通过。
  本次没有执行这些运行检查，不据此宣称功能已实现或性能已测量。

## Complexity Tracking

无宪法违规或需额外批准的复杂性例外。轻量引用检查与签名校验分别服务于 CSV 错误明确化和旧结果失效，
不引入通用解析框架、缓存层、存储层或后台服务。
