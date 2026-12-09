import csv
import io

import pytest
import streamlit as st

from datamatch_lite import csv_io
from datamatch_lite.models import ErrorIssue, ExportError


def ready(configured_app,sample_inputs):
    app=configured_app(*sample_inputs)
    return app.button(key="run_reconciliation").click().run()


def test_prepare_download_and_filter_independent(configured_app,sample_inputs):
    app=ready(configured_app,sample_inputs)
    app.selectbox(key="category_filter").select("仅文件一").run()
    app.button(key="prepare_export").click().run()
    assert not app.exception and len(app.download_button)==1
    data=app.session_state["state"].export_bytes
    rows=list(csv.DictReader(io.StringIO(data.decode(),newline="")))
    assert len(rows)==4
    app.download_button(key="download_export").click().run()
    assert app.session_state["state"].export_bytes==data
    app.selectbox(key="file1_amount").select("id").run()
    assert not app.download_button and app.session_state["state"].export_bytes is None


def test_zero_result_has_header_only_download(configured_app):
    app=configured_app(b"id,amount\n",b"id,amount\n",("id","amount","id","amount"))
    app.button(key="run_reconciliation").click().run()
    app.button(key="prepare_export").click().run()
    assert len(app.download_button)==1
    data=app.session_state["state"].export_bytes
    assert len(list(csv.reader(io.StringIO(data.decode(),newline=""))))==1


def test_error_retry_retains_current_result(configured_app,sample_inputs,monkeypatch):
    app=ready(configured_app,sample_inputs)
    real_export=csv_io.export_csv
    def fail(*args,**kwargs):
        raise ExportError(ErrorIssue("EXPORT_ERROR","模拟导出失败"))
    monkeypatch.setattr(csv_io,"export_csv",fail)
    app.button(key="prepare_export").click().run()
    assert len(app.metric)==5 and not app.download_button
    assert any("EXPORT_ERROR" in error.value for error in app.error)
    monkeypatch.setattr(csv_io,"export_csv",real_export)
    app.button(key="prepare_export").click().run()
    assert len(app.download_button)==1 and not app.error


def test_invalid_config_blocks_export_but_not_reconciliation(configured_app,sample_inputs,monkeypatch):
    monkeypatch.setenv("DATAMATCH_EXPORT_MAX_MIB","bad")
    app=ready(configured_app,sample_inputs)
    assert len(app.metric)==5 and app.button(key="prepare_export").disabled
    assert any("CONFIG_INVALID" in error.value for error in app.error)
    monkeypatch.setenv("DATAMATCH_EXPORT_MAX_MIB","128")
    app.run().button(key="prepare_export").click().run()
    assert len(app.download_button)==1
    assert any("128 MiB" in caption.value for caption in app.caption)


def test_limit_change_clears_prepared_bytes(configured_app,sample_inputs,monkeypatch):
    monkeypatch.delenv("DATAMATCH_EXPORT_MAX_MIB",raising=False)
    app=ready(configured_app,sample_inputs)
    app.button(key="prepare_export").click().run()
    assert len(app.download_button)==1
    monkeypatch.setenv("DATAMATCH_EXPORT_MAX_MIB","128")
    app.run()
    assert not app.download_button and app.session_state["state"].export_bytes is None


def test_raise_limit_and_retry_real_oversized_export(configured_app,csv_bytes,monkeypatch):
    monkeypatch.setenv("DATAMATCH_EXPORT_MAX_MIB","1")
    header="key_"+"x"*256
    first=csv_bytes([header,"amount"])
    second=csv_bytes(["id","amount"],((f"R{i}","1") for i in range(10_000)))
    app=configured_app(first,second,(header,"amount","id","amount"))
    app.button(key="run_reconciliation").click().run()
    app.button(key="prepare_export").click().run()
    assert any("EXPORT_LIMIT" in error.value for error in app.error)
    assert len(app.metric)==5 and not app.download_button
    monkeypatch.setenv("DATAMATCH_EXPORT_MAX_MIB","4")
    app.run().button(key="prepare_export").click().run()
    assert not app.exception and not app.error
    assert len(app.download_button)==1
    assert len(app.session_state["state"].export_bytes)>1024*1024
    assert app.session_state["state"].result.summary.total==10_000


def test_download_entry_failure_retains_result_and_allows_retry(configured_app, sample_inputs, monkeypatch):
    app = ready(configured_app, sample_inputs)
    real_download = st.download_button

    def fail(*args, **kwargs):
        raise OSError("simulated download entry failure")

    monkeypatch.setattr(st, "download_button", fail)
    app.button(key="prepare_export").click().run()
    assert not app.exception and not app.download_button
    assert len(app.metric) == 5
    assert app.session_state["state"].export_bytes is None
    assert any("EXPORT_ERROR" in error.value for error in app.error)
    monkeypatch.setattr(st, "download_button", real_download)
    app.button(key="prepare_export").click().run()
    assert not app.error and len(app.download_button) == 1


@pytest.mark.parametrize("change", ["clear", "replace", "identity", "amount"])
def test_input_changes_remove_prepared_download(configured_app, sample_inputs, change):
    app = ready(configured_app, sample_inputs)
    app.button(key="prepare_export").click().run()
    assert len(app.download_button) == 1
    if change == "clear":
        app.file_uploader(key="file1_upload").clear().run()
    elif change == "replace":
        app.file_uploader(key="file1_upload").set_value(
            ("same.csv", b"id,amount\nNEW,9\n", "text/csv")
        ).run()
    else:
        key, value = ("file1_id", "amount") if change == "identity" else ("file1_amount", "id")
        app.selectbox(key=key).select(value).run()
    assert not app.exception and not app.metric and not app.dataframe and not app.download_button
    state = app.session_state["state"]
    assert state.result is None and state.export_bytes is None
