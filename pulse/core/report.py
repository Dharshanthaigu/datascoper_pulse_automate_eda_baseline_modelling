"""
pulse.core.report
==================
Renders an EDA report dict (from pulse.core.eda.generate_eda) into a
styled, self-contained HTML file using Jinja2.
"""
import os
from datetime import datetime
from typing import Dict, Any

from jinja2 import Environment, FileSystemLoader, select_autoescape
from pulse.utils.logger import get_logger

logger = get_logger(__name__)

TEMPLATE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "templates")


def render_html_report(
    eda_report: Dict[str, Any],
    dataset_name: str,
    output_path: str,
    target_col: str = None,
) -> str:
    """
    Render eda_report (output of generate_eda) into an HTML file at
    output_path using templates/report.html.

    Returns the output_path on success.
    """
    if not os.path.isdir(TEMPLATE_DIR):
        raise FileNotFoundError(f"Template directory not found: {TEMPLATE_DIR}")

    env = Environment(
        loader=FileSystemLoader(TEMPLATE_DIR),
        autoescape=select_autoescape(["html"]),
    )
    template = env.get_template("report.html")

    html = template.render(
        dataset_name=dataset_name,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        shape=eda_report["shape"],
        dtypes=eda_report["dtypes"],
        charts=eda_report["charts"],
        target_col=target_col,
    )

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    logger.info(f"Rendered HTML report -> {output_path}")
    return output_path