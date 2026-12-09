import pytest

from datamatch_lite.csv_io import MAX_FILE_BYTES
from datamatch_lite import reconciliation


def test_success_survives_rerun_then_input_changes_invalidate(configured_app, sample_inputs):
    app = configured_app(*sample_inputs)
    app.button(key="run_reconciliation").click().run()
    app.run()
    assert len(app.metric) == 5
    app.selectbox(key="file1_amount").select("id").run()
    assert not app.metric and app.button(key="run_reconciliation").disabled
    assert not app.exception


def test_same_name_replacement_resets_columns_and_result(configured_app, sample_inputs):
    app = configured_app(*sample_inputs)
    app.button(key="run_reconciliation").click().run()
    app.file_uploader(key="file1_upload").set_value(("same.csv", b"id,amount\nNEW,9\n", "text/csv")).run()
    assert not app.metric
    assert app.selectbox(key="file1_id").value is None
    assert app.selectbox(key="file1_amount").value is None
    app.file_uploader(key="file2_upload").clear().run()
    assert not app.metric and app.button(key="run_reconciliation").disabled


def test_duplicate_error_then_correction(configured_app, sample_inputs):
    app = configured_app(b"id,amount\na,1\na,1\n", sample_inputs[1])
    app.button(key="run_reconciliation").click().run()
    assert any("KEY_DUPLICATE" in error.value and "1, 2" in error.value for error in app.error)
    assert not app.metric
    app.file_uploader(key="file1_upload").set_value(("same.csv", sample_inputs[0], "text/csv")).run()
    app.selectbox(key="file1_id").select("id")
    app.selectbox(key="file1_amount").select("amount")
    app.run().button(key="run_reconciliation").click().run()
    assert len(app.metric) == 5 and not app.error


def test_unexpected_processing_failure_clears_previous_result(configured_app, sample_inputs, monkeypatch):
    app = configured_app(*sample_inputs)
    app.button(key="run_reconciliation").click().run()
    def broken(*args):
        raise RuntimeError("simulated processing failure")
    monkeypatch.setattr(reconciliation, "reconcile", broken)
    app.button(key="run_reconciliation").click().run()
    assert not app.metric
    assert any("PROCESSING_ERROR" in error.value for error in app.error)
    assert not app.exception


@pytest.mark.parametrize("bad,code", [(b"id,id\n", "HEADER_INVALID"), (b"\xff", "ENCODING_ERROR"), (b'id,amount\na,"1', "CSV_SYNTAX")])
def test_structure_error_before_reconciliation(configured_app, sample_inputs, bad, code):
    app = configured_app(*sample_inputs)
    app.file_uploader(key="file1_upload").set_value(("bad.csv", bad, "text/csv")).run()
    assert any(code in error.value and "bad.csv" in error.value for error in app.error)
    assert not app.metric and not app.exception


def test_upload_controls_state_data_limit_and_allow_boundary_transport(configured_app, sample_inputs):
    app = configured_app(*sample_inputs)
    assert app.file_uploader(key="file1_upload").proto.max_upload_size_mb == 6
    assert app.file_uploader(key="file2_upload").proto.max_upload_size_mb == 6
    assert "文件一" in app.file_uploader(key="file1_upload").label
    assert "文件二" in app.file_uploader(key="file2_upload").label
    assert all("数据上限 5 MiB" in uploader.label for uploader in app.file_uploader)
    assert any("6 MB 是传输上限" in caption.value and "5,242,880 字节" in caption.value
               for caption in app.caption)


def test_exact_five_mib_upload_is_accepted(configured_app):
    prefix = b"id,amount,note\na,1,"
    left = prefix + b"x" * (MAX_FILE_BYTES - len(prefix) - 1) + b"\n"
    assert len(left) == MAX_FILE_BYTES
    app = configured_app(left, b"id,amount\na,1\n", ("id", "amount", "id", "amount"))
    app.button(key="run_reconciliation").click().run()
    assert not app.exception and not app.error
    assert [metric.value for metric in app.metric] == ["1", "0", "0", "0", "1"]


@pytest.mark.parametrize("extra_bytes", [1, 2 * 1024 * 1024])
def test_upload_over_five_mib_reports_file_and_actual_limit(configured_app, sample_inputs, extra_bytes):
    app = configured_app(*sample_inputs)
    oversized = b"id,amount,note\na,1," + b"x" * (MAX_FILE_BYTES + extra_bytes)
    app.file_uploader(key="file1_upload").set_value(("oversized.csv", oversized, "text/csv")).run()
    assert any("SIZE_LIMIT" in error.value and "文件一" in error.value
               and "oversized.csv" in error.value and str(MAX_FILE_BYTES) in error.value
               for error in app.error)
    assert not app.metric and not app.download_button
