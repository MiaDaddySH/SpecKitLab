from datamatch_lite.models import Category
from datamatch_lite.presentation import to_dataframe

COLUMNS = ["key", "category", "file1_record_number", "file1_amount_raw", "file2_record_number", "file2_amount_raw"]


def test_text_table_preserves_data_and_missing_semantics(make_result):
    result = make_result([("001", " 10.00 "), ("NA", "0")], [("001", "10"), ("other", "-0")])
    frame = to_dataframe(result)
    assert list(frame.columns) == COLUMNS
    assert frame.iloc[0].tolist() == ["001", "matched", "1", " 10.00 ", "1", "10"]
    assert frame.iloc[1].tolist() == ["NA", "only_file1", "2", "0", "无记录", "无记录"]
    assert frame.iloc[2]["file1_amount_raw"] == "无记录"
    assert all(str(dtype).startswith("string") for dtype in frame.dtypes)
    assert len(result.rows) == 3
    assert not {"file1_name", "file1_id_field"} & set(frame.columns)


def test_filter_is_read_only_and_empty_frames_keep_schema(make_result):
    result = make_result([("a", "1")], [("a", "1")])
    assert to_dataframe(result, Category.MATCHED)["key"].tolist() == ["a"]
    empty = to_dataframe(result, Category.ONLY_FILE1)
    assert empty.empty and list(empty.columns) == COLUMNS
    assert len(result.rows) == 1
    assert to_dataframe(make_result()).empty
