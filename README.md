# DataMatch Lite

用于学习 Spec-Driven Development 的小型 CSV 数据对账工具。
上传两个 CSV，分别选择唯一标识和金额字段，查看四类数量与明细，并导出完整结果。

## 启动

当前工作区已经准备好 Python 3.12 虚拟环境，可直接运行：

```sh
.venv/bin/python -m streamlit run app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

然后访问终端提供的本地地址（默认 http://127.0.0.1:8501）。

在新的环境中先安装 Python 3.12，再从仓库根执行：

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python -m streamlit run app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

Windows 使用 `.venv\Scripts\activate` 激活环境。依赖固定在 `requirements.txt`；
当前验证环境为 macOS、Python 3.12.16，Streamlit 1.67.0、Pandas 3.1.2、pytest 9.0.2。

## 使用

1. 上传“文件一”和“文件二”。两份 CSV 可以使用不同列名。
2. 分别选择唯一标识字段与金额字段，同一文件必须选择两个不同字段。
3. 开始对账，查看金额一致、金额不同、仅文件一、仅文件二及总记录数。
4. 选择类别查看明细；双方文件名和字段选择在明细上下文中显示。
5. 准备 CSV，然后下载。即使当前只查看一个类别，导出仍包含完整结果。

任何文件或字段变化都会使旧结果和旧下载失效。只有表头的有效文件表示零条记录，
两侧均零条时仍可导出结果表头。当前会话的数据只保留在内存中，不提供历史恢复。

## 输入与金额规则

- 每文件最多 5 MiB（5,242,880 原始字节）且最多 10,000 条数据记录，上限包含边界。
- UTF-8，可带 BOM；逗号分隔，有非空且不重复的表头；支持 LF、CRLF 及合法引用中的换行、逗号和双引号。
- 标识按原始文本匹配：`001` 与 `1`、`a` 与 `A` 不相同；空白或重复标识明确报错，不跳过或合并。
- 金额支持 ASCII 十进制数、正负号及两端普通空格。`10` 与 `10.00` 数值相等；不做舍入或容差比较。
- 不接受科学计数、千位分隔、货币符号、特殊值、全角数字、`.5`、`1.` 等格式。
- 任何无效输入使整次对账失败，错误提示包含可定位的文件、记录、字段和原因。

核心使用 Python Decimal，Pandas 只负责文本展示，Streamlit 仅用于界面。

## 导出容量

默认上限为 64 MiB。需要更大容量时调整环境变量并重启应用，例如：

```sh
export DATAMATCH_EXPORT_MAX_MIB=128
.venv/bin/python -m streamlit run app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

PowerShell 使用 `$env:DATAMATCH_EXPORT_MAX_MIB="128"`。
配置必须为正整数 ASCII MiB 值；非法配置禁用导出并提示修正，仍可对账。
应用先准确计算最终 CSV 字节数，再生成文件。超限或导出失败会明确提示，保留有效对账结果，
不生成部分文件。提高上限后按新限额重试；仍需当前运行环境有足够资源。

导出为 UTF-8、CRLF、所有字段带双引号的 12 列 CSV，保留原始标识、金额及双方来源。
类别值为 `matched`、`amount_mismatch`、`only_file1`、`only_file2`。
外部表格软件可能自行推断数字类型，需按文本导入才能保持前导零等文本表示。
“CSV 准备完成”表示应用已提供完整下载内容，不表示浏览器已保存到磁盘。

## 测试与设计资料

```sh
.venv/bin/python -m pytest -q
.venv/bin/python -m pytest tests/unit -q
.venv/bin/python -m pytest tests/integration -q
.venv/bin/python -m pytest tests/ui -q
```

测试覆盖金额精度、CSV 错误、容量边界、20,000 条结果、导出往返、超限预检、配置调整和界面失效状态。
149 项自动化测试已通过。AppTest 验证控件流程；Safari 真实浏览器上传、下载、磁盘文件及容量边界核验已完成，详见验收记录。

- [需求规格](specs/001-csv-reconciliation/spec.md)
- [技术计划](specs/001-csv-reconciliation/plan.md)
- [运行及验收场景](specs/001-csv-reconciliation/quickstart.md)
- [CSV 文件契约](specs/001-csv-reconciliation/contracts/csv-format.md)
- [任务列表](specs/001-csv-reconciliation/tasks.md)
- [验收记录](specs/001-csv-reconciliation/validation.md)

MVP 不包含登录、数据库、独立 Web API、微服务、云部署或 AI 分析。
