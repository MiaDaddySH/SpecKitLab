from decimal import Decimal, localcontext

import pytest

from datamatch_lite.models import FileRole, ParsedCsv, RawRow, Selection, Source
from datamatch_lite.validation import validate_file


def parsed(rows, headers=("id", "amount")):
    return ParsedCsv(Source(FileRole.FILE1, "a.csv", 0, "0" * 64), headers,
                     tuple(RawRow(i, tuple(row)) for i, row in enumerate(rows, 1)))


@pytest.mark.parametrize("raw", ["10", "10.00", "-0", "+2.50", " 2.50 ", "-2.50", "0.10", "001.20"])
def test_amount_is_exact_and_raw_is_retained(raw):
    result = validate_file(parsed([("001", raw)]), Selection("id", "amount"))
    record = result.records[0]
    assert record.amount_raw == raw
    assert record.amount_value == Decimal(raw.strip(" "))
    assert record.amount_value.is_finite()
    assert record.key == "001" and record.record_number == 1


def test_identity_is_exact_text():
    keys = ["001", "1", "a", "A", " A", "A ", "NA", "中文"]
    result = validate_file(parsed([(key, "1") for key in keys]), Selection("id", "amount"))
    assert [r.key for r in result.records] == keys


def test_long_amount_ignores_context_precision():
    raw = "123456789012345678901234567890.0100"
    with localcontext() as context:
        context.prec = 3
        record = validate_file(parsed([("a", raw)]), Selection("id", "amount")).records[0]
        assert str(record.amount_value) == raw
        assert record.amount_raw == raw


def test_columns_selected_by_exact_name_not_position():
    result = validate_file(parsed([("unused", "2.5", "a")], ("note", "total", "key")),
                           Selection("key", "total"))
    assert result.records[0].key == "a"
    assert result.records[0].amount_value == Decimal("2.5")


def test_header_only_validation_is_success():
    assert validate_file(parsed([]), Selection("id", "amount")).records == ()
