"""
generate_report.py
===================
Quick script to generate a real HTML EDA report for a given dataset
and save it into results/. Run this any time you want to actually
LOOK at a report, as opposed to just running pytest (which only checks
the code doesn't error -- it doesn't show you the output).
"""
from pulse.core.loader import load_csv
from pulse.core.cleaner import clean
from pulse.core.eda import generate_eda
from pulse.core.report import render_html_report

df, _ = clean(load_csv("data/raw/titanic.csv"))
report = generate_eda(df, target_col="Survived")
output_path = render_html_report(report, "titanic", "results/titanic_report.html", target_col="Survived")
print(f"Report saved to: {output_path}")