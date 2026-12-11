"""Dynamic chart generation using Plotly, Matplotlib, and Seaborn."""

from __future__ import annotations

import io
from typing import Any

import matplotlib
matplotlib.use("Agg")  # Safe headless backend for Streamlit & tests
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import seaborn as sns

BLUE_PALETTE = [
    "#1E3A8A",
    "#2563EB",
    "#3B82F6",
    "#60A5FA",
    "#0284C7",
    "#0EA5E9",
    "#38BDF8",
    "#93C5FD",
]

sns.set_theme(style="whitegrid", palette=BLUE_PALETTE)


def _style_plotly(fig: go.Figure, title: str) -> go.Figure:
    """Apply consistent blue-and-white dashboard styling to any Plotly figure."""
    fig.update_layout(
        title={"text": title, "font": {"size": 17, "color": "#1E3A8A", "family": "Inter, sans-serif"}},
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#F8FAFC",
        font={"color": "#0F172A", "family": "Inter, sans-serif"},
        margin={"l": 45, "r": 25, "t": 55, "b": 45},
        colorway=BLUE_PALETTE,
    )
    fig.update_xaxes(gridcolor="#E2E8F0", zerolinecolor="#CBD5E1")
    fig.update_yaxes(gridcolor="#E2E8F0", zerolinecolor="#CBD5E1")
    return fig


def _style_mpl_ax(ax: plt.Axes, title: str, xlabel: str = "", ylabel: str = "") -> None:
    """Apply consistent clean styling to Matplotlib/Seaborn axes."""
    ax.set_title(title, fontsize=13, fontweight="bold", color="#1E3A8A", pad=12)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=10, color="#334155")
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=10, color="#334155")
    ax.set_facecolor("#F8FAFC")
    ax.grid(True, linestyle="--", alpha=0.45, color="#CBD5E1")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)


def mpl_fig_to_png_bytes(fig: plt.Figure) -> bytes:
    """Export a Matplotlib/Seaborn figure to PNG bytes."""
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    buf.seek(0)
    return buf.getvalue()


def plotly_fig_to_html_bytes(fig: go.Figure) -> bytes:
    """Export a Plotly figure as standalone interactive HTML bytes."""
    return fig.to_html(full_html=True, include_plotlyjs="cdn").encode("utf-8")


def plotly_fig_to_png_bytes(fig: go.Figure) -> bytes | None:
    """Attempt to export a Plotly figure as PNG bytes via kaleido; returns None if unavailable."""
    try:
        return fig.to_image(format="png", width=1100, height=620, scale=2)
    except Exception:
        return None


def create_bar_chart(
    df: pd.DataFrame,
    x_col: str,
    y_col: str | None = None,
    agg: str = "Count",
    top_n: int = 12,
    engine: str = "Plotly (Interactive)",
) -> tuple[Any, str]:
    """Generate a Bar Chart using Plotly or Seaborn/Matplotlib."""
    if y_col and agg != "Count":
        grouped = (
            df.groupby(x_col, dropna=False)[y_col]
            .agg(agg.lower() if agg in {"Sum", "Mean", "Median"} else "count")
            .reset_index()
            .rename(columns={y_col: f"{agg} of {y_col}"})
        )
        val_col = f"{agg} of {y_col}"
        title = f"{agg} of {y_col} by {x_col}"
    else:
        grouped = df[x_col].fillna("Missing").astype(str).value_counts().reset_index()
        grouped.columns = [x_col, "Count"]
        val_col = "Count"
        title = f"Record Count by {x_col}"

    grouped[x_col] = grouped[x_col].fillna("Missing").astype(str)
    grouped = grouped.sort_values(by=val_col, ascending=False).head(top_n)

    if engine == "Plotly (Interactive)":
        fig = px.bar(grouped, x=x_col, y=val_col, color=x_col, text_auto=".2s")
        fig.update_layout(showlegend=False)
        return _style_plotly(fig, title), "plotly"

    fig, ax = plt.subplots(figsize=(9, 4.8))
    sns.barplot(data=grouped, x=x_col, y=val_col, hue=x_col, legend=False, palette="Blues_d", ax=ax)
    _style_mpl_ax(ax, title, xlabel=x_col, ylabel=val_col)
    plt.xticks(rotation=30, ha="right")
    fig.tight_layout()
    return fig, "matplotlib"


def create_pie_chart(
    df: pd.DataFrame,
    cat_col: str,
    val_col: str | None = None,
    top_n: int = 8,
    engine: str = "Plotly (Interactive)",
) -> tuple[Any, str]:
    """Generate a Pie Chart using Plotly or Matplotlib."""
    if val_col and pd.api.types.is_numeric_dtype(df[val_col]):
        grouped = df.groupby(cat_col, dropna=False)[val_col].sum().reset_index()
        grouped[val_col] = grouped[val_col].clip(lower=0)
        metric_col = val_col
        title = f"Share of {val_col} by {cat_col}"
    else:
        grouped = df[cat_col].fillna("Missing").astype(str).value_counts().reset_index()
        grouped.columns = [cat_col, "Count"]
        metric_col = "Count"
        title = f"Distribution of {cat_col}"

    grouped[cat_col] = grouped[cat_col].fillna("Missing").astype(str)
    grouped = grouped.sort_values(by=metric_col, ascending=False)
    if len(grouped) > top_n:
        top = grouped.head(top_n)
        other_sum = grouped.iloc[top_n:][metric_col].sum()
        other_row = pd.DataFrame({cat_col: ["Other"], metric_col: [other_sum]})
        grouped = pd.concat([top, other_row], ignore_index=True)

    if engine == "Plotly (Interactive)":
        fig = px.pie(grouped, names=cat_col, values=metric_col, hole=0.35, color_discrete_sequence=BLUE_PALETTE)
        fig.update_traces(textposition="inside", textinfo="percent+label")
        return _style_plotly(fig, title), "plotly"

    fig, ax = plt.subplots(figsize=(7.5, 5))
    colors = sns.color_palette("Blues", n_colors=max(len(grouped), 3))[::-1]
    ax.pie(
        grouped[metric_col],
        labels=grouped[cat_col],
        autopct="%1.1f%%",
        startangle=140,
        colors=colors[: len(grouped)],
        wedgeprops={"edgecolor": "#FFFFFF", "linewidth": 1.5},
    )
    ax.set_title(title, fontsize=13, fontweight="bold", color="#1E3A8A", pad=12)
    fig.tight_layout()
    return fig, "matplotlib"


def create_histogram(
    df: pd.DataFrame,
    num_col: str,
    bins: int = 20,
    color_col: str | None = None,
    engine: str = "Plotly (Interactive)",
) -> tuple[Any, str]:
    """Generate a Histogram using Plotly or Seaborn/Matplotlib."""
    title = f"Distribution of {num_col}"
    if engine == "Plotly (Interactive)":
        fig = px.histogram(
            df,
            x=num_col,
            nbins=bins,
            color=color_col if color_col and color_col != "None" else None,
            marginal="rug",
            color_discrete_sequence=BLUE_PALETTE,
        )
        return _style_plotly(fig, title), "plotly"

    fig, ax = plt.subplots(figsize=(9, 4.8))
    hue = color_col if color_col and color_col != "None" else None
    sns.histplot(data=df, x=num_col, bins=bins, kde=True, hue=hue, palette="Blues_d" if hue else None, color="#2563EB", ax=ax)
    _style_mpl_ax(ax, title, xlabel=num_col, ylabel="Frequency")
    fig.tight_layout()
    return fig, "matplotlib"


def create_box_plot(
    df: pd.DataFrame,
    num_col: str,
    group_col: str | None = None,
    engine: str = "Plotly (Interactive)",
) -> tuple[Any, str]:
    """Generate a Box Plot using Plotly or Seaborn/Matplotlib."""
    title = f"Box Plot of {num_col}" + (f" by {group_col}" if group_col and group_col != "None" else "")
    x_arg = group_col if group_col and group_col != "None" else None

    if engine == "Plotly (Interactive)":
        fig = px.box(
            df,
            x=x_arg,
            y=num_col,
            color=x_arg,
            points="outliers",
            color_discrete_sequence=BLUE_PALETTE,
        )
        return _style_plotly(fig, title), "plotly"

    fig, ax = plt.subplots(figsize=(9, 4.8))
    if x_arg:
        sns.boxplot(data=df, x=x_arg, y=num_col, hue=x_arg, legend=False, palette="Blues", ax=ax)
        plt.xticks(rotation=25, ha="right")
    else:
        sns.boxplot(data=df, y=num_col, color="#3B82F6", ax=ax)
    _style_mpl_ax(ax, title, xlabel=x_arg or "", ylabel=num_col)
    fig.tight_layout()
    return fig, "matplotlib"


def create_scatter_plot(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    color_col: str | None = None,
    size_col: str | None = None,
    engine: str = "Plotly (Interactive)",
) -> tuple[Any, str]:
    """Generate a Scatter Plot using Plotly or Seaborn/Matplotlib."""
    title = f"{y_col} vs {x_col}"
    hue = color_col if color_col and color_col != "None" else None
    size = size_col if size_col and size_col != "None" else None

    if engine == "Plotly (Interactive)":
        plot_df = df.copy()
        if size:
            plot_df[size] = pd.to_numeric(plot_df[size], errors="coerce").clip(lower=0).fillna(0)
        fig = px.scatter(
            plot_df,
            x=x_col,
            y=y_col,
            color=hue,
            size=size,
            hover_data=plot_df.columns[:5].tolist(),
            color_discrete_sequence=BLUE_PALETTE,
        )
        return _style_plotly(fig, title), "plotly"

    fig, ax = plt.subplots(figsize=(9, 4.8))
    sns.scatterplot(
        data=df,
        x=x_col,
        y=y_col,
        hue=hue,
        size=size,
        palette="Blues_d" if hue else None,
        color="#2563EB",
        alpha=0.82,
        ax=ax,
    )
    _style_mpl_ax(ax, title, xlabel=x_col, ylabel=y_col)
    fig.tight_layout()
    return fig, "matplotlib"


def create_correlation_heatmap(
    df: pd.DataFrame,
    columns: list[str] | None = None,
    engine: str = "Seaborn / Matplotlib",
) -> tuple[Any, str]:
    """Generate a Correlation Heatmap using Seaborn/Matplotlib or Plotly."""
    num_df = df[columns] if columns else df.select_dtypes(include=[np.number])
    corr = num_df.corr(numeric_only=True).round(2)
    title = "Correlation Heatmap (Numeric Columns)"

    if engine == "Plotly (Interactive)":
        fig = px.imshow(
            corr,
            text_auto=True,
            aspect="auto",
            color_continuous_scale="Blues",
            zmin=-1,
            zmax=1,
        )
        return _style_plotly(fig, title), "plotly"

    fig, ax = plt.subplots(figsize=(8.5, 5.5))
    sns.heatmap(
        corr,
        annot=True,
        fmt=".2f",
        cmap="Blues",
        vmin=-1,
        vmax=1,
        linewidths=0.6,
        linecolor="#FFFFFF",
        square=False,
        ax=ax,
    )
    ax.set_title(title, fontsize=13, fontweight="bold", color="#1E3A8A", pad=12)
    plt.xticks(rotation=30, ha="right")
    plt.yticks(rotation=0)
    fig.tight_layout()
    return fig, "matplotlib"


def create_line_chart(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    color_col: str | None = None,
    agg: str = "Mean",
    engine: str = "Plotly (Interactive)",
) -> tuple[Any, str]:
    """Generate a Line Chart using Plotly or Seaborn/Matplotlib."""
    hue = color_col if color_col and color_col != "None" else None
    group_cols = [x_col] + ([hue] if hue else [])

    agg_func = agg.lower() if agg in {"Sum", "Mean", "Median"} else "mean"
    grouped = df.groupby(group_cols, dropna=True)[y_col].agg(agg_func).reset_index()

    # Try chronological sort if x_col looks like dates
    parsed_dates = pd.to_datetime(grouped[x_col], errors="coerce", format="mixed")
    if parsed_dates.notna().mean() >= 0.7:
        grouped["_sort_key"] = parsed_dates
        grouped = grouped.sort_values("_sort_key").drop(columns=["_sort_key"])
    else:
        grouped = grouped.sort_values(x_col)

    title = f"{agg} of {y_col} over {x_col}"
    if engine == "Plotly (Interactive)":
        fig = px.line(
            grouped,
            x=x_col,
            y=y_col,
            color=hue,
            markers=True,
            color_discrete_sequence=BLUE_PALETTE,
        )
        return _style_plotly(fig, title), "plotly"

    fig, ax = plt.subplots(figsize=(9, 4.8))
    sns.lineplot(
        data=grouped,
        x=x_col,
        y=y_col,
        hue=hue,
        marker="o",
        palette="Blues_d" if hue else None,
        color="#2563EB",
        ax=ax,
    )
    _style_mpl_ax(ax, title, xlabel=x_col, ylabel=f"{agg} of {y_col}")
    plt.xticks(rotation=30, ha="right")
    fig.tight_layout()
    return fig, "matplotlib"
