"""Strict CSV input; raw text and logical provenance are never inferred."""
import csv
import hashlib
import io

from .models import ErrorIssue, ExportError, FileRole, InputValidationError, ParsedCsv, RawRow, Source, ReconciliationResult

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_RECORDS = 10_000
csv.field_size_limit(max(csv.field_size_limit(), MAX_FILE_BYTES))


def _check_quoting(text: str, role: FileRole, filename: str) -> None:
    # 0 field start, 1 unquoted, 2 quoted, 3 after a quote.
    state = 0
    record = 0
    line = 1
    index = 0

    def fail(message):
        raise InputValidationError(ErrorIssue(
            "CSV_SYNTAX", message, role, filename,
            (record,) if record else (), physical_line=line,
        ))

    while index < len(text):
        char = text[index]
        if state == 2:
            if char == '"':
                state = 3
            elif char == "\n":
                line += 1
        elif char in "\r\n":
            if char == "\r":
                if index + 1 >= len(text) or text[index + 1] != "\n":
                    fail("引用字段外只允许 LF 或 CRLF 行终止符")
                index += 1
            state = 0
            record += 1
            line += 1
        elif state == 3:
            if char == '"':
                state = 2
            elif char == ",":
                state = 0
            else:
                fail("结束引号后只允许分隔符或记录结束")
        elif char == ",":
            state = 0
        elif char == '"':
            if state != 0:
                fail("非引用字段内不能包含裸双引号")
            state = 2
        else:
            state = 1
        index += 1
    if state == 2:
        fail("引用字段的双引号未闭合")


def parse_csv(data: bytes, role: FileRole, filename: str) -> ParsedCsv:
    def fail(code, message, numbers=(), field=None, line=None):
        raise InputValidationError(ErrorIssue(code, message, role, filename, numbers, field, line))

    if data is None:
        fail("INPUT_MISSING", "请提供 CSV 文件")
    if not isinstance(data, bytes):
        fail("READ_ERROR", "文件内容必须是可读取的字节数据")
    if len(data) > MAX_FILE_BYTES:
        fail("SIZE_LIMIT", f"文件为 {len(data)} 字节，超过 {MAX_FILE_BYTES} 字节上限")
    try:
        text = data.decode("utf-8-sig", errors="strict")
    except UnicodeDecodeError as error:
        fail("ENCODING_ERROR", f"不是有效的 UTF-8 文件，字节位置 {error.start}")
    _check_quoting(text, role, filename)
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=",", quotechar='"',
                        doublequote=True, skipinitialspace=False, strict=True)
    try:
        headers = next(reader, None)
        if not headers:
            fail("HEADER_INVALID", "文件缺少有效表头")
        seen = set()
        for name in headers:
            if not name or name.isspace():
                fail("HEADER_INVALID", "表头名称不得为空或全部空白", field=name)
            if name in seen:
                fail("HEADER_INVALID", "表头名称重复", field=name)
            seen.add(name)
        rows = []
        for number, cells in enumerate(reader, 1):
            if number > MAX_RECORDS:
                fail("ROW_LIMIT", f"超过 {MAX_RECORDS} 条数据记录上限", (number,))
            if len(cells) != len(headers):
                fail("ROW_INVALID", "数据列数与表头不一致", (number,), line=reader.line_num)
            if not any(cell and not cell.isspace() for cell in cells):
                fail("ROW_INVALID", "数据区不得包含空白记录", (number,), line=reader.line_num)
            rows.append(RawRow(number, tuple(cells)))
    except csv.Error as error:
        fail("CSV_SYNTAX", f"CSV 结构无法解析：{error}", line=reader.line_num)
    source = Source(role, filename, len(data), hashlib.sha256(data).hexdigest())
    return ParsedCsv(source, tuple(headers), tuple(rows))


EXPORT_COLUMNS = (
    "key", "category", "file1_name", "file1_id_field", "file1_amount_field",
    "file1_record_number", "file1_amount_raw", "file2_name", "file2_id_field",
    "file2_amount_field", "file2_record_number", "file2_amount_raw",
)


def _metadata(result):
    first, second = result.file1, result.file2
    return (first.source.filename, first.selection.id_field, first.selection.amount_field,
            second.source.filename, second.selection.id_field, second.selection.amount_field)


def _export_rows(result):
    metadata = _metadata(result)
    for row in result.rows:
        first, second = row.file1_record, row.file2_record
        yield (row.key, row.category.value, *metadata[:3],
               str(first.record_number) if first is not None else "",
               first.amount_raw if first is not None else "", *metadata[3:],
               str(second.record_number) if second is not None else "",
               second.amount_raw if second is not None else "")


def _field_bytes(text):
    # QUOTE_ALL: UTF-8 bytes + doubled internal quotes + two enclosing quotes.
    return len(text.encode("utf-8")) + text.count('"') + 2


def _measure_export(result):
    separators = len(EXPORT_COLUMNS) - 1 + 2  # commas and CRLF
    size = sum(_field_bytes(value) for value in EXPORT_COLUMNS) + separators
    # Count shared metadata once, never encode a multi-MiB field name per record.
    shared = sum(_field_bytes(value) for value in _metadata(result)) + separators
    for row in _export_rows(result):
        size += shared + sum(_field_bytes(row[index]) for index in (0, 1, 5, 6, 10, 11))
    return size


def _serialize_result(result):
    buffer = io.BytesIO()
    with io.TextIOWrapper(buffer, encoding="utf-8", newline="") as text:
        writer = csv.writer(text, delimiter=",", quotechar='"', doublequote=True,
                            quoting=csv.QUOTE_ALL, lineterminator="\r\n")
        writer.writerow(EXPORT_COLUMNS)
        writer.writerows(_export_rows(result))
        text.flush()
        return buffer.getvalue()


def export_csv(result: ReconciliationResult, *, max_bytes: int) -> bytes:
    if type(max_bytes) is not int or max_bytes <= 0:
        raise ExportError(ErrorIssue("CONFIG_INVALID", "导出字节上限必须为正整数"))
    try:
        expected = _measure_export(result)
        if expected > max_bytes:
            raise ExportError(ErrorIssue(
                "EXPORT_LIMIT", f"预计 CSV 为 {expected} 字节，超过当前 {max_bytes} 字节上限；"
                "可调大 DATAMATCH_EXPORT_MAX_MIB 后重启应用并重试。对账结果保持有效。",
            ))
        data = _serialize_result(result)
        if len(data) != expected or len(data) > max_bytes:
            raise ValueError("导出大小与预检结果不一致")
        return data
    except ExportError:
        raise
    except Exception as error:
        raise ExportError(ErrorIssue(
            "EXPORT_ERROR", f"CSV 准备失败（{type(error).__name__}）；文件一 {result.file1.source.filename}，"
            f"文件二 {result.file2.source.filename}。请重试。",
        )) from error
