import pytest

from datamatch_lite.csv_io import parse_csv
from datamatch_lite.models import FileRole, InputValidationError


@pytest.mark.parametrize("data,code,number", [
    (None, "INPUT_MISSING", None), ("text", "READ_ERROR", None),
    (b"\xff", "ENCODING_ERROR", None), (b"\xef\xbb\xbf", "HEADER_INVALID", None),
    (b"\n", "HEADER_INVALID", None), (b" ,amount\n", "HEADER_INVALID", None),
    (b"id,id\n", "HEADER_INVALID", None), (b"id,amount\n\n", "ROW_INVALID", 1),
    (b"id,amount\n , \n", "ROW_INVALID", 1),
    (b"id,amount\na\n", "ROW_INVALID", 1),
    (b'id,amount\na,1"2\n', "CSV_SYNTAX", 1),
    (b'id,amount\na,"1"x\n', "CSV_SYNTAX", 1),
    (b'id,amount\na,"1\n', "CSV_SYNTAX", 1),
    (b"id,amount\ra,1\r", "CSV_SYNTAX", None),
    (b"id,amount\na,1\r", "CSV_SYNTAX", 1),
])
def test_error_has_provenance(data, code, number):
    with pytest.raises(InputValidationError) as caught:
        parse_csv(data, FileRole.FILE2, "bad.csv")
    issue = caught.value.issue
    assert issue.code == code
    assert issue.role == FileRole.FILE2 and issue.filename == "bad.csv"
    if number is not None:
        assert number in issue.record_numbers
    assert issue.message


def test_multiline_records_do_not_change_error_record_number():
    data = b'id,amount,note\na,1,"two\nlines"\nb,2\n'
    with pytest.raises(InputValidationError) as caught:
        parse_csv(data, FileRole.FILE1, "rows.csv")
    assert caught.value.issue.record_numbers == (2,)
    assert caught.value.issue.physical_line == 4
