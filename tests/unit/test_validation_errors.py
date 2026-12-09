import pytest

from datamatch_lite.csv_io import parse_csv
from datamatch_lite.models import FileRole, InputValidationError, Selection
from datamatch_lite.validation import validate_file


@pytest.mark.parametrize("amount", ["", " ", "abc", "NaN", "Infinity", "1e3", "1,000", "$1", "１", "1_000", "\t1", "1\t", "\u00a01", ".5", "1."])
def test_invalid_amount_is_not_zero_or_skipped(csv_bytes, amount):
    data = csv_bytes(["id", "amount"], [("a", "1"), ("b", amount)])
    parsed = parse_csv(data, FileRole.FILE1, "bad.csv")
    with pytest.raises(InputValidationError) as caught:
        validate_file(parsed, Selection("id", "amount"))
    issue = caught.value.issue
    assert (issue.code, issue.record_numbers, issue.field) == ("AMOUNT_INVALID", (2,), "amount")
    assert issue.role == FileRole.FILE1 and issue.filename == "bad.csv"
    assert data == csv_bytes(["id", "amount"], [("a", "1"), ("b", amount)])


@pytest.mark.parametrize("key", ["", " ", "\t", "\u3000"])
def test_blank_key(csv_bytes, key):
    parsed = parse_csv(csv_bytes(["id", "amount"], [(key, "1")]), FileRole.FILE1, "a.csv")
    with pytest.raises(InputValidationError) as caught:
        validate_file(parsed, Selection("id", "amount"))
    assert caught.value.issue.code == "KEY_EMPTY"
    assert caught.value.issue.field == "id"


@pytest.mark.parametrize("second_amount", ["1", "2"])
@pytest.mark.parametrize("key", ["a", " 001 ", 'A\n"q'])
def test_duplicate_including_identical_row(csv_bytes, second_amount, key):
    original = csv_bytes(["id", "amount"], [(key, "1"), (key, second_amount)])
    parsed = parse_csv(original, FileRole.FILE2, "a.csv")
    with pytest.raises(InputValidationError) as caught:
        validate_file(parsed, Selection("id", "amount"))
    issue = caught.value.issue
    assert (issue.code, issue.role, issue.filename, issue.record_numbers, issue.field) == (
        "KEY_DUPLICATE", FileRole.FILE2, "a.csv", (1, 2), "id",
    )
    message = str(issue)
    assert "文件二" in message and "a.csv" in message and "数据记录 1, 2" in message
    assert "字段 id" in message and repr(key) in message
    assert original == csv_bytes(["id", "amount"], [(key, "1"), (key, second_amount)])
    assert len(parsed.rows) == 2


@pytest.mark.parametrize("selection", [None, Selection("id", "id"), Selection("missing", "amount"), Selection("id", "missing")])
def test_invalid_selection(selection):
    parsed = parse_csv(b"id,amount\na,1\n", FileRole.FILE1, "a.csv")
    with pytest.raises(InputValidationError) as caught:
        validate_file(parsed, selection)
    assert caught.value.issue.code == "SELECTION_INVALID"
