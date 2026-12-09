from dataclasses import FrozenInstanceError
from decimal import Decimal, localcontext

import pytest

from datamatch_lite.models import Category, FileRole, Selection, Source, ValidatedFile, ValidatedRecord
from datamatch_lite.reconciliation import reconcile


def make_file(role, rows):
    return ValidatedFile(Source(role, "same.csv", 0, "0" * 64), Selection("id", "amount"),
                         tuple(ValidatedRecord(i, key, amount, Decimal(amount))
                               for i, (key, amount) in enumerate(rows, 1)))


def test_four_categories_and_sources():
    left = make_file(FileRole.FILE1, [("A100", "10"), ("A200", "20"), ("A300", "30")])
    right = make_file(FileRole.FILE2, [("A100", "10.00"), ("A200", "25"), ("A400", "40")])
    result = reconcile(left, right)
    assert [(r.key, r.category.value) for r in result.rows] == [
        ("A100", "matched"), ("A200", "amount_mismatch"),
        ("A300", "only_file1"), ("A400", "only_file2"),
    ]
    assert result.summary.total == 4
    assert (result.summary.matched, result.summary.amount_mismatch,
            result.summary.only_file1, result.summary.only_file2) == (1, 1, 1, 1)
    assert result.rows[0].file1_record is left.records[0]
    assert result.rows[2].file2_record is None
    assert reconcile(left, right) == result
    with pytest.raises(FrozenInstanceError):
        result.summary.matched = 2


@pytest.mark.parametrize("left_rows,right_rows,expected", [
    ([], [], (0, 0, 0, 0)),
    ([("a", "0")], [], (0, 0, 1, 0)),
    ([], [("a", "0")], (0, 0, 0, 1)),
    ([("a", "1"), ("b", "2")], [("a", "1.0"), ("b", "2")], (2, 0, 0, 0)),
    ([("a", "1"), ("b", "2")], [("c", "1"), ("d", "2")], (0, 0, 2, 2)),
])
def test_set_boundaries_and_count_invariants(left_rows, right_rows, expected):
    left = make_file(FileRole.FILE1, left_rows)
    right = make_file(FileRole.FILE2, right_rows)
    result = reconcile(left, right)
    summary = result.summary
    assert (summary.matched, summary.amount_mismatch, summary.only_file1, summary.only_file2) == expected
    assert summary.total == len(result.rows)
    assert summary.matched + summary.amount_mismatch + summary.only_file1 == len(left_rows)
    assert summary.matched + summary.amount_mismatch + summary.only_file2 == len(right_rows)
    swapped = reconcile(make_file(FileRole.FILE1, right_rows), make_file(FileRole.FILE2, left_rows)).summary
    assert swapped.matched == summary.matched
    assert swapped.only_file1 == summary.only_file2
    assert swapped.only_file2 == summary.only_file1


@pytest.mark.parametrize("first,second,expected", [
    ("123456789012345678901234567890.01", "123456789012345678901234567890.010", Category.MATCHED),
    ("123456789012345678901234567890.01", "123456789012345678901234567890.02", Category.AMOUNT_MISMATCH),
    ("-0", "0.00", Category.MATCHED), ("10.001", "10.00", Category.AMOUNT_MISMATCH),
])
def test_real_algorithm_is_precision_independent(first, second, expected):
    left = make_file(FileRole.FILE1, [("a", first)])
    right = make_file(FileRole.FILE2, [("a", second)])
    baseline = reconcile(left, right)
    with localcontext() as context:
        context.prec = 3
        result = reconcile(left, right)
    assert result.rows[0].category == expected
    assert result == baseline
