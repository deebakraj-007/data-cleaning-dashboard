"""Main Streamlit entry point for the Data Cleaning & Visualization Dashboard."""

from __future__ import annotations

import html

import streamlit as st

from src.data_analyzer import analyze_dataset
from ui.components import init_session_state, inject_custom_css
from ui.pages import (
    render_analysis_page,
    render_cleaning_page,
    render_comparison_page,
    render_download_page,
    render_home_page,
    render_upload_page,
    render_visualization_page,
)

NAV_PAGES = [
    "Home",
    "Upload Dataset",
    "Data Analysis",
    "Data Cleaning",
    "Data Visualization",
    "Before & After Comparison",
    "Download Report",
]


def main() -> None:
    """Configure the Streamlit app, render sidebar navigation, and route to the active page."""
    st.set_page_config(
        page_title="Data Cleaning & Visualization Dashboard",
        page_icon="📊",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    init_session_state()
    inject_custom_css()

    with st.sidebar:
        st.markdown("## Data Cleaning &\n## Visualization")
        st.caption("Modern Python Analytics Dashboard")
        st.markdown("---")

        current_index = (
            NAV_PAGES.index(st.session_state["nav_page"])
            if st.session_state.get("nav_page") in NAV_PAGES
            else 0
        )
        selected_page = st.radio(
            "Navigation Menu",
            options=NAV_PAGES,
            index=current_index,
        )
        st.session_state["nav_page"] = selected_page

        if st.session_state.get("cleaned_df") is not None:
            df = st.session_state["cleaned_df"]
            meta = st.session_state.get("dataset_meta") or {}
            stats = analyze_dataset(df)
            logs_count = len(st.session_state.get("cleaning_logs", []))
            st.markdown(
                f"""
                <div class="sidebar-status">
                    <strong>Active Dataset</strong><br/>
                    <span>{html.escape(str(meta.get("source", "Dataset")))}</span><br/><br/>
                    <strong>Rows:</strong> {stats["total_rows"]:,} &nbsp;|&nbsp;
                    <strong>Cols:</strong> {stats["total_cols"]}<br/>
                    <strong>Missing:</strong> {stats["total_missing"]:,} &nbsp;|&nbsp;
                    <strong>Dups:</strong> {stats["duplicate_count"]:,}<br/>
                    <strong>Cleaning Steps:</strong> {logs_count}
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                """
                <div class="sidebar-status">
                    <strong>No Dataset Loaded</strong><br/>
                    Upload a CSV/Excel file or click <em>Load Sample Dataset</em> on Home.
                </div>
                """,
                unsafe_allow_html=True,
            )

    page_handlers = {
        "Home": render_home_page,
        "Upload Dataset": render_upload_page,
        "Data Analysis": render_analysis_page,
        "Data Cleaning": render_cleaning_page,
        "Data Visualization": render_visualization_page,
        "Before & After Comparison": render_comparison_page,
        "Download Report": render_download_page,
    }
    page_handlers[selected_page]()


if __name__ == "__main__":
    main()
