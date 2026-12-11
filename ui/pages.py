"""Page views for the 7 navigation sections of the dashboard."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.data_analyzer import (
    analyze_dataset,
    get_categorical_columns,
    get_numeric_columns,
)
from src.data_cleaner import (
    detect_date_candidate_columns,
    detect_numeric_string_columns,
    handle_missing_values,
    handle_outliers_iqr,
    remove_duplicates,
    standardize_formats,
)
from src.data_loader import (
    DatasetLoadError,
    get_schema_summary,
    load_sample_dataset,
    load_uploaded_file,
)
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
    plotly_fig_to_png_bytes,
)
from ui.components import (
    render_feature_card,
    render_insights_section,
    render_kpi_card,
    render_page_header,
    require_dataset,
    set_active_dataset,
)


def _handle_upload_widget(key_prefix: str) -> None:
    """Shared file uploader widget used on Home and Upload Dataset pages."""
    uploaded_file = st.file_uploader(
        "Upload a CSV or Excel (.xlsx) file",
        type=["csv", "xlsx", "xlsm"],
        key=f"{key_prefix}_uploader",
        help="Supported formats: CSV (.csv) and Excel (.xlsx, .xlsm).",
    )
    if uploaded_file is not None:
        try:
            sheet_name: str | int = 0
            if uploaded_file.name.lower().endswith((".xlsx", ".xlsm")):
                import openpyxl
                import io

                wb = openpyxl.load_workbook(io.BytesIO(uploaded_file.getvalue()), read_only=True)
                sheets = wb.sheetnames
                wb.close()
                if len(sheets) > 1:
                    sheet_name = st.selectbox(
                        "Select Excel Worksheet",
                        options=sheets,
                        key=f"{key_prefix}_sheet_select",
                    )

            current_meta = st.session_state.get("dataset_meta") or {}
            file_sig = f"{uploaded_file.name}:{uploaded_file.size}:{sheet_name}"
            if current_meta.get("file_sig") != file_sig:
                uploaded_file.seek(0)
                df, meta = load_uploaded_file(uploaded_file, uploaded_file.name, sheet_name=sheet_name)
                meta["file_sig"] = file_sig
                set_active_dataset(df, meta)
                st.success(f"Loaded '{uploaded_file.name}' ({len(df):,} rows, {len(df.columns)} columns).")
        except DatasetLoadError as exc:
            st.error(f"Upload failed: {exc}")
        except Exception as exc:
            st.error(f"Unexpected error while reading file: {exc}")


def render_home_page() -> None:
    """1. Home Dashboard page."""
    st.markdown(
        """
        <div class="hero-banner">
            <h1>Data Cleaning &amp; Visualization Dashboard</h1>
            <p>
                An interactive, beginner-friendly Python web application to upload raw datasets,
                diagnose data quality issues, clean missing values, duplicates, and outliers,
                explore dynamic visualizations, and export actionable analysis reports.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.session_state.get("cleaned_df") is not None:
        df = st.session_state["cleaned_df"]
        meta = st.session_state.get("dataset_meta") or {}
        stats = analyze_dataset(df)

        st.subheader(f"Active Dataset: {meta.get('source', 'Dataset')}")
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card("Total Rows", f"{stats['total_rows']:,}", meta.get("file_type", "Loaded"))
        with k2:
            render_kpi_card("Total Columns", str(stats["total_cols"]), f"{len(stats['numeric_cols'])} numeric")
        with k3:
            status = "good" if stats["total_missing"] == 0 else "warn"
            render_kpi_card("Missing Values", f"{stats['total_missing']:,}", f"{stats['missing_pct']}% of cells", status)
        with k4:
            status_d = "good" if stats["duplicate_count"] == 0 else "warn"
            render_kpi_card("Duplicate Rows", f"{stats['duplicate_count']:,}", f"{stats['duplicate_pct']}% of rows", status_d)
        st.markdown("<br>", unsafe_allow_html=True)

    with st.container(border=True):
        st.subheader("Quick Start: Upload Your Dataset or Test with Sample Data")
        c_up, c_sample = st.columns([2, 1])
        with c_up:
            _handle_upload_widget("home")
        with c_sample:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("Load Sample Dataset", type="primary", use_container_width=True, key="home_sample_btn"):
                try:
                    df, meta = load_sample_dataset()
                    set_active_dataset(df, meta)
                    st.success("Loaded built-in sample dataset (`sample_sales_data.csv`).")
                    st.rerun()
                except DatasetLoadError as exc:
                    st.error(str(exc))
            st.caption("Includes missing values, duplicate rows, inconsistent formats, and IQR outliers.")

    st.markdown("<br>", unsafe_allow_html=True)
    st.subheader("Available Functionalities")

    r1c1, r1c2, r1c3 = st.columns(3)
    with r1c1:
        render_feature_card(
            "01",
            "Dataset Upload & Inspection",
            "Upload CSV or Excel files, inspect dimensions, preview records, and examine column data types.",
        )
    with r1c2:
        render_feature_card(
            "02",
            "Automated Data Analysis",
            "Instantly compute missing values, duplicate counts, statistical summaries, and IQR outlier metrics.",
        )
    with r1c3:
        render_feature_card(
            "03",
            "Interactive Data Cleaning",
            "Impute or drop missing values, remove duplicates, cap or remove outliers, and standardize messy formats.",
        )

    r2c1, r2c2, r2c3 = st.columns(3)
    with r2c1:
        render_feature_card(
            "04",
            "Dynamic Visualizations",
            "Generate interactive Bar, Pie, Histogram, Box, Scatter, Heatmap, and Line charts with Plotly, Seaborn & Matplotlib.",
        )
    with r2c2:
        render_feature_card(
            "05",
            "Before & After Comparison",
            "Compare original vs. cleaned datasets side by side across records, missing values, duplicates, and outliers.",
        )
    with r2c3:
        render_feature_card(
            "06",
            "Export & Automated Insights",
            "Download cleaned CSV/Excel files, chart images, and a complete project analysis report with key findings.",
        )


def render_upload_page() -> None:
    """2. Upload Dataset page."""
    render_page_header(
        "Upload Dataset",
        "Upload a CSV or Excel file, or load the built-in sample dataset to inspect its structure and data types.",
    )

    c1, c2 = st.columns([2, 1])
    with c1:
        _handle_upload_widget("upload_page")
    with c2:
        st.markdown("#### Need test data?")
        if st.button("Load Sample Sales Dataset", type="primary", use_container_width=True, key="upload_sample_btn"):
            try:
                df, meta = load_sample_dataset()
                set_active_dataset(df, meta)
                st.success("Sample dataset loaded successfully!")
                st.rerun()
            except DatasetLoadError as exc:
                st.error(str(exc))
        st.caption("Contains 56 rows, 11 columns, missing entries, duplicate records, mixed dates/casing, and outliers.")

    if not require_dataset():
        return

    df = st.session_state["cleaned_df"]
    meta = st.session_state.get("dataset_meta") or {}
    stats = analyze_dataset(df)

    st.markdown("---")
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Source File", meta.get("source", "Dataset"), meta.get("file_type", ""))
    with k2:
        render_kpi_card("Rows", f"{stats['total_rows']:,}", "Total records")
    with k3:
        render_kpi_card("Columns", str(stats["total_cols"]), f"{len(stats['numeric_cols'])} numeric / {len(stats['categorical_cols'])} non-numeric")
    with k4:
        render_kpi_card("Memory Usage", f"{stats['memory_kb']:.1f} KB", "In-memory footprint")

    st.markdown("<br>", unsafe_allow_html=True)
    st.subheader("Dataset Preview")
    max_rows = max(5, len(df))
    preview_rows = st.slider(
        "Rows to preview",
        min_value=5,
        max_value=min(max_rows, 200),
        value=min(15, max_rows),
        key="upload_preview_slider",
    )
    st.dataframe(df.head(preview_rows), use_container_width=True)

    st.subheader("Column Names & Data Types")
    schema_df = get_schema_summary(df)
    st.dataframe(schema_df, use_container_width=True, hide_index=True)


def render_analysis_page() -> None:
    """3. Data Analysis page."""
    render_page_header(
        "Automated Data Analysis",
        "Inspect dataset health, missing values, duplicates, statistical summaries, data types, and IQR outliers.",
    )
    if not require_dataset():
        return

    has_changes = bool(st.session_state.get("cleaning_logs"))
    version = st.radio(
        "Select dataset version to analyze",
        options=["Current (Cleaned)" if has_changes else "Current Dataset", "Original Raw Dataset"] if has_changes else ["Original Raw Dataset"],
        horizontal=True,
    )
    df = st.session_state["raw_df"] if version == "Original Raw Dataset" else st.session_state["cleaned_df"]
    stats = analyze_dataset(df)

    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        render_kpi_card("Total Records", f"{stats['total_rows']:,}")
    with k2:
        render_kpi_card("Total Columns", str(stats["total_cols"]))
    with k3:
        render_kpi_card(
            "Missing Values",
            f"{stats['total_missing']:,}",
            f"{stats['missing_pct']}% of cells",
            "good" if stats["total_missing"] == 0 else "warn",
        )
    with k4:
        render_kpi_card(
            "Duplicate Records",
            f"{stats['duplicate_count']:,}",
            f"{stats['duplicate_pct']}% of rows",
            "good" if stats["duplicate_count"] == 0 else "warn",
        )
    with k5:
        render_kpi_card(
            "IQR Outliers",
            f"{stats['total_outliers']:,}",
            "Across numeric columns",
            "good" if stats["total_outliers"] == 0 else "warn",
        )

    st.markdown("<br>", unsafe_allow_html=True)
    tab1, tab2, tab3, tab4 = st.tabs([
        "Missing Values",
        "Duplicate Records",
        "Statistical Summary",
        "Data Types & Outliers",
    ])

    with tab1:
        st.markdown("#### Missing Values Breakdown")
        missing_df = stats["missing_summary"]
        c_tbl, c_viz = st.columns([1.1, 1])
        with c_tbl:
            st.dataframe(missing_df, use_container_width=True, hide_index=True)
        with c_viz:
            non_zero_missing = missing_df[missing_df["Missing Count"] > 0]
            if not non_zero_missing.empty:
                fig = px.bar(
                    non_zero_missing,
                    x="Column",
                    y="Missing Count",
                    text_auto=True,
                    color="Missing (%)",
                    color_continuous_scale="Blues",
                    title="Missing Values by Column",
                )
                fig.update_layout(paper_bgcolor="#FFFFFF", plot_bgcolor="#F8FAFC", margin=dict(t=45, b=30))
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.success("Zero missing values found in this dataset!")

    with tab2:
        st.markdown("#### Duplicate Records Inspection")
        dup_df = stats["duplicate_rows"]
        if dup_df.empty:
            st.success("No duplicate records detected.")
        else:
            st.warning(
                f"Detected **{stats['duplicate_count']}** extra duplicate row(s) "
                f"({len(dup_df)} total rows involved in duplications)."
            )
            st.dataframe(dup_df, use_container_width=True)

    with tab3:
        st.markdown("#### Numerical Columns Summary")
        if not stats["numeric_summary"].empty:
            st.dataframe(stats["numeric_summary"], use_container_width=True, hide_index=True)
        else:
            st.info("No numeric columns detected.")

        st.markdown("#### Categorical / Text Columns Summary")
        if not stats["categorical_summary"].empty:
            st.dataframe(stats["categorical_summary"], use_container_width=True, hide_index=True)
        else:
            st.info("No categorical or text columns detected.")

    with tab4:
        c_dt, c_out = st.columns([0.8, 1.4])
        with c_dt:
            st.markdown("#### Data Types Summary")
            st.dataframe(stats["dtype_counts"], use_container_width=True, hide_index=True)
            st.dataframe(get_schema_summary(df)[["Column Name", "Data Type"]], use_container_width=True, hide_index=True)
        with c_out:
            st.markdown("#### IQR Outlier Detection Summary")
            if not stats["outlier_summary"].empty:
                st.dataframe(stats["outlier_summary"], use_container_width=True, hide_index=True)
            else:
                st.info("No numeric columns available for IQR outlier detection.")

    st.markdown("---")
    render_insights_section(df, st.session_state.get("cleaning_logs"))


def render_cleaning_page() -> None:
    """4. Data Cleaning page."""
    render_page_header(
        "Interactive Data Cleaning",
        "Select and apply cleaning operations for missing values, duplicates, IQR outliers, and inconsistent formats.",
    )
    if not require_dataset():
        return

    df = st.session_state["cleaned_df"]
    stats = analyze_dataset(df)

    top_c1, top_c2, top_c3 = st.columns([1.4, 1.4, 1])
    with top_c1:
        if st.button("Run Recommended Auto-Clean", type="primary", use_container_width=True):
            working = df.copy()
            new_logs: list[str] = []

            # 1. Standardize formats first (whitespace, title case on low-cardinality text, dates)
            date_cols = detect_date_candidate_columns(working)
            cat_text_cols = [
                c for c in working.select_dtypes(include=["object", "string"]).columns
                if c not in date_cols and working[c].nunique(dropna=True) <= 25
            ]
            working, fmt_logs = standardize_formats(
                working,
                trim_whitespace=True,
                text_case="Title Case",
                text_columns=cat_text_cols,
                standardize_dates=True,
                date_columns=date_cols,
            )
            new_logs.extend(fmt_logs)

            # 2. Remove duplicates
            working, dup_logs = remove_duplicates(working, keep="first")
            new_logs.extend(dup_logs)

            # 3. Impute missing values (Median for numeric, Mode for categorical)
            auto_strategies = {}
            for col in working.columns:
                if working[col].isna().any():
                    auto_strategies[col] = "Median" if pd.api.types.is_numeric_dtype(working[col]) else "Mode"
            working, miss_logs = handle_missing_values(working, auto_strategies)
            new_logs.extend(miss_logs)

            # 4. Cap IQR outliers
            num_cols = get_numeric_columns(working)
            working, out_logs = handle_outliers_iqr(working, num_cols, method="Cap to IQR Bounds")
            new_logs.extend(out_logs)

            st.session_state["cleaned_df"] = working
            st.session_state["cleaning_logs"].extend(new_logs)
            st.success("Recommended cleaning pipeline applied!")
            st.rerun()

    with top_c2:
        st.caption("Or configure each cleaning operation step by step in the tabs below.")

    with top_c3:
        if st.button("Reset to Original", use_container_width=True):
            st.session_state["cleaned_df"] = st.session_state["raw_df"].copy()
            st.session_state["cleaning_logs"] = []
            st.info("Dataset restored to its original uploaded state.")
            st.rerun()

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Current Rows", f"{stats['total_rows']:,}")
    with k2:
        render_kpi_card("Missing Cells", f"{stats['total_missing']:,}", status="good" if stats["total_missing"] == 0 else "warn")
    with k3:
        render_kpi_card("Duplicates", f"{stats['duplicate_count']:,}", status="good" if stats["duplicate_count"] == 0 else "warn")
    with k4:
        render_kpi_card("IQR Outliers", f"{stats['total_outliers']:,}", status="good" if stats["total_outliers"] == 0 else "warn")

    st.markdown("<br>", unsafe_allow_html=True)
    tab_miss, tab_dup, tab_out, tab_fmt = st.tabs([
        "1. Missing Values",
        "2. Duplicate Records",
        "3. Outliers (IQR)",
        "4. Data Formats",
    ])

    # Tab 1: Missing Values
    with tab_miss:
        missing_df = stats["missing_summary"]
        cols_with_missing = missing_df[missing_df["Missing Count"] > 0]
        if cols_with_missing.empty:
            st.success("No missing values remaining in the dataset!")
        else:
            st.dataframe(cols_with_missing, use_container_width=True, hide_index=True)
            st.markdown("#### Choose Handling Strategy per Column")
            strategies: dict[str, str] = {}
            for _, row in cols_with_missing.iterrows():
                col_name = row["Column"]
                is_num = pd.api.types.is_numeric_dtype(df[col_name])
                options = (
                    ["Median", "Mean", "Mode", "Remove Rows", "Leave Unchanged"]
                    if is_num
                    else ["Mode", "Remove Rows", "Leave Unchanged"]
                )
                c_a, c_b = st.columns([1.2, 2])
                with c_a:
                    st.markdown(f"**{col_name}** ({int(row['Missing Count'])} missing, `{row['Data Type']}`)")
                with c_b:
                    strategies[col_name] = st.selectbox(
                        f"Strategy for {col_name}",
                        options=options,
                        key=f"miss_strat_{col_name}",
                        label_visibility="collapsed",
                    )

            if st.button("Apply Missing Value Handling", type="primary", key="apply_missing_btn"):
                updated, logs = handle_missing_values(df, strategies)
                st.session_state["cleaned_df"] = updated
                st.session_state["cleaning_logs"].extend(logs)
                st.success("Missing value handling applied.")
                st.rerun()

    # Tab 2: Duplicate Records
    with tab_dup:
        dup_count = stats["duplicate_count"]
        if dup_count == 0:
            st.success("No duplicate records detected!")
        else:
            st.warning(f"Found **{dup_count}** duplicate row(s).")
            st.dataframe(stats["duplicate_rows"], use_container_width=True)
            keep_opt = st.radio(
                "Which occurrence should be kept?",
                options=["first", "last"],
                horizontal=True,
                key="dup_keep_opt",
            )
            if st.button("Remove Duplicate Records", type="primary", key="remove_dup_btn"):
                updated, logs = remove_duplicates(df, keep=keep_opt)
                st.session_state["cleaned_df"] = updated
                st.session_state["cleaning_logs"].extend(logs)
                st.success("Duplicate removal complete.")
                st.rerun()

    # Tab 3: IQR Outliers
    with tab_out:
        out_df = stats["outlier_summary"]
        if out_df.empty:
            st.info("No numeric columns available for outlier detection.")
        else:
            st.dataframe(out_df, use_container_width=True, hide_index=True)
            num_cols = get_numeric_columns(df)
            cols_with_outliers = out_df[out_df["Outlier Count"] > 0]["Column"].tolist()
            selected_out_cols = st.multiselect(
                "Select numeric columns to handle outliers",
                options=num_cols,
                default=cols_with_outliers,
                key="outlier_cols_select",
            )
            out_method = st.selectbox(
                "Select Outlier Handling Method",
                options=[
                    "Cap to IQR Bounds",
                    "Remove Outlier Rows",
                    "Replace with Median",
                    "Do Nothing",
                ],
                key="outlier_method_select",
            )
            if st.button("Apply Outlier Handling", type="primary", key="apply_outlier_btn"):
                updated, logs = handle_outliers_iqr(df, selected_out_cols, method=out_method)
                st.session_state["cleaned_df"] = updated
                st.session_state["cleaning_logs"].extend(logs)
                st.success("Outlier handling applied.")
                st.rerun()

    # Tab 4: Inconsistent Data Formats
    with tab_fmt:
        text_cols = list(df.select_dtypes(include=["object", "string"]).columns)
        date_candidates = detect_date_candidate_columns(df)
        num_str_candidates = detect_numeric_string_columns(df)

        c_f1, c_f2 = st.columns(2)
        with c_f1:
            trim_ws = st.checkbox("Trim extra leading/trailing/double spaces", value=True)
            clean_cols = st.checkbox("Standardize column names (replace spaces with '_')", value=False)
            text_case = st.selectbox(
                "Standardize text casing",
                options=["None", "Title Case", "Lowercase", "Uppercase"],
                index=1 if text_cols else 0,
            )
            default_case_cols = [c for c in text_cols if c not in date_candidates and df[c].nunique(dropna=True) <= 25]
            selected_case_cols = st.multiselect(
                "Columns for text case formatting",
                options=text_cols,
                default=default_case_cols,
            )

        with c_f2:
            std_dates = st.checkbox("Standardize date formats to YYYY-MM-DD", value=bool(date_candidates))
            selected_date_cols = st.multiselect(
                "Date columns to standardize",
                options=text_cols,
                default=date_candidates,
            )
            conv_num_str = st.checkbox(
                "Convert numeric text strings (e.g. '$1,250.00') to numbers",
                value=bool(num_str_candidates),
            )
            selected_num_str_cols = st.multiselect(
                "Numeric-text columns to convert",
                options=text_cols,
                default=num_str_candidates,
            )

        if st.button("Apply Format Standardization", type="primary", key="apply_fmt_btn"):
            updated, logs = standardize_formats(
                df,
                trim_whitespace=trim_ws,
                text_case=text_case,
                text_columns=selected_case_cols,
                standardize_dates=std_dates,
                date_columns=selected_date_cols,
                convert_numeric_strings=conv_num_str,
                numeric_string_columns=selected_num_str_cols,
                clean_column_names=clean_cols,
            )
            st.session_state["cleaned_df"] = updated
            st.session_state["cleaning_logs"].extend(logs)
            st.success("Format standardization applied.")
            st.rerun()

    # Audit Log
    st.markdown("---")
    st.subheader("Cleaning Operations Log")
    logs = st.session_state.get("cleaning_logs", [])
    if logs:
        for idx, entry in enumerate(logs, start=1):
            st.markdown(f"{idx}. {entry}")
    else:
        st.caption("No cleaning operations applied yet.")


def render_visualization_page() -> None:
    """5. Data Visualization page."""
    render_page_header(
        "Interactive Data Visualization",
        "Generate dynamic charts from your dataset using Plotly, Seaborn, and Matplotlib, and save or download them.",
    )
    if not require_dataset():
        return

    has_changes = bool(st.session_state.get("cleaning_logs"))
    c_ver, c_type, c_eng = st.columns([1, 1.3, 1.1])
    with c_ver:
        data_choice = st.radio(
            "Dataset Source",
            options=["Cleaned Dataset", "Original Dataset"] if has_changes else ["Original Dataset"],
            horizontal=True,
        )
    with c_type:
        chart_type = st.selectbox(
            "Select Chart Type",
            options=[
                "Bar Chart",
                "Pie Chart",
                "Histogram",
                "Box Plot",
                "Scatter Plot",
                "Correlation Heatmap",
                "Line Chart",
            ],
        )
    with c_eng:
        default_eng_idx = 1 if chart_type == "Correlation Heatmap" else 0
        engine = st.selectbox(
            "Visualization Library",
            options=["Plotly (Interactive)", "Seaborn / Matplotlib"],
            index=default_eng_idx,
        )

    df = st.session_state["raw_df"] if data_choice == "Original Dataset" else st.session_state["cleaned_df"]
    if df.empty:
        st.warning("The selected dataset has 0 rows. Reset or upload data to generate charts.")
        return

    num_cols = get_numeric_columns(df)
    cat_cols = get_categorical_columns(df)
    all_cols = list(df.columns)

    fig = None
    fig_kind = ""
    chart_label = chart_type

    with st.container(border=True):
        if chart_type == "Bar Chart":
            x_options = cat_cols if cat_cols else all_cols
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                x_col = st.selectbox("Category (X-axis)", options=x_options)
            with c2:
                agg = st.selectbox("Aggregation", options=["Count", "Sum", "Mean", "Median"])
            with c3:
                y_col = st.selectbox("Numeric Value (Y-axis)", options=num_cols) if (agg != "Count" and num_cols) else None
                if agg != "Count" and not num_cols:
                    st.warning("No numeric columns available; showing record counts.")
            with c4:
                top_n = st.slider("Top categories", 3, 25, 10)
            fig, fig_kind = create_bar_chart(df, x_col, y_col=y_col, agg=agg, top_n=top_n, engine=engine)
            chart_label = f"Bar Chart - {x_col}"

        elif chart_type == "Pie Chart":
            c_opts = cat_cols if cat_cols else all_cols
            c1, c2, c3 = st.columns(3)
            with c1:
                cat_col = st.selectbox("Category Column", options=c_opts)
            with c2:
                val_col = st.selectbox("Value Column (optional)", options=["Record Count"] + num_cols)
            with c3:
                top_n = st.slider("Max slices", 3, 15, 8)
            fig, fig_kind = create_pie_chart(
                df,
                cat_col=cat_col,
                val_col=None if val_col == "Record Count" else val_col,
                top_n=top_n,
                engine=engine,
            )
            chart_label = f"Pie Chart - {cat_col}"

        elif chart_type == "Histogram":
            if not num_cols:
                st.warning("Histograms require at least one numeric column.")
            else:
                c1, c2, c3 = st.columns(3)
                with c1:
                    num_col = st.selectbox("Numeric Column", options=num_cols)
                with c2:
                    bins = st.slider("Number of bins", 5, 60, 20)
                with c3:
                    color_col = st.selectbox("Group by (optional)", options=["None"] + cat_cols)
                fig, fig_kind = create_histogram(df, num_col, bins=bins, color_col=color_col, engine=engine)
                chart_label = f"Histogram - {num_col}"

        elif chart_type == "Box Plot":
            if not num_cols:
                st.warning("Box plots require at least one numeric column.")
            else:
                c1, c2 = st.columns(2)
                with c1:
                    num_col = st.selectbox("Numeric Column (Y-axis)", options=num_cols)
                with c2:
                    group_col = st.selectbox("Group by Category (optional)", options=["None"] + cat_cols)
                fig, fig_kind = create_box_plot(df, num_col, group_col=group_col, engine=engine)
                chart_label = f"Box Plot - {num_col}"

        elif chart_type == "Scatter Plot":
            if len(num_cols) < 2:
                st.warning("Scatter plots require at least two numeric columns.")
            else:
                c1, c2, c3, c4 = st.columns(4)
                with c1:
                    x_col = st.selectbox("X-axis (Numeric)", options=num_cols, index=0)
                with c2:
                    y_col = st.selectbox("Y-axis (Numeric)", options=num_cols, index=min(1, len(num_cols) - 1))
                with c3:
                    color_col = st.selectbox("Color by (optional)", options=["None"] + cat_cols + num_cols)
                with c4:
                    size_col = st.selectbox("Size by (optional)", options=["None"] + num_cols)
                fig, fig_kind = create_scatter_plot(df, x_col, y_col, color_col=color_col, size_col=size_col, engine=engine)
                chart_label = f"Scatter - {y_col} vs {x_col}"

        elif chart_type == "Correlation Heatmap":
            if len(num_cols) < 2:
                st.warning("A correlation heatmap requires at least two numeric columns.")
            else:
                selected_corr_cols = st.multiselect(
                    "Select numeric columns for correlation",
                    options=num_cols,
                    default=num_cols,
                )
                if len(selected_corr_cols) >= 2:
                    fig, fig_kind = create_correlation_heatmap(df, columns=selected_corr_cols, engine=engine)
                    chart_label = "Correlation Heatmap"
                else:
                    st.info("Select at least 2 numeric columns.")

        elif chart_type == "Line Chart":
            if not num_cols:
                st.warning("Line charts require at least one numeric column for the Y-axis.")
            else:
                date_cols = detect_date_candidate_columns(df)
                x_candidates = date_cols + [c for c in all_cols if c not in date_cols]
                c1, c2, c3, c4 = st.columns(4)
                with c1:
                    x_col = st.selectbox("X-axis (Date / Sequence)", options=x_candidates)
                with c2:
                    y_col = st.selectbox("Y-axis (Numeric)", options=num_cols, index=len(num_cols) - 1)
                with c3:
                    agg = st.selectbox("Aggregation", options=["Mean", "Sum", "Median"])
                with c4:
                    color_col = st.selectbox("Split line by (optional)", options=["None"] + cat_cols)
                fig, fig_kind = create_line_chart(df, x_col, y_col, color_col=color_col, agg=agg, engine=engine)
                chart_label = f"Line Chart - {y_col} over {x_col}"

    if fig is not None:
        if fig_kind == "plotly":
            st.plotly_chart(fig, use_container_width=True)
            html_bytes = plotly_fig_to_html_bytes(fig)
            png_bytes = plotly_fig_to_png_bytes(fig)

            d1, d2, d3 = st.columns(3)
            with d1:
                st.download_button(
                    "Download Interactive HTML",
                    data=html_bytes,
                    file_name=f"{chart_label.lower().replace(' ', '_')}.html",
                    mime="text/html",
                    use_container_width=True,
                )
            with d2:
                if png_bytes:
                    st.download_button(
                        "Download Chart PNG",
                        data=png_bytes,
                        file_name=f"{chart_label.lower().replace(' ', '_')}.png",
                        mime="image/png",
                        use_container_width=True,
                    )
                else:
                    st.caption("Tip: Switch library to 'Seaborn / Matplotlib' for instant high-res PNG export.")
            with d3:
                if st.button("Save Chart to Download Gallery", use_container_width=True):
                    st.session_state["saved_charts"].append(
                        {
                            "title": chart_label,
                            "kind": "html",
                            "bytes": html_bytes,
                            "png_bytes": png_bytes,
                            "ext": "html",
                        }
                    )
                    st.success(f"Saved '{chart_label}' to Download Report page!")
        else:
            import matplotlib.pyplot as plt

            st.pyplot(fig, use_container_width=True)
            png_bytes = mpl_fig_to_png_bytes(fig)
            plt.close(fig)
            d1, d2 = st.columns(2)
            with d1:
                st.download_button(
                    "Download Chart PNG",
                    data=png_bytes,
                    file_name=f"{chart_label.lower().replace(' ', '_')}.png",
                    mime="image/png",
                    use_container_width=True,
                )
            with d2:
                if st.button("Save Chart to Download Gallery", use_container_width=True):
                    st.session_state["saved_charts"].append(
                        {
                            "title": chart_label,
                            "kind": "png",
                            "bytes": png_bytes,
                            "png_bytes": png_bytes,
                            "ext": "png",
                        }
                    )
                    st.success(f"Saved '{chart_label}' to Download Report page!")


def render_comparison_page() -> None:
    """6. Before & After Comparison page."""
    render_page_header(
        "Before & After Comparison",
        "Compare original raw data against the cleaned dataset across rows, missing values, duplicates, and insights.",
    )
    if not require_dataset():
        return

    raw_df = st.session_state["raw_df"]
    clean_df = st.session_state["cleaned_df"]
    orig_stats = analyze_dataset(raw_df)
    clean_stats = analyze_dataset(clean_df)
    logs = st.session_state.get("cleaning_logs", [])

    if not logs:
        st.info("No cleaning operations have been applied yet. Visit **Data Cleaning** to clean the dataset and see the impact here.")

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        row_delta = clean_stats["total_rows"] - orig_stats["total_rows"]
        render_kpi_card(
            "Total Records",
            f"{orig_stats['total_rows']:,} → {clean_stats['total_rows']:,}",
            f"Change: {row_delta:+,} rows",
        )
    with k2:
        miss_delta = clean_stats["total_missing"] - orig_stats["total_missing"]
        render_kpi_card(
            "Missing Values",
            f"{orig_stats['total_missing']:,} → {clean_stats['total_missing']:,}",
            f"Change: {miss_delta:+,} cells",
            "good" if clean_stats["total_missing"] == 0 else "warn",
        )
    with k3:
        dup_delta = clean_stats["duplicate_count"] - orig_stats["duplicate_count"]
        render_kpi_card(
            "Duplicate Records",
            f"{orig_stats['duplicate_count']:,} → {clean_stats['duplicate_count']:,}",
            f"Change: {dup_delta:+,} rows",
            "good" if clean_stats["duplicate_count"] == 0 else "warn",
        )
    with k4:
        out_delta = clean_stats["total_outliers"] - orig_stats["total_outliers"]
        render_kpi_card(
            "IQR Outliers",
            f"{orig_stats['total_outliers']:,} → {clean_stats['total_outliers']:,}",
            f"Change: {out_delta:+,} outliers",
            "good" if clean_stats["total_outliers"] <= orig_stats["total_outliers"] else "warn",
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # Visual Comparison Chart
    comp_fig = go.Figure(
        data=[
            go.Bar(
                name="Original Dataset",
                x=["Missing Values", "Duplicate Rows", "IQR Outliers"],
                y=[orig_stats["total_missing"], orig_stats["duplicate_count"], orig_stats["total_outliers"]],
                marker_color="#93C5FD",
                text=[orig_stats["total_missing"], orig_stats["duplicate_count"], orig_stats["total_outliers"]],
                textposition="auto",
            ),
            go.Bar(
                name="Cleaned Dataset",
                x=["Missing Values", "Duplicate Rows", "IQR Outliers"],
                y=[clean_stats["total_missing"], clean_stats["duplicate_count"], clean_stats["total_outliers"]],
                marker_color="#1D4ED8",
                text=[clean_stats["total_missing"], clean_stats["duplicate_count"], clean_stats["total_outliers"]],
                textposition="auto",
            ),
        ]
    )
    comp_fig.update_layout(
        title="Data Quality Issues: Before vs After Cleaning",
        barmode="group",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#F8FAFC",
        margin=dict(t=50, b=35),
    )
    st.plotly_chart(comp_fig, use_container_width=True)

    st.subheader("Original vs. Cleaned Dataset Preview")
    c_orig, c_clean = st.columns(2)
    with c_orig:
        st.markdown(f"**Original Dataset** (`{orig_stats['total_rows']:,}` rows x `{orig_stats['total_cols']}` cols)")
        st.dataframe(raw_df.head(20), use_container_width=True)
    with c_clean:
        st.markdown(f"**Cleaned Dataset** (`{clean_stats['total_rows']:,}` rows x `{clean_stats['total_cols']}` cols)")
        st.dataframe(clean_df.head(20), use_container_width=True)

    st.markdown("---")
    render_insights_section(clean_df, logs)


def render_download_page() -> None:
    """7. Download Report page."""
    render_page_header(
        "Download Cleaned Data, Charts & Project Report",
        "Export your cleaned dataset as CSV or Excel, download visualization charts, and generate a complete project analysis report.",
    )
    if not require_dataset():
        return

    raw_df = st.session_state["raw_df"]
    clean_df = st.session_state["cleaned_df"]
    meta = st.session_state.get("dataset_meta") or {}
    logs = st.session_state.get("cleaning_logs", [])
    dataset_name = meta.get("source", "dataset")
    base_name = dataset_name.rsplit(".", 1)[0]

    # 1. Dataset Downloads
    st.subheader("1. Download Cleaned Dataset")
    c1, c2 = st.columns(2)
    with c1:
        csv_bytes = dataframe_to_csv_bytes(clean_df)
        st.download_button(
            "Download Cleaned Dataset (CSV)",
            data=csv_bytes,
            file_name=f"{base_name}_cleaned.csv",
            mime="text/csv",
            type="primary",
            use_container_width=True,
        )
    with c2:
        excel_bytes = dataframe_to_excel_bytes(clean_df)
        st.download_button(
            "Download Cleaned Dataset (Excel .xlsx)",
            data=excel_bytes,
            file_name=f"{base_name}_cleaned.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

    st.markdown("---")

    # 2. Visualization Charts Download
    st.subheader("2. Download Visualization Charts")
    saved_charts = st.session_state.get("saved_charts", [])
    if saved_charts:
        for idx, item in enumerate(saved_charts):
            row_c1, row_c2, row_c3 = st.columns([2, 1, 1])
            with row_c1:
                st.markdown(f"**{idx + 1}. {item['title']}**")
            with row_c2:
                if item.get("png_bytes"):
                    st.download_button(
                        "Download PNG",
                        data=item["png_bytes"],
                        file_name=f"{item['title'].lower().replace(' ', '_')}_{idx + 1}.png",
                        mime="image/png",
                        key=f"dl_saved_png_{idx}",
                        use_container_width=True,
                    )
            with row_c3:
                if item["kind"] == "html":
                    st.download_button(
                        "Download HTML",
                        data=item["bytes"],
                        file_name=f"{item['title'].lower().replace(' ', '_')}_{idx + 1}.html",
                        mime="text/html",
                        key=f"dl_saved_html_{idx}",
                        use_container_width=True,
                    )
    else:
        st.info("No custom charts pinned yet from **Data Visualization**. You can generate quick exportable summary charts right here:")

    if st.button("Generate Quick Summary Charts (PNG)", key="gen_quick_charts_btn"):
        import matplotlib.pyplot as plt

        num_cols = get_numeric_columns(clean_df)
        cat_cols = get_categorical_columns(clean_df)
        generated = []
        if cat_cols:
            fig_bar, _ = create_bar_chart(clean_df, cat_cols[0], engine="Seaborn / Matplotlib")
            bar_png = mpl_fig_to_png_bytes(fig_bar)
            plt.close(fig_bar)
            generated.append({"title": f"Bar Chart - {cat_cols[0]}", "kind": "png", "bytes": bar_png, "png_bytes": bar_png, "ext": "png"})
        if num_cols:
            fig_hist, _ = create_histogram(clean_df, num_cols[-1], engine="Seaborn / Matplotlib")
            hist_png = mpl_fig_to_png_bytes(fig_hist)
            plt.close(fig_hist)
            generated.append({"title": f"Histogram - {num_cols[-1]}", "kind": "png", "bytes": hist_png, "png_bytes": hist_png, "ext": "png"})
        if len(num_cols) >= 2:
            fig_heat, _ = create_correlation_heatmap(clean_df, engine="Seaborn / Matplotlib")
            heat_png = mpl_fig_to_png_bytes(fig_heat)
            plt.close(fig_heat)
            generated.append({"title": "Correlation Heatmap", "kind": "png", "bytes": heat_png, "png_bytes": heat_png, "ext": "png"})

        if generated:
            st.session_state["saved_charts"].extend(generated)
            st.success(f"Generated {len(generated)} summary chart(s) ready for download!")
            st.rerun()
        else:
            st.warning("Not enough columns to auto-generate summary charts.")

    st.markdown("---")

    # 3. Project Analysis Report
    st.subheader("3. Project Analysis Report & Insights")
    md_report = generate_markdown_report(raw_df, clean_df, dataset_name, logs)
    html_report = generate_html_report(raw_df, clean_df, dataset_name, logs)

    r1, r2 = st.columns(2)
    with r1:
        st.download_button(
            "Download Full Report (HTML)",
            data=html_report.encode("utf-8"),
            file_name=f"{base_name}_analysis_report.html",
            mime="text/html",
            type="primary",
            use_container_width=True,
        )
    with r2:
        st.download_button(
            "Download Full Report (Markdown)",
            data=md_report.encode("utf-8"),
            file_name=f"{base_name}_analysis_report.md",
            mime="text/markdown",
            use_container_width=True,
        )

    with st.expander("Preview Project Analysis Report", expanded=True):
        st.markdown(md_report)
