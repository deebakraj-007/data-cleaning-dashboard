"""Export utilities for CSV, Excel, charts, and project analysis reports."""

from __future__ import annotations

import html
import io
from datetime import datetime
from typing import Any

import pandas as pd

from src.data_analyzer import analyze_dataset
from src.insights import generate_insights


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Convert a DataFrame to UTF-8 CSV bytes."""
    return df.to_csv(index=False).encode("utf-8")


def dataframe_to_excel_bytes(df: pd.DataFrame, sheet_name: str = "Cleaned_Data") -> bytes:
    """Convert a DataFrame to an Excel (.xlsx) byte stream with auto-fitted column widths."""
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name[:31])
        worksheet = writer.sheets[sheet_name[:31]]
        for idx, col in enumerate(df.columns, start=1):
            max_len = max(
                [len(str(col))] + [len(str(val)) for val in df[col].head(100).tolist()]
            )
            col_letter = worksheet.cell(row=1, column=idx).column_letter
            worksheet.column_dimensions[col_letter].width = min(max_len + 4, 42)
    buffer.seek(0)
    return buffer.getvalue()


def generate_markdown_report(
    original_df: pd.DataFrame,
    cleaned_df: pd.DataFrame,
    dataset_name: str,
    cleaning_logs: list[str],
) -> str:
    """Generate a structured Markdown project analysis report."""
    orig_stats = analyze_dataset(original_df)
    clean_stats = analyze_dataset(cleaned_df)
    insights = generate_insights(cleaned_df, cleaning_logs)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    lines = [
        "# Data Cleaning & Visualization Dashboard — Project Analysis Report",
        "",
        f"- **Dataset:** `{dataset_name}`",
        f"- **Generated On:** {timestamp}",
        "",
        "## 1. Before & After Cleaning Summary",
        "",
        "| Metric | Original Dataset | Cleaned Dataset | Change |",
        "|---|---:|---:|---:|",
        f"| Total Rows | {orig_stats['total_rows']:,} | {clean_stats['total_rows']:,} | {clean_stats['total_rows'] - orig_stats['total_rows']:+,} |",
        f"| Total Columns | {orig_stats['total_cols']} | {clean_stats['total_cols']} | {clean_stats['total_cols'] - orig_stats['total_cols']:+d} |",
        f"| Missing Values | {orig_stats['total_missing']:,} ({orig_stats['missing_pct']}%) | {clean_stats['total_missing']:,} ({clean_stats['missing_pct']}%) | {clean_stats['total_missing'] - orig_stats['total_missing']:+,} |",
        f"| Duplicate Rows | {orig_stats['duplicate_count']:,} | {clean_stats['duplicate_count']:,} | {clean_stats['duplicate_count'] - orig_stats['duplicate_count']:+,} |",
        f"| IQR Outliers | {orig_stats['total_outliers']:,} | {clean_stats['total_outliers']:,} | {clean_stats['total_outliers'] - orig_stats['total_outliers']:+,} |",
        "",
        "## 2. Cleaning Operations Applied",
        "",
    ]

    if cleaning_logs:
        for i, entry in enumerate(cleaning_logs, start=1):
            lines.append(f"{i}. {entry}")
    else:
        lines.append("No cleaning operations were applied yet.")

    lines.extend(["", "## 3. Automated Insights & Conclusions", ""])
    section_titles = {
        "extremes": "### Highest & Lowest Values",
        "trends": "### Important Trends",
        "relationships": "### Column Relationships",
        "statistics": "### Key Statistical Findings",
    }
    for key, heading in section_titles.items():
        lines.append(heading)
        for item in insights.get(key, []):
            lines.append(f"- {item}")
        lines.append("")

    if not clean_stats["numeric_summary"].empty:
        lines.extend(["## 4. Numeric Statistical Summary (Cleaned Dataset)", ""])
        lines.append(clean_stats["numeric_summary"].to_markdown(index=False))
        lines.append("")

    return "\n".join(lines)


def generate_html_report(
    original_df: pd.DataFrame,
    cleaned_df: pd.DataFrame,
    dataset_name: str,
    cleaning_logs: list[str],
) -> str:
    """Generate a clean blue-and-white styled HTML project analysis report."""
    orig_stats = analyze_dataset(original_df)
    clean_stats = analyze_dataset(cleaned_df)
    insights = generate_insights(cleaned_df, cleaning_logs)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def render_list(items: list[str]) -> str:
        li = "".join(f"<li>{html.escape(item).replace('**', '')}</li>" for item in items)
        return f"<ul>{li}</ul>"

    logs_html = (
        render_list(cleaning_logs)
        if cleaning_logs
        else "<p>No cleaning operations were applied yet.</p>"
    )

    num_table_html = (
        clean_stats["numeric_summary"].to_html(index=False, classes="styled-table")
        if not clean_stats["numeric_summary"].empty
        else "<p>No numeric columns available.</p>"
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>Data Cleaning & Visualization Report - {html.escape(dataset_name)}</title>
<style>
  body {{ font-family: 'Segoe UI', Arial, sans-serif; background: #F8FAFC; color: #0F172A; margin: 0; padding: 32px; }}
  .container {{ max-width: 980px; margin: 0 auto; background: #FFFFFF; border-radius: 14px; padding: 32px; box-shadow: 0 4px 20px rgba(15,23,42,0.08); }}
  .header {{ background: linear-gradient(135deg, #1E3A8A, #2563EB); color: #FFFFFF; padding: 24px 28px; border-radius: 12px; margin-bottom: 24px; }}
  .header h1 {{ margin: 0 0 6px 0; font-size: 24px; }}
  .header p {{ margin: 0; color: #DBEAFE; font-size: 14px; }}
  h2 {{ color: #1E3A8A; border-bottom: 2px solid #DBEAFE; padding-bottom: 6px; margin-top: 28px; }}
  h3 {{ color: #2563EB; margin-top: 16px; }}
  .styled-table {{ width: 100%; border-collapse: collapse; margin-top: 12px; font-size: 14px; }}
  .styled-table th {{ background: #EFF6FF; color: #1E3A8A; text-align: left; padding: 10px 12px; border-bottom: 2px solid #BFDBFE; }}
  .styled-table td {{ padding: 9px 12px; border-bottom: 1px solid #E2E8F0; }}
  ul {{ line-height: 1.65; color: #334155; }}
</style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>Data Cleaning &amp; Visualization Dashboard — Analysis Report</h1>
      <p>Dataset: {html.escape(dataset_name)} &nbsp;|&nbsp; Generated: {timestamp}</p>
    </div>

    <h2>1. Before &amp; After Cleaning Summary</h2>
    <table class="styled-table">
      <thead>
        <tr><th>Metric</th><th>Original Dataset</th><th>Cleaned Dataset</th><th>Change</th></tr>
      </thead>
      <tbody>
        <tr><td>Total Rows</td><td>{orig_stats['total_rows']:,}</td><td>{clean_stats['total_rows']:,}</td><td>{clean_stats['total_rows'] - orig_stats['total_rows']:+,}</td></tr>
        <tr><td>Total Columns</td><td>{orig_stats['total_cols']}</td><td>{clean_stats['total_cols']}</td><td>{clean_stats['total_cols'] - orig_stats['total_cols']:+d}</td></tr>
        <tr><td>Missing Values</td><td>{orig_stats['total_missing']:,} ({orig_stats['missing_pct']}%)</td><td>{clean_stats['total_missing']:,} ({clean_stats['missing_pct']}%)</td><td>{clean_stats['total_missing'] - orig_stats['total_missing']:+,}</td></tr>
        <tr><td>Duplicate Rows</td><td>{orig_stats['duplicate_count']:,}</td><td>{clean_stats['duplicate_count']:,}</td><td>{clean_stats['duplicate_count'] - orig_stats['duplicate_count']:+,}</td></tr>
        <tr><td>IQR Outliers</td><td>{orig_stats['total_outliers']:,}</td><td>{clean_stats['total_outliers']:,}</td><td>{clean_stats['total_outliers'] - orig_stats['total_outliers']:+,}</td></tr>
      </tbody>
    </table>

    <h2>2. Cleaning Operations Applied</h2>
    {logs_html}

    <h2>3. Automated Insights &amp; Conclusions</h2>
    <h3>Highest &amp; Lowest Values</h3>
    {render_list(insights.get("extremes", []))}
    <h3>Important Trends</h3>
    {render_list(insights.get("trends", []))}
    <h3>Column Relationships</h3>
    {render_list(insights.get("relationships", []))}
    <h3>Key Statistical Findings</h3>
    {render_list(insights.get("statistics", []))}

    <h2>4. Numeric Statistical Summary (Cleaned Dataset)</h2>
    {num_table_html}
  </div>
</body>
</html>
"""
