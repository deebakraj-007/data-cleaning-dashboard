"""Reusable HTML/CSS UI components for the Data Cleaning & Visualization Dashboard."""

from __future__ import annotations

import html
from pathlib import Path

import pandas as pd
import streamlit as st

from src.data_loader import load_sample_dataset
from src.insights import generate_insights

CSS_PATH = Path(__file__).resolve().parent.parent / "assets" / "style.css"


def inject_custom_css() -> None:
    """Inject the custom blue-and-white CSS stylesheet into the Streamlit app."""
    if CSS_PATH.exists():
        css = CSS_PATH.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def init_session_state() -> None:
    """Initialize all required Streamlit session state keys."""
    defaults = {
        "raw_df": None,
        "cleaned_df": None,
        "dataset_meta": None,
        "cleaning_logs": [],
        "saved_charts": [],
        "nav_page": "Home",
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def set_active_dataset(df: pd.DataFrame, metadata: dict) -> None:
    """Store a newly loaded dataset in session state and reset cleaning history."""
    st.session_state["raw_df"] = df.copy()
    st.session_state["cleaned_df"] = df.copy()
    st.session_state["dataset_meta"] = metadata
    st.session_state["cleaning_logs"] = []
    st.session_state["saved_charts"] = []


def render_page_header(title: str, subtitle: str) -> None:
    """Render a styled section header banner."""
    st.markdown(
        f"""
        <div class="page-header">
            <h2>{html.escape(title)}</h2>
            <p>{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, subtext: str = "", status: str = "") -> None:
    """Render a dashboard KPI card with blue-and-white styling."""
    status_cls = f" {status}" if status in {"good", "warn"} else ""
    sub_html = f'<div class="kpi-sub{status_cls}">{html.escape(subtext)}</div>' if subtext else ""
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{html.escape(label)}</div>
            <div class="kpi-value">{html.escape(value)}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_feature_card(icon: str, title: str, description: str) -> None:
    """Render a feature highlight card for the Home Dashboard."""
    st.markdown(
        f"""
        <div class="feature-card">
            <div class="feature-icon">{html.escape(icon)}</div>
            <h4>{html.escape(title)}</h4>
            <p>{html.escape(description)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_insights_section(df: pd.DataFrame, cleaning_logs: list[str] | None = None) -> None:
    """Display automated insights and conclusions grouped into four clear cards."""
    insights = generate_insights(df, cleaning_logs)
    st.subheader("Automated Insights & Conclusions")

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("#### Highest & Lowest Values")
        for item in insights["extremes"]:
            st.markdown(f'<div class="insight-card">{_md_bold_to_html(item)}</div>', unsafe_allow_html=True)

        st.markdown("#### Column Relationships")
        for item in insights["relationships"]:
            st.markdown(f'<div class="insight-card">{_md_bold_to_html(item)}</div>', unsafe_allow_html=True)

    with col2:
        st.markdown("#### Important Trends")
        for item in insights["trends"]:
            st.markdown(f'<div class="insight-card">{_md_bold_to_html(item)}</div>', unsafe_allow_html=True)

        st.markdown("#### Key Statistical Findings")
        for item in insights["statistics"]:
            st.markdown(f'<div class="insight-card">{_md_bold_to_html(item)}</div>', unsafe_allow_html=True)


def _md_bold_to_html(text: str) -> str:
    """Safely escape HTML and convert simple **bold** and `code` markers."""
    escaped = html.escape(text)
    parts = escaped.split("**")
    out = []
    for idx, part in enumerate(parts):
        out.append(f"<strong>{part}</strong>" if idx % 2 == 1 else part)
    joined = "".join(out)

    code_parts = joined.split("`")
    final_out = []
    for idx, part in enumerate(code_parts):
        final_out.append(f"<code>{part}</code>" if idx % 2 == 1 else part)
    return "".join(final_out)


def require_dataset() -> bool:
    """Check if a dataset is loaded; if not, offer quick-load buttons and return False."""
    if st.session_state.get("raw_df") is not None:
        return True

    st.info("No dataset is currently loaded. Upload a CSV/Excel file or load the built-in sample dataset to begin.")
    c1, c2 = st.columns([1, 1])
    with c1:
        if st.button("Load Sample Dataset", type="primary", use_container_width=True):
            df, meta = load_sample_dataset()
            set_active_dataset(df, meta)
            st.rerun()
    with c2:
        if st.button("Go to Upload Dataset", use_container_width=True):
            st.session_state["nav_page"] = "Upload Dataset"
            st.rerun()
    return False
