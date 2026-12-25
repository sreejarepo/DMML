from pathlib import Path


def test_project_structure():
    root = Path(__file__).resolve().parents[1]
    assert (root / "src" / "main.py").exists()
    assert (root / "pipeline" / "prefect_flow.py").exists()
    assert (root / "sql" / "warehouse_schema.sql").exists()
