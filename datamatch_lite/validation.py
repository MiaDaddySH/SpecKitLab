"""Field and business validation; Decimal is constructed directly from text."""
import re
from decimal import Decimal, InvalidOperation

from .models import ErrorIssue, InputValidationError, ParsedCsv, Selection, ValidatedFile, ValidatedRecord

_AMOUNT = re.compile(r"[+-]?[0-9]+(?:\.[0-9]+)?")


def validate_file(parsed: ParsedCsv, selection: Selection) -> ValidatedFile:
    def fail(code, message, numbers=(), field=None):
        raise InputValidationError(ErrorIssue(
            code, message, parsed.source.role, parsed.source.filename, numbers, field,
        ))

    if selection is None:
        fail("SELECTION_INVALID", "请选择唯一标识字段和金额字段")
    if (selection.id_field not in parsed.headers or selection.amount_field not in parsed.headers
            or selection.id_field == selection.amount_field):
        fail("SELECTION_INVALID", "必须选择两个存在且不同的字段", field=f"{selection.id_field} / {selection.amount_field}")
    id_index = parsed.headers.index(selection.id_field)
    amount_index = parsed.headers.index(selection.amount_field)
    seen = {}
    records = []
    for row in parsed.rows:
        key = row.cells[id_index]
        if not key or key.isspace():
            fail("KEY_EMPTY", "唯一标识不得为空或全部空白", (row.record_number,), selection.id_field)
        if key in seen:
            fail("KEY_DUPLICATE", f"同一文件中的唯一标识 {key!r} 重复", (seen[key], row.record_number), selection.id_field)
        seen[key] = row.record_number
        raw = row.cells[amount_index]
        value_text = raw.strip(" ")
        if not _AMOUNT.fullmatch(value_text):
            fail("AMOUNT_INVALID", "金额必须是允许正负号的 ASCII 十进制数", (row.record_number,), selection.amount_field)
        try:
            value = Decimal(value_text)
        except (InvalidOperation, ValueError):
            fail("AMOUNT_INVALID", "金额无法精确解析", (row.record_number,), selection.amount_field)
        if not value.is_finite():
            fail("AMOUNT_INVALID", "金额必须为有限数值", (row.record_number,), selection.amount_field)
        records.append(ValidatedRecord(row.record_number, key, raw, value))
    return ValidatedFile(parsed.source, selection, tuple(records))
