"""
pulse.cli
=========
Command-line interface for Pulse. Subcommands:
  pulse clean --input <csv> --output <csv>
  pulse merge --customers <csv> --orders <csv> --output <csv>
  pulse eda --input <csv> --output <html> [--target <col>]
  pulse train --input <csv> --target <col> [--output <json>]
  pulse run --input <csv> --target <col> [--outdir <dir>]   (full pipeline)
"""
import argparse
import os
import sys

from pulse.core.loader import load_csv, save_csv
from pulse.core.cleaner import clean
from pulse.core.merger import merge_customers_orders
from pulse.core.eda import generate_eda
from pulse.core.report import render_html_report
from pulse.core.model import train_baseline_models, save_results
from pulse.utils.logger import get_logger

logger = get_logger(__name__)


def cmd_clean(args):
    df = load_csv(args.input)
    cleaned_df, audit = clean(df)
    save_csv(cleaned_df, args.output)
    print(f"Cleaned: {audit['initial_shape']} -> {audit['final_shape']}")
    print(f"Dropped columns: {audit['dropped_columns']}")
    print(f"Duplicate rows removed: {audit['duplicate_rows_removed']}")
    print(f"Saved to: {args.output}")


def cmd_merge(args):
    customers = load_csv(args.customers)
    orders = load_csv(args.orders)
    customers_clean, _ = clean(customers)
    orders_clean, _ = clean(orders)
    merged, audit = merge_customers_orders(customers_clean, orders_clean)
    save_csv(merged, args.output)
    print(f"Merged: customers{audit['customers_shape']} + orders{audit['orders_shape']} -> {audit['merged_shape']}")
    print(f"Customers without orders: {audit['customers_without_orders']}")
    print(f"Saved to: {args.output}")


def cmd_eda(args):
    df = load_csv(args.input)
    cleaned_df, _ = clean(df)
    report = generate_eda(cleaned_df, target_col=args.target)
    dataset_name = os.path.splitext(os.path.basename(args.input))[0]
    output_path = render_html_report(report, dataset_name, args.output, target_col=args.target)
    print(f"EDA report generated: {output_path}")
    print(f"Charts: {list(report['charts'].keys())}")


def cmd_train(args):
    df = load_csv(args.input)
    cleaned_df, _ = clean(df)
    results = train_baseline_models(cleaned_df, target_col=args.target)
    output_path = save_results(results, args.output)
    print(f"Training complete. Results saved to: {output_path}")
    for name, metrics in results["models"].items():
        print(f"  {name}: accuracy={metrics['accuracy']}, f1={metrics['f1']}")


def cmd_run(args):
    """Full pipeline: clean -> EDA report -> train -> save results, all
    from a single raw CSV."""
    os.makedirs(args.outdir, exist_ok=True)
    dataset_name = os.path.splitext(os.path.basename(args.input))[0]

    print(f"=== Pulse: running full pipeline on {args.input} ===")

    df = load_csv(args.input)
    cleaned_df, audit = clean(df)
    print(f"[1/4] Cleaned: {audit['initial_shape']} -> {audit['final_shape']}")

    cleaned_path = os.path.join(args.outdir, f"{dataset_name}_clean.csv")
    save_csv(cleaned_df, cleaned_path)
    print(f"      Saved cleaned data -> {cleaned_path}")

    report = generate_eda(cleaned_df, target_col=args.target)
    report_path = os.path.join(args.outdir, f"{dataset_name}_report.html")
    render_html_report(report, dataset_name, report_path, target_col=args.target)
    print(f"[2/4] EDA report generated -> {report_path}")

    print(f"[3/4] Training baseline models on target '{args.target}'...")
    results = train_baseline_models(cleaned_df, target_col=args.target)
    results_path = os.path.join(args.outdir, f"{dataset_name}_results.json")
    save_results(results, results_path)
    print(f"[4/4] Results saved -> {results_path}")

    for name, metrics in results["models"].items():
        print(f"      {name}: accuracy={metrics['accuracy']}, f1={metrics['f1']}")

    print("=== Pipeline complete ===")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pulse",
        description="Pulse — Automated EDA & Baseline Modeling Engine",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_clean = subparsers.add_parser("clean", help="Clean a raw CSV file")
    p_clean.add_argument("--input", required=True, help="Path to raw input CSV")
    p_clean.add_argument("--output", required=True, help="Path to write cleaned CSV")
    p_clean.set_defaults(func=cmd_clean)

    p_merge = subparsers.add_parser("merge", help="Merge customers + orders CSVs")
    p_merge.add_argument("--customers", required=True, help="Path to customers CSV")
    p_merge.add_argument("--orders", required=True, help="Path to orders CSV")
    p_merge.add_argument("--output", required=True, help="Path to write merged CSV")
    p_merge.set_defaults(func=cmd_merge)

    p_eda = subparsers.add_parser("eda", help="Generate an HTML EDA report")
    p_eda.add_argument("--input", required=True, help="Path to input CSV")
    p_eda.add_argument("--output", required=True, help="Path to write HTML report")
    p_eda.add_argument("--target", default=None, help="Target column for class balance chart")
    p_eda.set_defaults(func=cmd_eda)

    p_train = subparsers.add_parser("train", help="Train baseline models")
    p_train.add_argument("--input", required=True, help="Path to input CSV")
    p_train.add_argument("--target", required=True, help="Target column to predict")
    p_train.add_argument("--output", default="results/results.json", help="Path to write results JSON")
    p_train.set_defaults(func=cmd_train)

    p_run = subparsers.add_parser("run", help="Run the full pipeline: clean -> eda -> train")
    p_run.add_argument("--input", required=True, help="Path to raw input CSV")
    p_run.add_argument("--target", required=True, help="Target column to predict")
    p_run.add_argument("--outdir", default="results", help="Directory to write all outputs")
    p_run.set_defaults(func=cmd_run)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    try:
        args.func(args)
    except (FileNotFoundError, KeyError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()