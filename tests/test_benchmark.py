import pandas as pd

from scripts.recognition.benchmark import save_rows


def test_only_measured_models_are_replaced(tmp_path):
    path = tmp_path / "results" / "m7.csv"
    save_rows([{"model": "from-pc", "category": 0.9}, {"model": "student", "category": 0.5}], path)
    save_rows([{"model": "student", "category": 0.8}], path)
    save_rows([], path)
    table = pd.read_csv(path).set_index("model")["category"]
    assert table.to_dict() == {"from-pc": 0.9, "student": 0.8}
