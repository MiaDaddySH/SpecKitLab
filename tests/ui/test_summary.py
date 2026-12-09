from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[2] / "app.py")


def upload_and_select(left, right, fields=("id", "amount", "record_id", "total")):
    app = AppTest.from_file(APP).run()
    app.file_uploader(key="file1_upload").set_value(("same.csv", left, "text/csv"))
    app.file_uploader(key="file2_upload").set_value(("same.csv", right, "text/csv"))
    app.run()
    for key, name in zip(["file1_id", "file1_amount", "file2_id", "file2_amount"], fields):
        app.selectbox(key=key).select(name)
    app.run()
    return app


def test_baseline_summary(sample_inputs):
    app = upload_and_select(*sample_inputs)
    app.button(key="run_reconciliation").click().run()
    assert not app.exception
    assert {metric.label: metric.value for metric in app.metric} == {
        "金额一致": "1", "金额不同": "1", "仅文件一": "1", "仅文件二": "1", "总结果数": "4",
    }


@pytest.mark.parametrize("left,right,expected", [
    (b"id,amount\n", b"id,amount\n", ["0", "0", "0", "0", "0"]),
    (b"id,amount\na,1\n", b"id,amount\na,1.0\n", ["1", "0", "0", "0", "1"]),
])
def test_empty_and_zero_categories(left, right, expected):
    app = upload_and_select(left, right, ("id", "amount", "id", "amount"))
    app.button(key="run_reconciliation").click().run()
    assert not app.exception
    assert [metric.value for metric in app.metric] == expected
