import csv
import io

import pytest

from datamatch_lite import csv_io
from datamatch_lite.app_state import parse_export_limit
from datamatch_lite.models import ExportError, FileRole, Selection
from datamatch_lite.presentation import to_dataframe
from datamatch_lite.reconciliation import reconcile
from datamatch_lite.validation import validate_file


def test_both_maximum_byte_and_record_inputs_export_twenty_thousand_results(csv_bytes):
    inputs=[]
    validated=[]
    for prefix,role in [("L",FileRole.FILE1),("R",FileRole.FILE2)]:
        base=csv_bytes(["id","amount","note"],((f"{prefix}{i}","1","") for i in range(10_000)))
        insertion=base.index(f"{prefix}0,1,".encode())+len(f"{prefix}0,1,")
        data=base[:insertion]+b"x"*(csv_io.MAX_FILE_BYTES-len(base))+base[insertion:]
        assert len(data)==csv_io.MAX_FILE_BYTES
        inputs.append(data)
        validated.append(validate_file(csv_io.parse_csv(data,role,"same.csv"),Selection("id","amount")))
    result=reconcile(*validated)
    assert result.summary.total==20_000
    assert (result.summary.only_file1,result.summary.only_file2)==(10_000,10_000)
    data=csv_io.export_csv(result,max_bytes=parse_export_limit(None))
    rows=list(csv.DictReader(io.StringIO(data.decode(),newline="")))
    assert len(rows)==20_000
    assert sum(row["category"]=="only_file1" for row in rows)==10_000
    assert rows[-1]["key"]=="R9999"
    assert all(len(value)==csv_io.MAX_FILE_BYTES for value in inputs)


def test_metadata_expansion_is_rejected_without_full_allocation(csv_bytes,monkeypatch):
    huge_header="x"*(4*1024*1024)
    first=csv_bytes([huge_header,"amount"])
    second=csv_bytes(["id","amount"],((f"R{i}","1") for i in range(10_000)))
    assert len(first)<csv_io.MAX_FILE_BYTES and len(second)<csv_io.MAX_FILE_BYTES
    left=validate_file(csv_io.parse_csv(first,FileRole.FILE1,"a.csv"),Selection(huge_header,"amount"))
    right=validate_file(csv_io.parse_csv(second,FileRole.FILE2,"b.csv"),Selection("id","amount"))
    result=reconcile(left,right)
    assert result.summary.only_file2==10_000
    frame=to_dataframe(result)
    assert frame.shape==(10_000,6)
    assert max(map(len,frame.iloc[0]))<100
    def forbidden(*args):
        pytest.fail("must not serialize tens of GiB")
    monkeypatch.setattr(csv_io,"_serialize_result",forbidden)
    with pytest.raises(ExportError) as caught:
        csv_io.export_csv(result,max_bytes=parse_export_limit(None))
    assert caught.value.issue.code=="EXPORT_LIMIT"
    assert result.summary.total==10_000
