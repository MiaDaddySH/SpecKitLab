import pytest

from datamatch_lite.csv_io import MAX_FILE_BYTES, parse_csv
from datamatch_lite.models import FileRole, InputValidationError, Selection
from datamatch_lite.reconciliation import reconcile
from datamatch_lite.validation import validate_file


def test_ten_thousand_rows_each(csv_bytes):
    data = csv_bytes(["id", "amount"], ((str(i), "1") for i in range(10_000)))
    left = validate_file(parse_csv(data, FileRole.FILE1, "a.csv"), Selection("id", "amount"))
    right = validate_file(parse_csv(data, FileRole.FILE2, "b.csv"), Selection("id", "amount"))
    assert reconcile(left, right).summary.matched == 10_000


def test_exact_byte_limit_and_big_field():
    prefix = b"id,amount,note\na,1,"
    data = prefix + b"x" * (MAX_FILE_BYTES-len(prefix)-1) + b"\n"
    assert len(data) == MAX_FILE_BYTES
    parsed = parse_csv(data, FileRole.FILE1, "large.csv")
    assert len(parsed.rows[0].cells[2]) > 128*1024
    assert validate_file(parsed, Selection("id", "amount")).records[0].key == "a"


def test_one_byte_over_limit():
    data = b"id,amount,note\na,1," + b"x" * MAX_FILE_BYTES
    data = data[:MAX_FILE_BYTES] + b"\n"
    assert len(data) == MAX_FILE_BYTES+1
    with pytest.raises(InputValidationError) as caught:
        parse_csv(data, FileRole.FILE2, "large.csv")
    assert caught.value.issue.code == "SIZE_LIMIT"


def test_one_row_over_limit(csv_bytes):
    data = csv_bytes(["id", "amount"], ((str(i), "1") for i in range(10_001)))
    assert len(data) < MAX_FILE_BYTES
    with pytest.raises(InputValidationError) as caught:
        parse_csv(data, FileRole.FILE1, "many.csv")
    assert caught.value.issue.code == "ROW_LIMIT"
    assert caught.value.issue.record_numbers == (10_001,)


def test_many_physical_lines_are_one_logical_record(csv_bytes):
    data = csv_bytes(["id", "amount", "note"], [("a", "1", "line\n"*10_001)])
    parsed = parse_csv(data, FileRole.FILE1, "multiline.csv")
    assert len(parsed.rows) == 1 and parsed.rows[0].record_number == 1
