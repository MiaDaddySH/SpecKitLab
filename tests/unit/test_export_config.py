import pytest

from datamatch_lite.app_state import parse_export_limit
from datamatch_lite.models import ExportError


@pytest.mark.parametrize("raw,expected", [(None,64),("128",128),("1",1),("32",32),("064",64)])
def test_default_and_adjustable_limit(raw,expected):
    assert parse_export_limit(raw)==expected*1024*1024


@pytest.mark.parametrize("raw",["","0","-1","+1","1.5"," 64","64 ","１２","abc"])
def test_invalid_configuration_is_not_silently_defaulted(raw):
    with pytest.raises(ExportError) as caught:
        parse_export_limit(raw)
    assert caught.value.issue.code=="CONFIG_INVALID"
    assert "DATAMATCH_EXPORT_MAX_MIB" in caught.value.issue.message
