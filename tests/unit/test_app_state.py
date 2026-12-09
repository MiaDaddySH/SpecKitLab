from dataclasses import replace

from datamatch_lite.app_state import invalidate, is_current, make_signature
from datamatch_lite.csv_io import parse_csv
from datamatch_lite.models import AppState, ErrorIssue, FileRole, Selection
from datamatch_lite.reconciliation import reconcile
from datamatch_lite.validation import validate_file


def inputs():
    return (parse_csv(b"id,amount\n", FileRole.FILE1, "same.csv"),
            parse_csv(b"id,amount\n", FileRole.FILE2, "same.csv"))


def test_signature_includes_name_content_role_and_selection():
    left, right = inputs()
    selection = Selection("id", "amount")
    base = make_signature(left.source, selection, right.source, selection)
    for changed in [replace(left.source, filename="other.csv"),
                    replace(left.source, content_sha256="1"*64),
                    replace(left.source, role=FileRole.FILE2)]:
        assert make_signature(changed, selection, right.source, selection) != base
    assert make_signature(left.source, Selection("amount", "id"), right.source, selection) != base


def test_invalidate_clears_derived_data_and_old_errors_but_not_inputs():
    left, right = inputs()
    selection = Selection("id", "amount")
    signature = make_signature(left.source, selection, right.source, selection)
    result = reconcile(validate_file(left, selection), validate_file(right, selection))
    state = AppState(parsed1=left, parsed2=right, selection1=selection, selection2=selection,
                     current_signature=signature, result=result, result_signature=signature,
                     export_bytes=b"old", export_signature=signature,
                     input_issue=ErrorIssue("OLD", "old"), export_issue=ErrorIssue("OLD", "old"))
    assert is_current(state, signature)  # empty successful result is still current
    changed = invalidate(state)
    assert changed.result is None and changed.result_signature is None
    assert changed.export_bytes is None and changed.export_signature is None
    assert changed.input_issue is None and changed.export_issue is None
    assert changed.parsed1 is left and changed.selection1 is selection
    assert not is_current(changed, signature)
    assert not is_current(state, (("different",)*5, ("different",)*5))
