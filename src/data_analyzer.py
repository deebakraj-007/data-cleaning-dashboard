"""Automated exploratory data analysis helpers."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def get_numeric_columns(df: pd.DataFrame) -> list[str]:
    """Return column names with numeric dtypes (excluding pure booleans)."""
    return [
        col
        for col in df.select_dtypes(include=[np.number]).columns
        if not pd.api.types.is_bool_dtype(df[col])
    ]


def get_categorical_columns(df: pd.DataFrame) -> list[str]:
    """Return non-numeric / categorical / object / datetime-like column names."""
    numeric_cols = set(get_numeric_columns(df))
    return [col for col in df.columns if col not in numeric_cols]


def compute_iqr_bounds(series: pd.Series) -> dict[str, float | int]:
    """Calculate Q1, Q3, IQR, lower/upper fences, and outlier count for a numeric series."""
    clean = pd.to_numeric(series, errors="coerce").dropna()
    if clean.empty:
        return {
            "q1": 0.0,
            "q3": 0.0,
            "iqr": 0.0,
            "lower_bound": 0.0,
            "upper_bound": 0.0,
            "outlier_count": 0,
            "outlier_pct": 0.0,
        }

    q1 = float(clean.quantile(0.25))
    q3 = float(clean.quantile(0.75))
    iqr = q3 - q1
    lower_bound = q1 - 1.5 * iqr
    upper_bound = q3 + 1.5 * iqr
    outliers = clean[(clean < lower_bound) | (clean > upper_bound)]
    outlier_count = int(len(outliers))
    outlier_pct = round((outlier_count / len(clean)) * 100, 2) if len(clean) > 0 else 0.0

    return {
        "q1": round(q1, 4),
        "q3": round(q3, 4),
        "iqr": round(iqr, 4),
        "lower_bound": round(lower_bound, 4),
        "upper_bound": round(upper_bound, 4),
        "outlier_count": outlier_count,
        "outlier_pct": outlier_pct,
    }


def get_outlier_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Return a summary DataFrame of IQR-detected outliers across all numeric columns."""
    numeric_cols = get_numeric_columns(df)
    records = []
    for col in numeric_cols:
        stats = compute_iqr_bounds(df[col])
        records.append(
            {
                "Column": col,
                "Q1 (25%)": stats["q1"],
                "Q3 (75%)": stats["q3"],
                "IQR": stats["iqr"],
                "Lower Fence": stats["lower_bound"],
                "Upper Fence": stats["upper_bound"],
                "Outlier Count": stats["outlier_count"],
                "Outlier (%)": stats["outlier_pct"],
            }
        )
    return pd.DataFrame(records)


def get_missing_values_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Return per-column missing values count and percentage."""
    total_rows = len(df)
    missing_counts = df.isna().sum()
    rows = []
    for col in df.columns:
        cnt = int(missing_counts[col])
        pct = round((cnt / total_rows) * 100, 2) if total_rows > 0 else 0.0
        rows.append(
            {
                "Column": str(col),
                "Missing Count": cnt,
                "Missing (%)": pct,
                "Data Type": str(df[col].dtype),
            }
        )
    return pd.DataFrame(rows).sort_values(by="Missing Count", ascending=False).reset_index(drop=True)


def get_duplicate_rows(df: pd.DataFrame) -> pd.DataFrame:
    """Return all rows involved in duplicate occurrences."""
    if df.empty:
        return df.copy()
    mask = df.duplicated(keep=False)
    return df.loc[mask].copy()


def analyze_dataset(df: pd.DataFrame) -> dict[str, Any]:
    """Run comprehensive automated analysis on a DataFrame and return structured metrics and tables."""
    total_rows = int(len(df))
    total_cols = int(len(df.columns))
    total_cells = total_rows * total_cols
    total_missing = int(df.isna().sum().sum())
    missing_pct = round((total_missing / total_cells) * 100, 2) if total_cells > 0 else 0.0
    duplicate_count = int(df.duplicated().sum())
    duplicate_pct = round((duplicate_count / total_rows) * 100, 2) if total_rows > 0 else 0.0
    memory_kb = round(float(df.memory_usage(deep=True).sum()) / 1024.0, 2)

    numeric_cols = get_numeric_columns(df)
    categorical_cols = get_categorical_columns(df)

    numeric_summary = (
        df[numeric_cols].describe().T.round(3).reset_index().rename(columns={"index": "Column"})
        if numeric_cols
        else pd.DataFrame()
    )

    categorical_summary = (
        df[categorical_cols].astype(str).replace("nan", np.nan).describe().T.reset_index().rename(columns={"index": "Column"})
        if categorical_cols
        else pd.DataFrame()
    )

    dtype_counts = (
        df.dtypes.astype(str)
        .value_counts()
        .reset_index()
    )
    dtype_counts.columns = ["Data Type", "Column Count"]

    outlier_df = get_outlier_summary(df)
    total_outliers = int(outlier_df["Outlier Count"].sum()) if not outlier_df.empty else 0

    return {
        "total_rows": total_rows,
        "total_cols": total_cols,
        "total_missing": total_missing,
        "missing_pct": missing_pct,
        "duplicate_count": duplicate_count,
        "duplicate_pct": duplicate_pct,
        "memory_kb": memory_kb,
        "numeric_cols": numeric_cols,
        "categorical_cols": categorical_cols,
        "numeric_summary": numeric_summary,
        "categorical_summary": categorical_summary,
        "missing_summary": get_missing_values_summary(df),
        "duplicate_rows": get_duplicate_rows(df),
        "dtype_counts": dtype_counts,
        "outlier_summary": outlier_df,
        "total_outliers": total_outliers,
    }
