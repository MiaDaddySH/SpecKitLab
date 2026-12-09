import pytest

from datamatch_lite.csv_io import parse_csv
from datamatch_lite.models import FileRole, Selection
from datamatch_lite.reconciliation import reconcile
from datamatch_lite.validation import validate_file


def test_real_input_chain(sample_inputs):
    left, right = sample_inputs
    before = (left, right)
    result = reconcile(
        validate_file(parse_csv(left, FileRole.FILE1, "same.csv"), Selection("id", "amount")),
        validate_file(parse_csv(right, FileRole.FILE2, "same.csv"), Selection("record_id", "total")),
    )
    assert result.summary.total == 4 and result.summary.matched == 1
    assert result.rows[0].file2_record.amount_raw == "10.00"
    assert result.file1.source.role != result.file2.source.role
    assert before == sample_inputs


@pytest.mark.parametrize("left,right,total,matched", [
    (b"id,amount\n", b"id,amount\n", 0, 0),
    (b"id,amount\na,1\n", b"id,amount\na,1.00\n", 1, 1),
    (b"id,amount\na,1\n", b"id,amount\nb,2\n", 2, 0),
])
def test_flow_boundaries(left, right, total, matched):
    result = reconcile(
        validate_file(parse_csv(left, FileRole.FILE1, "a.csv"), Selection("id", "amount")),
        validate_file(parse_csv(right, FileRole.FILE2, "b.csv"), Selection("id", "amount")),
    )
    assert result.summary.total == total
    assert result.summary.matched == matched
