"""Deterministic, in-memory input factories; no product import at collection."""
import csv
import io

import pytest


@pytest.fixture
def csv_bytes():
    def build(headers, rows=(), *, bom=False, newline="\n"):
        stream = io.StringIO(newline="")
        writer = csv.writer(stream, lineterminator=newline)
        writer.writerow(headers)
        writer.writerows(rows)
        return ("\ufeff" if bom else "").encode("utf-8") + stream.getvalue().encode("utf-8")
    return build


@pytest.fixture
def sample_inputs():
    return (
        b"id,amount\nA100,10\nA200,20\nA300,30\n",
        b"record_id,total\nA100,10.00\nA200,25\nA400,40\n",
    )


@pytest.fixture
def configured_app():
    def build(left, right, fields=("id", "amount", "record_id", "total")):
        from pathlib import Path
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run()
        for role, data in zip(["file1", "file2"], [left, right]):
            app.file_uploader(key=f"{role}_upload").set_value(("same.csv", data, "text/csv"))
        app.run()
        for key, name in zip(["file1_id", "file1_amount", "file2_id", "file2_amount"], fields):
            app.selectbox(key=key).select(name)
        app.run()
        return app
    return build


@pytest.fixture
def make_result(csv_bytes):
    def build(left=(), right=()):
        from datamatch_lite.csv_io import parse_csv
        from datamatch_lite.models import FileRole, Selection
        from datamatch_lite.reconciliation import reconcile
        from datamatch_lite.validation import validate_file
        return reconcile(*(
            validate_file(parse_csv(csv_bytes(["id", "amount"], rows), role, "same.csv"), Selection("id", "amount"))
            for rows, role in zip([left, right], FileRole)
        ))
    return build
