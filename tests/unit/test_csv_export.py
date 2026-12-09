import csv
import io
from dataclasses import replace

import pytest

from datamatch_lite import csv_io
from datamatch_lite.models import ExportError

HEADER = ["key", "category", "file1_name", "file1_id_field", "file1_amount_field", "file1_record_number", "file1_amount_raw", "file2_name", "file2_id_field", "file2_amount_field", "file2_record_number", "file2_amount_raw"]


def read(data):
    return list(csv.reader(io.StringIO(data.decode("utf-8"), newline=""), strict=True))


def test_exact_schema_empty_result_and_missing_values(make_result):
    result = make_result([("001", " 10.00 "), ("NA", "0")], [("001", "10"), ("other", "-0")])
    data = csv_io.export_csv(result, max_bytes=1_000_000)
    rows = read(data)
    assert rows[0] == HEADER
    assert rows[1] == ["001", "matched", "same.csv", "id", "amount", "1", " 10.00 ", "same.csv", "id", "amount", "1", "10"]
    assert rows[2][5:7] == ["2", "0"] and rows[2][10:12] == ["", ""]
    assert rows[2][7:10] == ["same.csv", "id", "amount"]
    assert rows[3][5:7] == ["", ""]
    assert data.startswith(b'"key","category"') and data.endswith(b"\r\n")
    assert not data.startswith(b"\xef\xbb\xbf")
    assert read(csv_io.export_csv(make_result(), max_bytes=10_000)) == [HEADER]


def test_unicode_quoting_and_limit_are_based_on_final_bytes(make_result):
    result = make_result([('001,中"文\r\n', " 2.50 ")])
    source = replace(result.file1.source, filename='中,"名\n.csv')
    result = replace(result, file1=replace(result.file1, source=source))
    data = csv_io.export_csv(result, max_bytes=100_000)
    assert read(data)[1][0] == '001,中"文\r\n'
    assert read(data)[1][2] == '中,"名\n.csv'
    assert csv_io.export_csv(result, max_bytes=len(data)) == data
    with pytest.raises(ExportError) as caught:
        csv_io.export_csv(result, max_bytes=len(data)-1)
    assert caught.value.issue.code == "EXPORT_LIMIT"


def test_over_limit_never_enters_full_serialization(make_result, monkeypatch):
    result = make_result([("a", "1")])
    def forbidden(*args):
        pytest.fail("over-limit export must not allocate full output")
    monkeypatch.setattr(csv_io, "_serialize_result", forbidden, raising=False)
    with pytest.raises(ExportError) as caught:
        csv_io.export_csv(result, max_bytes=1)
    assert caught.value.issue.code == "EXPORT_LIMIT"


@pytest.mark.parametrize("limit", [0, -1, True, 1.5, None])
def test_invalid_explicit_limit(make_result, limit):
    with pytest.raises(ExportError) as caught:
        csv_io.export_csv(make_result(), max_bytes=limit)
    assert caught.value.issue.code == "CONFIG_INVALID"


def test_serialization_failure_never_returns_partial_data(make_result, monkeypatch):
    def fail(*args):
        raise OSError("simulated serializer failure")
    monkeypatch.setattr(csv_io, "_serialize_result", fail, raising=False)
    with pytest.raises(ExportError) as caught:
        csv_io.export_csv(make_result(), max_bytes=10_000)
    assert caught.value.issue.code == "EXPORT_ERROR"
