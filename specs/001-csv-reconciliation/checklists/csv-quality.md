# CSV Requirements Quality Checklist: DataMatch Lite CSV 数据对账

**Purpose**: 检查需求完整性、用户故事清晰性、验收标准可验证性、数据错误处理、对账准确性及范围一致性。
**Created**: 2026-12-08
**Feature**: [spec.md](../spec.md)
**Context**: [plan.md](../plan.md)；[项目宪法](../../../.specify/memory/constitution.md)
**Depth**: Standard；以数据完整性、核心对账与可验收性为优先。
**Audience / Timing**: 需求作者与评审者；技术设计完成后、任务拆分及实现之前。

**Note**: 本清单由 `$speckit-checklist` 生成，仅检查需求文字的质量，不用于判定产品功能或代码是否通过测试。
**Review Ownership**: 自定义清单由评审者维护；生成时全部未勾选，只有评审确认需求质量满足条件后才可标为 `[x]`。
**Marker Semantics**: `[x]` 表示该项需求质量已获评审认可，不表示功能已实现或自动化测试已通过。

## 需求完整性（Requirement Completeness）

- [ ] CHK001 规格是否完整描述双文件输入、字段选择、分类统计、明细查看及完整导出的业务范围？ [Completeness, Spec §Input, Spec §FR-001–FR-003, Spec §FR-008–FR-012]
- [ ] CHK002 规格是否明确每个文件分别选择一个唯一标识字段与一个金额字段，并说明两列必须不同、双方列名可不同？ [Completeness, Spec §FR-002]
- [ ] CHK003 规格是否明确输入编码、分隔符、表头、引用字段、换行及行宽约束，避免读者自行猜测可接受的 CSV 格式？ [Completeness, Spec §FR-004–FR-005, Spec §EC-01–EC-02, Spec §EC-09]
- [ ] CHK004 规格是否同时定义记录数与原始字节数上限、包含边界的含义，以及表头和引用内换行的计数规则？ [Completeness, Spec §Clarifications, Spec §FR-004]
- [ ] CHK005 规格是否列明明细与导出的必要字段、缺失侧表示和原始金额保留要求，使追溯所需信息没有遗漏？ [Completeness, Spec §FR-010–FR-012, Spec §FR-015]
- [ ] CHK006 规格是否区分零字节文件、仅有合法表头的文件、零条对账结果和数量为零的类别，并分别定义其要求？ [Coverage, Spec §EC-01, Spec §User Story 1, Spec §User Story 3, Spec §FR-005, Spec §FR-012]

## 用户故事清晰性（Requirement Clarity）

- [ ] CHK007 四个用户故事是否分别明确使用者、业务目标与获得的价值，且没有将技术工作误写成用户目标？ [Clarity, Spec §User Story 1–4]
- [ ] CHK008 各故事的优先级及理由是否足以解释核心对账与错误处理优先于明细和导出，同时不把较低优先级误解为排除 MVP 必需功能？ [Clarity, Spec §User Story 1–4, Spec §Input]
- [ ] CHK009 各故事的 Independent Test 是否写明所需数据或已有结果等前提，使独立验收的含义与故事之间的依赖关系清楚？ [Clarity, Spec §User Story 1–4]
- [ ] CHK010 故事中的“金额一致”“金额不同”“仅文件一”“仅文件二”是否与功能需求采用相同定义，且不混淆记录存在性与金额零值？ [Consistency, Spec §User Story 1, Spec §User Story 3, Spec §FR-008, Spec §FR-010]
- [ ] CHK011 基准数据、双方字段对应关系及预期分类是否描述充分，使读者无需补充隐含数据也能理解故事的验收条件？ [Clarity, Spec §User Story 1, Spec §User Story 3–4, Spec §SC-001]
- [ ] CHK012 修正错误、重新对账和原结果失效的故事描述是否明确前后状态，避免“旧成功结果仍有效”的不同解读？ [Clarity, Spec §User Story 2, Spec §FR-014, Spec §SC-006]

## 验收标准可验证性（Acceptance Criteria Quality）

- [ ] CHK013 各验收场景是否给出可识别的前置条件、触发条件和客观预期，且不依赖“正确”“完整”等无判据形容词？ [Measurability, Spec §User Story 1–4]
- [ ] CHK014 SC-001 的四类数量与具体标识归属是否均有明确依据，使“分类全部正确”不只是汇总数量相等？ [Measurability, Spec §SC-001, Spec §User Story 1, Spec §User Story 3]
- [ ] CHK015 SC-002 与 SC-003 是否分别定义恰好达到容量上限和仅超过一个上限的条件，避免一个错误掩盖另一项规则未被定义？ [Measurability, Spec §FR-004, Spec §SC-002–SC-003]
- [ ] CHK016 成功标准中的“100%”“所有样例”和“每一种错误样例”是否能明确对应有限的场景集合，而非没有边界的正确性承诺？ [Measurability, Spec §EC-01–EC-10, Spec §SC-002–SC-004]
- [ ] CHK017 完整用户流程的验收标准是否明确所需提示、输入与完成标志，使“仅依靠界面提示”有一致的评审依据？ [Measurability, Spec §SC-005, Spec §User Story 1–4]
- [ ] CHK018 规格是否明确区分完整结果生成、CSV 导出准备和外部软件读取或本地保存的责任边界，使“导出成功”不会产生冲突的验收解释？ [Ambiguity, Spec §FR-012, Spec §SC-004, Spec §Assumptions]

## 数据错误与恢复覆盖（Scenario & Edge Case Coverage）

- [ ] CHK019 规格是否覆盖缺少文件、字段未选全、不存在的字段及同侧选择相同列等无效前提，并定义阻止生成结果的要求？ [Coverage, Spec §User Story 2, Spec §FR-002–FR-003]
- [ ] CHK020 规格是否定义损坏结构、非法编码、空白或重复表头、不等宽及空白数据记录的错误要求，而不依赖静默修复或跳过？ [Coverage, Spec §EC-01–EC-02, Spec §EC-10, Spec §FR-005, Spec §FR-013]
- [ ] CHK021 空或全空白标识、重复标识及完全重复行的处置是否均有明确要求，包括重复来源的定位信息？ [Coverage, Spec §EC-03–EC-04, Spec §FR-006, Spec §FR-013]
- [ ] CHK022 金额格式规则是否足以区分允许的符号、数字、小数及两端空格，与空值、特殊值、科学计数和千位表示等错误格式？ [Clarity, Spec §EC-05–EC-07, Spec §FR-007]
- [ ] CHK023 规格是否明确错误提示必须包含的文件、记录、字段和原因，以及无法定位位置与只报告首错时的合理边界？ [Completeness, Spec §User Story 2, Spec §FR-013]
- [ ] CHK024 规格是否分别定义输入或处理失败、导出失败、输入修正后重试的要求，并明确哪些状态禁止部分结果或导出？ [Coverage, Spec §User Story 2, Spec §User Story 4, Spec §FR-012–FR-014, Spec §SC-006]

## 对账准确性与一致性（Requirement Consistency）

- [ ] CHK025 四种类别的定义是否互斥且穷尽标识并集，并明确每个标识恰好对应一条结果？ [Consistency, Spec §FR-008]
- [ ] CHK026 标识按原始文本匹配的规则是否贯穿匹配、明细和导出，包括前导零、大小写及非全空白文本中的空白？ [Consistency, Spec §EC-04, Spec §FR-006, Spec §FR-010–FR-012]
- [ ] CHK027 金额按精确数值比较、不同小数表示可相等、不采用容差或舍入及原文保留等要求是否彼此相容？ [Consistency, Spec §EC-06–EC-07, Spec §FR-007, Spec §FR-010–FR-012]
- [ ] CHK028 规格是否明确总结果数、四类之和及双方输入记录数之间的三项关系，使重复或遗漏可由客观规则识别？ [Measurability, Spec §FR-009, Spec §SC-002]
- [ ] CHK029 规格是否一致区分缺失记录与金额为零，并保证统计、明细和导出的缺失侧语义相容？ [Consistency, Spec §FR-008, Spec §FR-010–FR-012]
- [ ] CHK030 原输入不变、来源可追溯、重复对账结果一致以及导出不受类别视图影响等要求是否与对应场景和成功标准一致？ [Consistency, Spec §User Story 1, Spec §User Story 4, Spec §FR-011–FR-012, Spec §FR-015, Spec §SC-004]

## 范围、依赖与假设（Dependencies & Assumptions）

- [ ] CHK031 MVP 的必需能力与明确排除的登录、数据库、云部署、AI 分析等内容是否在规格与计划中保持一致？ [Consistency, Spec §Input, Spec §Assumptions, Plan §Technical Context]
- [ ] CHK032 单字段标识、单金额字段、双文件范围及不做模糊匹配、复合键、批处理和自动清洗的边界是否明确，避免被故事中的宽泛措辞扩展？ [Clarity, Spec §FR-001–FR-002, Spec §Assumptions]
- [ ] CHK033 相同币种和业务含义、用户理解字段及提供合规文件等前提是否明确标为假设，而非被当作工具可以自动判断的能力？ [Assumption, Spec §Assumptions]
- [ ] CHK034 输入容量、当前会话范围及暂不设置耗时、并发、高可用指标的取舍是否明确，避免“不限制指标”被解释为无限能力承诺？ [Clarity, Spec §FR-004, Spec §Assumptions, Plan §Technical Context]
- [ ] CHK035 设计中进一步细化的金额字符集合、CSV 合法引用及导出字段语义，是否能追溯到规格要求或明确记录的假设，而非形成规格之外的隐性业务规则？ [Ambiguity, Spec §FR-004, Spec §FR-007, Spec §FR-011–FR-012, Spec §Assumptions, Plan §Validation & Requirement Traceability]
- [ ] CHK036 不要求导出未选字段、保留原始文本、外部软件自动类型推断不在范围内及不提供历史恢复等边界是否清楚且相互一致？ [Consistency, Spec §FR-010–FR-012, Spec §Assumptions]

## Notes

- 每项仅评审需求是否完整、清楚、一致、可客观验收；不执行产品测试，也不自动给出通过结论。
- `[Spec §FR/SC/EC]` 对应规格中的原编号；`User Story`、`Assumptions` 等按原章节定位。
  `Ambiguity` 表示需审视定义是否充分，不预判已经存在缺陷；设计只作为一致性上下文。
- 若发现缺漏或冲突，在对应条目下记录证据、未决问题及规格位置，再由需求维护流程处理；
  本次清单生成不改写规格、宪法、设计或已有检查清单。
- `$speckit-implement` 将读取清单状态作为门槛，不得代替评审者修改勾选标记。
- `checklists/requirements.md` 为 `$speckit-specify` / `$speckit-clarify` 维护的独立内置清单，
  本文件不复用其已勾选状态，也不改变其生命周期。
- 本轮未提出上下文问题：用户已明确六个重点及仅生成清单的范围，采用标准深度即可。
