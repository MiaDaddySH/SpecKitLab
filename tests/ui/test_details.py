def test_detail_filter_and_shared_context(configured_app, sample_inputs):
    app = configured_app(*sample_inputs)
    app.button(key="run_reconciliation").click().run()
    assert not app.exception
    assert app.dataframe[0].value["key"].tolist() == ["A100", "A200", "A300", "A400"]
    contexts = [text.value for text in app.text if "唯一标识字段" in text.value]
    assert len(contexts) == 2
    assert "文件一" in contexts[0] and "文件二" in contexts[1]
    app.selectbox(key="category_filter").select("仅文件一").run()
    assert app.dataframe[0].value["key"].tolist() == ["A300"]
    assert app.dataframe[0].value.iloc[0]["file2_amount_raw"] == "无记录"
    assert [metric.value for metric in app.metric] == ["1", "1", "1", "1", "4"]


def test_zero_category_is_explicit(configured_app):
    app = configured_app(b"id,amount\na,1\n", b"id,amount\na,1\n", ("id", "amount", "id", "amount"))
    app.button(key="run_reconciliation").click().run()
    app.selectbox(key="category_filter").select("金额不同").run()
    assert app.dataframe[0].value.empty
    assert any("无记录" in info.value for info in app.info)
    assert not app.exception
