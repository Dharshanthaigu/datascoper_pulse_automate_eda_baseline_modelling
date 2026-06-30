"""
tests/test_cli.py
==================
Tests for pulse.cli — argument parsing and end-to-end command behavior.
"""

import os
import json
import pytest
from pulse.cli import build_parser,cmd_clean,cmd_eda,cmd_train,cmd_run

def test_parser_requires_a_command():
    parser = build_parser()
    with pytest.raises(SystemExit):
        parser.parse_args([])

def test_clean_command_parses_correctly():
    parser = build_parser()
    args = parser.parse_args(["clean", "--input", "in.csv", "--output", "out.csv"])
    assert args.command == "clean"
    assert args.input == "in.csv"
    assert args.output == "out.csv"

def test_train_command_has_default_outdir():
    parser = build_parser()
    args = parser.parse_args(["run", "--input", "in.csv", "--target", "Survived"])
    assert args.outdir == "results"

def test_cmd_clean_creates_output_files(tmp_path):
    output_path = str(tmp_path/"clean.csv")
    parser = build_parser()
    args = parser.parse_args([
        "clean", "--input", "data/raw/titanic.csv", "--output", output_path
    ])
    cmd_clean(args)
    assert os.path.exists(output_path)

def test_cmd_eda_creates_html_file(tmp_path):
    output_path = str(tmp_path/"report.html")
    parser = build_parser()
    args = parser.parse_args([
       "eda", "--input", "data/raw/titanic.csv", "--output", output_path, "--target", "Survived" 
    ])
    cmd_eda(args)
    assert os.path.exists(output_path)

def test_cmd_train_creates_results_json(tmp_path):
    output_path = str(tmp_path/"results.json")
    parser = build_parser()
    args = parser.parse_args([
       "train", "--input", "data/raw/titanic.csv", "--target", "Survived", "--output", output_path 
    ])
    cmd_train(args)
    assert os.path.exists(output_path)
    with open(output_path, encoding="utf-8") as f:
        data = json.load(f)
    assert "logistic_regression" in data["models"]

def test_cmd_run_creates_all_outputs(tmp_path):
    outdir = str(tmp_path/"pipeline_out")
    parser = build_parser()
    args = parser.parse_args([
       "run", "--input", "data/raw/titanic.csv", "--target", "Survived", "--outdir", outdir 
    ])
    cmd_run(args)

    assert os.path.exists(os.path.join(outdir, "titanic_clean.csv"))
    assert os.path.exists(os.path.join(outdir, "titanic_report.html"))
    assert os.path.exists(os.path.join(outdir, "titanic_results.json"))

def test_invalid_input_path_raises_filenotfound(tmp_path):
    output_path = str(tmp_path / "clean.csv")
    parser = build_parser()
    args = parser.parse_args([
        "clean", "--input", "data/raw/does_not_exist.csv", "--output", output_path
    ])
    with pytest.raises(FileNotFoundError):
        cmd_clean(args)