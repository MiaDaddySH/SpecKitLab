# CSV Input & Export Contract

此契约约束本功能对用户暴露的文件接口，不是独立 Web API。
需求依据：[FR-004–FR-013](../spec.md)。

## 输入格式

- 两个独立文件，各自一个表头行，逗号分隔，UTF-8，可带文件开头 BOM。
- 接受 LF 与 CRLF；不接受引用外的孤立 CR。引用内的原始 CR/LF 字符必须保留。
- 分隔符固定 `,`，引用符固定双引号，双引号字段内部用连续两个双引号表示一个原始双引号。
  不使用反斜杠转义，不自动跳过分隔符后的空格。
- 引用字段必须以字段起始双引号开始；结束引号后仅可为逗号、合法记录结束或文件结束。
  非引用字段内的裸双引号、引用未闭合或结束后额外字符均为 CSV_SYNTAX。
  用轻量四状态（字段起始、非引用中、引用中、引用结束）扫描检查引用边界，
  实际字段解析交给 `csv.reader(strict=True)`，不实现第二套分列算法。
- 解码流使用 `newline=''`，禁止预先 `splitlines()`、换行替换、strip 整个文件。
  最后一条记录可有一个终止符；额外空白数据记录必须报错，不跳过。
- 表头名称保留原文；空或全空白名称及精确重复名称报错。
  数据区每条记录列数必须与表头一致，选中标识和金额以外的空单元格允许存在。
- 表头不计入数据记录数。一个被引用字段中的多行仍属于一条逻辑记录。
- 原始文件大小最多 5,242,880 字节且数据记录最多 10,000；边界包含在内。
  必须读到文件结束以确认没有多余数据，或在发现首个明确错误时失败；不能只读取前 10,000 条并宣称成功。
- 单字段大小不得受解析器默认 128 Ki 字符限制误拒绝，仍以文件总体容量为边界。
- 标识/金额及字段选择规则见 [data-model.md](../data-model.md)，不依赖扩展名/MIME 判断内容有效性。

## 导出格式

- UTF-8，无 BOM，逗号分隔，CRLF 作为记录终止符；所有字段均双引号引用（QUOTE_ALL），
  内部双引号双写。该格式保证包含 CR、LF、逗号及引号的原值可重读。
- 文件名建议 `datamatch-result.csv`，MIME `text/csv`；包含一次完整成功对账的全部结果，
  不受明细类别筛选影响。不追加统计尾行；统计可以由 category 重建。
- 以下 12 列顺序固定，即使结果为空也输出这些表头；不输出 DataFrame 索引。

| 列名 | 值 |
| --- | --- |
| key | 原始匹配标识 |
| category | matched / amount_mismatch / only_file1 / only_file2 |
| file1_name | 文件一原始名称 |
| file1_id_field | 文件一选用的标识列原名 |
| file1_amount_field | 文件一选用的金额列原名 |
| file1_record_number | 来源逻辑记录序号，无记录为空串 |
| file1_amount_raw | 文件一原始金额字段文本，无记录为空串 |
| file2_name | 文件二原始名称 |
| file2_id_field | 文件二选用的标识列原名 |
| file2_amount_field | 文件二选用的金额列原名 |
| file2_record_number | 来源逻辑记录序号，无记录为空串 |
| file2_amount_raw | 文件二原始金额字段文本，无记录为空串 |

文件角色由列名前缀明确表达，即使文件名相同也不会混淆。
缺失侧仍保留该次输入文件的名称及选择列；仅记录序号与金额为空。
金额零导出为其原始文本（如 `0`），绝不能因缺失转换成零。
category 对应中文标签：matched=金额一致，amount_mismatch=金额不同，
only_file1=仅文件一，only_file2=仅文件二。

## 基准示例

文件一 `file1.csv`：

```csv
id,amount
A100,10
A200,20
A300,30
```

文件二 `file2.csv`：

```csv
record_id,total
A100,10.00
A200,25
A400,40
```

导出内容（代码块仅展示文本；实际记录使用 CRLF）：

```csv
"key","category","file1_name","file1_id_field","file1_amount_field","file1_record_number","file1_amount_raw","file2_name","file2_id_field","file2_amount_field","file2_record_number","file2_amount_raw"
"A100","matched","file1.csv","id","amount","1","10","file2.csv","record_id","total","1","10.00"
"A200","amount_mismatch","file1.csv","id","amount","2","20","file2.csv","record_id","total","2","25"
"A300","only_file1","file1.csv","id","amount","3","30","file2.csv","record_id","total","",""
"A400","only_file2","file1.csv","id","amount","","","file2.csv","record_id","total","3","40"
```

## 往返与范围

序列化以原始字符串为来源，不从 Decimal 格式化回文本，也不从 DataFrame 导出。
重新以 CSV 文本读取，12 列应与源结果逐字段一致，标识前导零和金额两端空格均保持。
导出是结果格式，不保证可直接作为本工具的两份原始业务输入重新对账。
外部表格软件的自动类型转换不受本工具控制；报价引用不应被描述成对外部公式执行的防护。
不为兼容外部软件而给原始字段加前缀或修改文本。
导出可能超过输入限额；不可把 5 MiB 输入限额直接套用到结果下载。
