"""Pure state transitions; this module never imports Streamlit."""
from dataclasses import replace
import re

from .models import AppState, ErrorIssue, ExportError, InputSignature, Selection, Source


def make_signature(source1: Source, selection1: Selection,
                   source2: Source, selection2: Selection) -> InputSignature:
    def side(source, selection):
        return (source.role.value, source.filename, source.content_sha256,
                selection.id_field, selection.amount_field)
    return side(source1, selection1), side(source2, selection2)


def invalidate(state: AppState) -> AppState:
    return replace(state, result=None, result_signature=None, export_bytes=None,
                   export_signature=None, input_issue=None, export_issue=None)


def is_current(state: AppState, signature: InputSignature | None) -> bool:
    return signature is not None and state.result is not None and state.result_signature == signature


def parse_export_limit(raw: str | None) -> int:
    if raw is None:
        return 64 * 1024 * 1024
    try:
        if not isinstance(raw, str) or re.fullmatch(r"[0-9]+", raw) is None:
            raise ValueError
        value = int(raw)
        if value <= 0:
            raise ValueError
    except ValueError as error:
        raise ExportError(ErrorIssue(
            "CONFIG_INVALID", "DATAMATCH_EXPORT_MAX_MIB 必须是正整数 ASCII MiB 值；"
            "请修正配置后重试，未设置时默认 64 MiB。对账仍可使用。",
        )) from error
    return value * 1024 * 1024
