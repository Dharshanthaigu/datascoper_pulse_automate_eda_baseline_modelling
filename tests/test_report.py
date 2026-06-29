"""
tests/test_report.py
=====================
Tests for pulse.core.report.render_html_report
"""
import os 
import pytest
from pulse.core.loader import load_csv
from pulse.core.cleaner import clean
from pulse.core.eda import generate_eda
from pulse.core.report import render_html_report

@pytest.fixture(scope="module")
def eda_report():
    df, _ = clean(load_csv("data/raw/titanic.csv"))
    return generate_eda(df,target_col="Survived")

@pytest.fixture
def output_path(tmp_path):
    return str(tmp_path/"titanic_report.html")

def test_render_creates_file(eda_report,output_path):
    result = render_html_report(eda_report,"titanic",output_path,target_col="Survived")
    assert result == output_path
    assert os.path.exists(output_path)

def test_rendered_html_is_nonempty(eda_report,output_path):
    render_html_report(eda_report,"titanic",output_path,target_col="Survived")
    with open(output_path,encoding="utf-8") as f:
        content = f.read()
    assert len(content) > 0

def test_rendered_html_contains_dataset_name(eda_report,output_path):
    render_html_report(eda_report,"titanic",output_path,target_col="Survived")
    with open(output_path,encoding="utf-8") as f:
        content = f.read()
    assert "titanic" in content

def test_rendered_html_embeds_chart_data(eda_report, output_path):
    """The base64 chart string should actually appear inside the HTML,
    confirming the image was embedded and not just referenced."""
    render_html_report(eda_report, "titanic", output_path, target_col="Survived")
    with open(output_path, encoding="utf-8") as f:
        content = f.read()
    sample_chart = eda_report["charts"]["null_heatmap"]
    assert sample_chart[:50] in content

def test_rendered_html_contains_row_and_column_counts(eda_report, output_path):
    render_html_report(eda_report, "titanic", output_path, target_col="Survived")
    with open(output_path, encoding="utf-8") as f:
        content = f.read()
    rows, cols = eda_report["shape"]
    assert str(rows) in content
    assert str(cols) in content 

def test_missing_template_dir_raises(eda_report, output_path, monkeypatch):
    """If the template directory doesn't exist, should raise a clear
    FileNotFoundError rather than a cryptic Jinja2 error."""
    import pulse.core.report as report_module
    monkeypatch.setattr(report_module, "TEMPLATE_DIR", "C:\\nonexistent_dir_xyz")
    with pytest.raises(FileNotFoundError):
        render_html_report(eda_report, "titanic", output_path)