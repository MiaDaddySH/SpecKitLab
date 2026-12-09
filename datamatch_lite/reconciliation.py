"""Pure, deterministic reconciliation of completely validated inputs."""
from collections import Counter

from .models import Category, FileRole, ReconciliationResult, ResultRow, Summary, ValidatedFile


def reconcile(file1: ValidatedFile, file2: ValidatedFile) -> ReconciliationResult:
    if file1.source.role != FileRole.FILE1 or file2.source.role != FileRole.FILE2:
        raise ValueError("输入角色必须依次为文件一、文件二")
    left = {record.key: record for record in file1.records}
    right = {record.key: record for record in file2.records}
    if len(left) != len(file1.records) or len(right) != len(file2.records):
        raise ValueError("对账只能接收唯一标识已验证的记录")
    rows = []
    for key, first in left.items():
        second = right.get(key)
        if second is None:
            category = Category.ONLY_FILE1
        elif first.amount_value == second.amount_value:
            category = Category.MATCHED
        else:
            category = Category.AMOUNT_MISMATCH
        rows.append(ResultRow(key, category, first, second))
    for key, second in right.items():
        if key not in left:
            rows.append(ResultRow(key, Category.ONLY_FILE2, None, second))
    counts = Counter(row.category for row in rows)
    summary = Summary(counts[Category.MATCHED], counts[Category.AMOUNT_MISMATCH],
                      counts[Category.ONLY_FILE1], counts[Category.ONLY_FILE2])
    if not (summary.total == len(rows) == len(left.keys() | right.keys())
            and summary.matched + summary.amount_mismatch + summary.only_file1 == len(left)
            and summary.matched + summary.amount_mismatch + summary.only_file2 == len(right)):
        raise ValueError("对账计数不变量不成立")
    return ReconciliationResult(file1, file2, tuple(rows), summary)
