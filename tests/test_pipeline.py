"""Automated tests for backend processing, visualizations, exports, and Streamlit pages."""

from __future__ import annotations

import io
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.data_analyzer import analyze_dataset, compute_iqr_bounds
from src.data_cleaner import (
    handle_missing_values,
    handle_outliers_iqr,
    remove_duplicates,
    standardize_formats,
)
from src.data_loader import DatasetLoadError, load_sample_dataset, load_uploaded_file
from src.insights import generate_insights
from src.report_generator import (
    dataframe_to_csv_bytes,
    dataframe_to_excel_bytes,
    generate_html_report,
    generate_markdown_report,
)
from src.visualizer import (
    create_bar_chart,
    create_box_plot,
    create_correlation_heatmap,
    create_histogram,
    create_line_chart,
    create_pie_chart,
    create_scatter_plot,
    mpl_fig_to_png_bytes,
    plotly_fig_to_html_bytes,
)


def test_sample_dataset_has_expected_issues() -> None:
    df, meta = load_sample_dataset()
    assert meta["file_type"] == "Sample CSV"
    assert len(df) >= 50
    stats = analyze_dataset(df)
    assert stats["total_missing"] > 0
    assert stats["duplicate_count"] > 0
    assert stats["total_outliers"] > 0


def test_upload_csv_and_excel_and_error_handling() -> None:
    csv_buf = io.BytesIO(b"Name,Age,Score\nAlice,30,90\nBob,,85\n")
    df_csv, meta_csv = load_uploaded_file(csv_buf, "test.csv")
    assert meta_csv["file_type"] == "CSV"
    assert df_csv.shape == (2, 3)

    excel_bytes = dataframe_to_excel_bytes(df_csv)
    df_xlsx, meta_xlsx = load_uploaded_file(io.BytesIO(excel_bytes), "test.xlsx")
    assert meta_xlsx["file_type"] == "Excel"
    assert df_xlsx.shape == (2, 3)

    with pytest.raises(DatasetLoadError):
        load_uploaded_file(io.BytesIO(b""), "empty.csv")

    with pytest.raises(DatasetLoadError):
        load_uploaded_file(io.BytesIO(b"abc"), "unsupported.json")


def test_cleaning_pipeline_end_to_end() -> None:
    raw_df, _ = load_sample_dataset()
    raw_stats = analyze_dataset(raw_df)

    # Format standardization
    df_fmt, fmt_logs = standardize_formats(
        raw_df,
        trim_whitespace=True,
        text_case="Title Case",
        text_columns=["Customer_Region", "Category", "Payment_Method"],
        standardize_dates=True,
        date_columns=["Order_Date"],
    )
    assert fmt_logs
    assert df_fmt["Order_Date"].dropna().str.match(r"^\d{4}-\d{2}-\d{2}$").all()

    # Duplicate removal
    df_dedup, dup_logs = remove_duplicates(df_fmt, keep="first")
    assert dup_logs
    assert analyze_dataset(df_dedup)["duplicate_count"] == 0

    # Missing value handling
    strategies = {
        col: ("Median" if pd.api.types.is_numeric_dtype(df_dedup[col]) else "Mode")
        for col in df_dedup.columns
        if df_dedup[col].isna().any()
    }
    df_no_miss, miss_logs = handle_missing_values(df_dedup, strategies)
    assert miss_logs
    assert analyze_dataset(df_no_miss)["total_missing"] == 0

    # IQR outlier capping
    bounds_before = compute_iqr_bounds(df_no_miss["Revenue"])
    assert bounds_before["outlier_count"] > 0
    df_clean, out_logs = handle_outliers_iqr(
        df_no_miss, ["Units_Sold", "Unit_Price", "Revenue", "Customer_Satisfaction"], method="Cap to IQR Bounds"
    )
    assert out_logs
    clean_stats = analyze_dataset(df_clean)
    assert clean_stats["total_outliers"] < raw_stats["total_outliers"]
    assert clean_stats["total_missing"] == 0
    assert clean_stats["duplicate_count"] == 0


def test_visualizations_and_exports() -> None:
    df, _ = load_sample_dataset()
    df_clean, _ = remove_duplicates(df)

    for engine in ("Plotly (Interactive)", "Seaborn / Matplotlib"):
        fig_bar, kind_bar = create_bar_chart(df_clean, "Category", y_col="Revenue", agg="Sum", engine=engine)
        fig_pie, _ = create_pie_chart(df_clean, "Category", engine=engine)
        fig_hist, _ = create_histogram(df_clean, "Unit_Price", engine=engine)
        fig_box, _ = create_box_plot(df_clean, "Unit_Price", group_col="Category", engine=engine)
        fig_scat, _ = create_scatter_plot(df_clean, "Units_Sold", "Revenue", color_col="Category", engine=engine)
        fig_heat, _ = create_correlation_heatmap(df_clean, engine=engine)
        fig_line, _ = create_line_chart(df_clean, "Order_Date", "Revenue", engine=engine)

        figs = [fig_bar, fig_pie, fig_hist, fig_box, fig_scat, fig_heat, fig_line]
        for f in figs:
            if kind_bar == "plotly":
                html_bytes = plotly_fig_to_html_bytes(f)
                assert len(html_bytes) > 500
            else:
                png_bytes = mpl_fig_to_png_bytes(f)
                assert png_bytes.startswith(b"\x89PNG")
                plt.close(f)


def test_insights_and_reports() -> None:
    raw_df, _ = load_sample_dataset()
    clean_df, logs = remove_duplicates(raw_df)
    insights = generate_insights(clean_df, logs)
    assert all(len(insights[k]) > 0 for k in ("extremes", "trends", "relationships", "statistics"))

    csv_data = dataframe_to_csv_bytes(clean_df)
    assert b"Order_ID" in csv_data

    xlsx_data = dataframe_to_excel_bytes(clean_df)
    assert len(xlsx_data) > 1000

    md_report = generate_markdown_report(raw_df, clean_df, "sample_sales_data.csv", logs)
    assert "Before & After Cleaning Summary" in md_report

    html_report = generate_html_report(raw_df, clean_df, "sample_sales_data.csv", logs)
    assert "<!DOCTYPE html>" in html_report


def test_streamlit_app_renders_all_pages() -> None:
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(ROOT_DIR / "app.py"), default_timeout=20)
    at.run()
    assert not at.exception

    # Load sample dataset from Home page button
    sample_btns = [b for b in at.button if "Load Sample Dataset" in b.label]
    assert sample_btns
    sample_btns[0].click().run()
    assert not at.exception
    assert at.session_state["cleaned_df"] is not None

    # Navigate through all 7 pages and verify zero exceptions
    pages = [
        "Home",
        "Upload Dataset",
        "Data Analysis",
        "Data Cleaning",
        "Data Visualization",
        "Before & After Comparison",
        "Download Report",
    ]
    for page in pages:
        at.sidebar.radio[0].set_value(page).run()
        assert not at.exception, f"Exception on page {page}: {at.exception}"

    # Trigger Recommended Auto-Clean on Data Cleaning page
    at.sidebar.radio[0].set_value("Data Cleaning").run()
    auto_clean_btns = [b for b in at.button if "Auto-Clean" in b.label]
    assert auto_clean_btns
    auto_clean_btns[0].click().run()
    assert not at.exception
    assert len(at.session_state["cleaning_logs"]) > 0

    # Re-verify Comparison and Download Report pages after cleaning
    at.sidebar.radio[0].set_value("Before & After Comparison").run()
    assert not at.exception
    at.sidebar.radio[0].set_value("Download Report").run()
    assert not at.exception

