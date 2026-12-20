import json
import sys

import pytest

import build_chart_html as bch


def test_main_injects_data_json_into_template(tmp_path, monkeypatch):
    data_obj = {"candles": [{"date": "2026-06-01", "open": 1.0}], "trades": []}
    data_path = tmp_path / "data.json"
    data_path.write_text(json.dumps(data_obj), encoding="utf-8")

    template_path = tmp_path / "template.html"
    template_path.write_text("<html><script>var DATA=__DATA_JSON__;</script></html>", encoding="utf-8")

    out_path = tmp_path / "chart.html"

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "build_chart_html.py",
            "--data",
            str(data_path),
            "--template",
            str(template_path),
            "--out",
            str(out_path),
        ],
    )

    bch.main()

    output = out_path.read_text(encoding="utf-8")
    assert "__DATA_JSON__" not in output
    expected_json = json.dumps(data_obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    assert expected_json in output


def test_main_escapes_closing_script_tag_in_data(tmp_path, monkeypatch):
    data_obj = {"candles": [], "trades": [{"id": "</script><script>alert(1)</script>"}]}
    data_path = tmp_path / "data.json"
    data_path.write_text(json.dumps(data_obj), encoding="utf-8")

    template_path = tmp_path / "template.html"
    template_path.write_text("<html><script>var DATA=__DATA_JSON__;</script></html>", encoding="utf-8")

    out_path = tmp_path / "chart.html"

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "build_chart_html.py",
            "--data",
            str(data_path),
            "--template",
            str(template_path),
            "--out",
            str(out_path),
        ],
    )

    bch.main()

    output = out_path.read_text(encoding="utf-8")
    # The injected data must not prematurely close the <script> tag it lives in:
    # only the template's own closing tag should remain.
    assert output.count("</script>") == 1

    injected = output.split("var DATA=", 1)[1].split(";</script>", 1)[0]
    assert json.loads(injected) == data_obj


def test_main_creates_missing_output_directory(tmp_path, monkeypatch):
    data_obj = {"candles": [], "trades": []}
    data_path = tmp_path / "data.json"
    data_path.write_text(json.dumps(data_obj), encoding="utf-8")

    template_path = tmp_path / "template.html"
    template_path.write_text("<html><script>var DATA=__DATA_JSON__;</script></html>", encoding="utf-8")

    out_path = tmp_path / "nested" / "does" / "not" / "exist" / "chart.html"

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "build_chart_html.py",
            "--data",
            str(data_path),
            "--template",
            str(template_path),
            "--out",
            str(out_path),
        ],
    )

    bch.main()

    assert out_path.exists()


@pytest.mark.parametrize(
    "data_obj",
    [
        [{"date": "2026-06-01", "open": 1.0}],
        {"candles": [{"date": "2026-06-01", "open": 1.0}]},
        {"trades": []},
        {"candles": "not-a-list", "trades": []},
    ],
)
def test_main_rejects_data_missing_candles_or_trades(tmp_path, monkeypatch, data_obj):
    data_path = tmp_path / "data.json"
    data_path.write_text(json.dumps(data_obj), encoding="utf-8")

    template_path = tmp_path / "template.html"
    template_path.write_text("<html><script>var DATA=__DATA_JSON__;</script></html>", encoding="utf-8")

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "build_chart_html.py",
            "--data",
            str(data_path),
            "--template",
            str(template_path),
            "--out",
            str(tmp_path / "chart.html"),
        ],
    )

    with pytest.raises(SystemExit, match="candles"):
        bch.main()
