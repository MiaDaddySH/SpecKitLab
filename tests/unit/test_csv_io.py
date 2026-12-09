import hashlib

import pytest

from datamatch_lite.csv_io import parse_csv
from datamatch_lite.models import FileRole, InputValidationError


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
@pytest.mark.parametrize("bom", [False, True])
def test_text_and_source_are_preserved(csv_bytes, newline, bom):
    data = csv_bytes(["id", "amount", "extra"], [
        ["001", " 10.00 ", '中文,"引号"\r\n第二行'],
        ["NA", "-0", ""],
    ], newline=newline, bom=bom)
    parsed = parse_csv(data, FileRole.FILE1, "同名.csv")
    assert parsed.headers == ("id", "amount", "extra")
    assert parsed.rows[0].cells == ("001", " 10.00 ", '中文,"引号"\r\n第二行')
    assert [row.record_number for row in parsed.rows] == [1, 2]
    assert parsed.source.role == FileRole.FILE1
    assert parsed.source.filename == "同名.csv"
    assert parsed.source.size_bytes == len(data)
    assert parsed.source.content_sha256 == hashlib.sha256(data).hexdigest()


@pytest.mark.parametrize("data", [b"id,amount", b"id,amount\n", b"id,amount\r\n"])
def test_header_only_is_empty_success(data):
    assert parse_csv(data, FileRole.FILE2, "empty.csv").rows == ()


@pytest.mark.parametrize("data", [b"id,amount\na,1", b"id,amount\na,1\n"])
def test_optional_final_terminator(data):
    assert parse_csv(data, FileRole.FILE1, "data.csv").rows[0].cells == ("a", "1")


@pytest.mark.parametrize("data,code", [
    (b"", "HEADER_INVALID"), (b"id,id\n", "HEADER_INVALID"),
    (b"id,amount\na,1,extra\n", "ROW_INVALID"),
    (b'id,amount\na,"1\n', "CSV_SYNTAX"),
])
def test_basic_structural_rejection(data, code):
    with pytest.raises(InputValidationError) as caught:
        parse_csv(data, FileRole.FILE1, "bad.csv")
    assert caught.value.issue.code == code
