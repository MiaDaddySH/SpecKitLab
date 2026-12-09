import csv
import io

from datamatch_lite.csv_io import export_csv, parse_csv
from datamatch_lite.models import FileRole, Selection
from datamatch_lite.reconciliation import reconcile
from datamatch_lite.validation import validate_file


def test_files_roundtrip_and_inputs_unchanged(tmp_path, sample_inputs):
    sources=[]
    for number, (role, data) in enumerate(zip(FileRole, sample_inputs),1):
        path=tmp_path/f"input{number}.csv"; path.write_bytes(data)
        selection=Selection("id","amount") if number==1 else Selection("record_id","total")
        sources.append(validate_file(parse_csv(path.read_bytes(),role,path.name),selection))
    result=reconcile(*sources)
    output=tmp_path/"result.csv"; output.write_bytes(export_csv(result,max_bytes=64*1024*1024))
    with output.open(encoding="utf-8",newline="") as stream:
        rows=list(csv.DictReader(stream))
    assert len(rows)==4
    assert [row["category"] for row in rows]==["matched","amount_mismatch","only_file1","only_file2"]
    assert rows[0]["file1_amount_raw"]=="10" and rows[0]["file2_amount_raw"]=="10.00"
    assert rows[0]["file2_id_field"]=="record_id"
    for number,data in enumerate(sample_inputs,1):
        assert (tmp_path/f"input{number}.csv").read_bytes()==data


def test_special_values_survive_roundtrip(make_result):
    values=['001','中文','NA','a,b','a"b','a\nb','a\r\nb']
    result=make_result([(value," +2.500 ") for value in values])
    data=export_csv(result,max_bytes=1_000_000)
    rows=list(csv.DictReader(io.StringIO(data.decode(),newline="")))
    assert [row["key"] for row in rows]==values
    assert all(row["file1_amount_raw"]==" +2.500 " and row["file2_amount_raw"]=="" for row in rows)
