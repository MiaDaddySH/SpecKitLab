import ast
import subprocess
import sys
from pathlib import Path


ROOT=Path(__file__).resolve().parents[2]


def test_domain_modules_only_use_standard_library_and_models():
    for name in ["models","csv_io","validation","reconciliation","app_state"]:
        tree=ast.parse((ROOT/"datamatch_lite"/f"{name}.py").read_text())
        for node in ast.walk(tree):
            if isinstance(node,ast.Import):
                assert all(alias.name.split(".")[0] in sys.stdlib_module_names for alias in node.names)
            elif isinstance(node,ast.ImportFrom):
                if node.level:
                    assert node.module=="models"
                else:
                    assert node.module.split(".")[0] in sys.stdlib_module_names
            elif isinstance(node,ast.Call) and isinstance(node.func,ast.Name):
                assert node.func.id!="float"


def test_core_import_does_not_load_ui_or_pandas():
    code="import datamatch_lite.csv_io, datamatch_lite.validation, datamatch_lite.reconciliation, datamatch_lite.app_state; import sys; assert 'streamlit' not in sys.modules and 'pandas' not in sys.modules"
    subprocess.run([sys.executable,"-c",code],cwd=ROOT,check=True,capture_output=True,text=True)
