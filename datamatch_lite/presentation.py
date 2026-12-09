"""Read-only six-column text view; shared metadata is rendered once by the UI."""
import pandas as pd

from .models import Category, ReconciliationResult

COLUMNS = ("key", "category", "file1_record_number", "file1_amount_raw", "file2_record_number", "file2_amount_raw")


def to_dataframe(result: ReconciliationResult, category: Category | None = None) -> pd.DataFrame:
    rows = []
    for row in result.rows:
        if category is not None and row.category != category:
            continue
        first, second = row.file1_record, row.file2_record
        rows.append((row.key, row.category.value,
                     str(first.record_number) if first is not None else "无记录",
                     first.amount_raw if first is not None else "无记录",
                     str(second.record_number) if second is not None else "无记录",
                     second.amount_raw if second is not None else "无记录"))
    return pd.DataFrame(rows, columns=COLUMNS, dtype="string")
