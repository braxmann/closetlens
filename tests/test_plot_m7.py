import pandas as pd

from scripts import plot_m7


def test_unknown_student_does_not_crash_the_plot(tmp_path, monkeypatch, capsys):
    pd.DataFrame([
        {"model": model, "variant": "onnx_int8_dynamic", "size_mb": 4.4, "category": 0.1, "main_color": 0.1, "formality": 0.5}
        for model in ("mobilenet-distill", "mobilenet-t2")
    ]).to_csv(tmp_path / "m7_benchmark.csv", index=False)
    monkeypatch.setattr(plot_m7, "RESULTS_DIR", tmp_path)
    monkeypatch.setattr(plot_m7, "OUTPUT", tmp_path / "curve.png")
    plot_m7.main()
    assert (tmp_path / "curve.png").is_file()
    assert "mobilenet-t2" in capsys.readouterr().out
