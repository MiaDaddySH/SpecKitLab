"""Streamlit adapter; domain processing lives in datamatch_lite modules."""
import hashlib
import os
from dataclasses import replace

import streamlit as st

from datamatch_lite import app_state, csv_io, presentation, reconciliation, validation
from datamatch_lite.models import (
    AppState, CATEGORY_LABELS, Category, ErrorIssue, FileRole,
    ExportError, InputValidationError, Selection,
)


def _selection_changed():
    state = app_state.invalidate(st.session_state["state"])
    st.session_state["state"] = replace(state, current_signature=None)


def _file_changed(role):
    _selection_changed()
    suffix = "1" if role == FileRole.FILE1 else "2"
    state = st.session_state["state"]
    st.session_state["state"] = replace(state, **{f"parsed{suffix}": None, f"selection{suffix}": None})
    st.session_state[f"{role.value}_id"] = None
    st.session_state[f"{role.value}_amount"] = None



def _render_details(result):
    st.subheader("详细对账结果")
    for file, label in [(result.file1, "文件一"), (result.file2, "文件二")]:
        st.text(f"{label}：{file.source.filename}\n唯一标识字段：{file.selection.id_field}\n金额字段：{file.selection.amount_field}")
    labels = {label: category for category, label in CATEGORY_LABELS.items()}
    selected = st.selectbox("查看类别", ["全部", *labels], key="category_filter")
    frame = presentation.to_dataframe(result, labels.get(selected))
    if frame.empty:
        st.info("该类别无记录")
    st.dataframe(frame, hide_index=True, width="stretch", column_config={
        "key": "唯一标识", "category": "类别",
        "file1_record_number": "文件一记录序号", "file1_amount_raw": "文件一金额原文",
        "file2_record_number": "文件二记录序号", "file2_amount_raw": "文件二金额原文",
    })



def _render_export(state, signature, limit):
    st.subheader("导出完整结果")
    if st.button("准备 CSV", key="prepare_export", disabled=limit is None):
        state = replace(state, export_bytes=None, export_signature=None, export_issue=None)
        try:
            if not app_state.is_current(state, signature):
                raise ExportError(ErrorIssue("EXPORT_ERROR", "当前没有有效的对账结果，请重新对账。"))
            data = csv_io.export_csv(state.result, max_bytes=limit)
            state = replace(state, export_bytes=data, export_signature=signature)
        except ExportError as error:
            state = replace(state, export_issue=error.issue)
        except Exception as error:
            state = replace(state, export_issue=ErrorIssue("EXPORT_ERROR", f"CSV 准备失败（{type(error).__name__}），请重试。"))
    if (limit is not None and state.export_bytes is not None
            and state.export_signature == signature and app_state.is_current(state, signature)
            and len(state.export_bytes) <= limit):
        try:
            st.download_button("下载 CSV", data=state.export_bytes, file_name="datamatch-result.csv",
                               mime="text/csv", key="download_export", on_click="ignore")
            st.success("CSV 准备完成，可下载完整结果。")
        except Exception as error:
            state = replace(state, export_bytes=None, export_signature=None,
                            export_issue=ErrorIssue("EXPORT_ERROR", f"无法提供下载（{type(error).__name__}），请重试。"))
    if state.export_issue is not None:
        st.error(str(state.export_issue))
    return state


def main():
    st.set_page_config(page_title="DataMatch Lite", layout="wide")
    st.title("DataMatch Lite")
    st.caption("上传两个 CSV，选择唯一标识和金额字段，查看对账结果。每文件最多 5 MiB、10,000 条数据记录。")
    st.caption("上传控件显示的 6 MB 是传输上限；可对账的 CSV 每文件最多 5 MiB（5,242,880 字节）。")
    if "state" not in st.session_state:
        st.session_state["state"] = AppState()
    state = st.session_state["state"]
    try:
        export_limit = app_state.parse_export_limit(os.environ.get("DATAMATCH_EXPORT_MAX_MIB"))
    except ExportError as error:
        export_limit = None
        st.error(str(error.issue))
    if st.session_state.get("_export_limit") != export_limit:
        state = replace(state, export_bytes=None, export_signature=None, export_issue=None)
        st.session_state["state"] = state
    st.session_state["_export_limit"] = export_limit
    if export_limit is not None:
        st.caption(f"当前导出上限：{export_limit // (1024*1024)} MiB。需要更大容量时调整 DATAMATCH_EXPORT_MAX_MIB 并重启应用。")
    parsed = []
    selections = []
    parse_issue = None
    for column, role, label, previous in zip(
        st.columns(2), FileRole, ["文件一", "文件二"], [state.parsed1, state.parsed2]
    ):
        with column:
            upload = st.file_uploader(f"{label}（数据上限 5 MiB）", type=["csv"], accept_multiple_files=False,
                                      max_upload_size=6, key=f"{role.value}_upload",
                                      on_change=_file_changed, args=(role,))
            item = None
            selection = None
            if upload is not None:
                try:
                    try:
                        data = upload.getvalue()
                    except Exception as error:
                        raise InputValidationError(ErrorIssue(
                            "READ_ERROR", f"文件无法读取（{type(error).__name__}）", role, upload.name,
                        )) from error
                    digest = hashlib.sha256(data).hexdigest()
                    if (previous is not None and previous.source.filename == upload.name
                            and previous.source.content_sha256 == digest):
                        item = previous
                    else:
                        item = csv_io.parse_csv(data, role, upload.name)
                except InputValidationError as error:
                    parse_issue = parse_issue or error.issue
                if item is not None:
                    identity = st.selectbox(f"{label}唯一标识字段", item.headers, index=None,
                                            key=f"{role.value}_id", on_change=_selection_changed)
                    amount = st.selectbox(f"{label}金额字段", item.headers, index=None,
                                          key=f"{role.value}_amount", on_change=_selection_changed)
                    if identity is not None and amount is not None and identity != amount:
                        selection = Selection(identity, amount)
                    elif identity is not None and identity == amount:
                        st.warning("唯一标识字段与金额字段必须不同。")
            parsed.append(item)
            selections.append(selection)
    # Callbacks run before this script. Pick up their invalidation before publishing new inputs.
    state = st.session_state["state"]
    ready = all(item is not None for item in parsed + selections)
    signature = app_state.make_signature(parsed[0].source, selections[0], parsed[1].source, selections[1]) if ready else None
    if state.result is not None and not app_state.is_current(state, signature):
        state = app_state.invalidate(state)
    state = replace(state, parsed1=parsed[0], parsed2=parsed[1], selection1=selections[0],
                    selection2=selections[1], current_signature=signature)
    if parse_issue is not None:
        state = replace(app_state.invalidate(state), input_issue=parse_issue)
    if not ready:
        st.info("请上传两个有效 CSV，并分别选择两个不同的字段。")
    if st.button("开始对账", key="run_reconciliation", disabled=not ready):
        state = app_state.invalidate(state)
        try:
            with st.spinner("正在验证和对账…"):
                result = reconciliation.reconcile(
                    validation.validate_file(parsed[0], selections[0]),
                    validation.validate_file(parsed[1], selections[1]),
                )
            state = replace(state, result=result, result_signature=signature)
        except InputValidationError as error:
            state = replace(state, input_issue=error.issue)
        except Exception as error:
            state = replace(state, input_issue=ErrorIssue(
                "PROCESSING_ERROR", f"对账处理失败（{type(error).__name__}）；文件一 {parsed[0].source.filename}，"
                f"文件二 {parsed[1].source.filename}。请重试。",
            ))
    if state.input_issue is not None:
        st.error(str(state.input_issue))
    if app_state.is_current(state, signature):
        st.success("对账完成")
        columns = st.columns(5)
        for column, category in zip(columns, Category):
            column.metric(CATEGORY_LABELS[category], getattr(state.result.summary, category.value))
        columns[-1].metric("总结果数", state.result.summary.total)
        _render_details(state.result)
        state = _render_export(state, signature, export_limit)
    st.session_state["state"] = state


if __name__ == "__main__":
    main()
