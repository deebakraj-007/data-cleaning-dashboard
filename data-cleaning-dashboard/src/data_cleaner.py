"""Modular data cleaning operations with audit logging."""

from __future__ import annotations

import re
from typing import Any

import numpy as np
import pandas as pd

from src.data_analyzer import compute_iqr_bounds, get_numeric_columns


def handle_missing_values(
    df: pd.DataFrame,
    strategies: dict[str, str],
) -> tuple[pd.DataFrame, list[str]]:
    """
    Handle missing values per column according to the provided strategy mapping.

    Supported strategies:
    - "Leave Unchanged"
    - "Mean" (numeric columns only)
    - "Median" (numeric columns only)
    - "Mode"
    - "Remove Rows"
    """
    cleaned = df.copy()
    logs: list[str] = []

    cols_to_drop_rows = [
        col for col, strat in strategies.items()
        if strat == "Remove Rows" and col in cleaned.columns and cleaned[col].isna().any()
    ]
    if cols_to_drop_rows:
        before_rows = len(cleaned)
        cleaned = cleaned.dropna(subset=cols_to_drop_rows)
        removed = before_rows - len(cleaned)
        if removed > 0:
            logs.append(
                f"Removed {removed} row(s) with missing values in: {', '.join(cols_to_drop_rows)}."
            )

    for col, strat in strategies.items():
        if col not in cleaned.columns or strat in {"Leave Unchanged", "Remove Rows"}:
            continue
        missing_count = int(cleaned[col].isna().sum())
        if missing_count == 0:
            continue

        if strat == "Mean":
            if pd.api.types.is_numeric_dtype(cleaned[col]):
                fill_val = float(cleaned[col].mean())
                if pd.api.types.is_integer_dtype(cleaned[col]):
                    fill_val = round(fill_val)
                cleaned[col] = cleaned[col].fillna(fill_val)
                logs.append(f"Filled {missing_count} missing value(s) in '{col}' using Mean ({fill_val:.2f}).")
            else:
                logs.append(f"Skipped Mean for non-numeric column '{col}'.")
        elif strat == "Median":
            if pd.api.types.is_numeric_dtype(cleaned[col]):
                fill_val = float(cleaned[col].median())
                if pd.api.types.is_integer_dtype(cleaned[col]):
                    fill_val = round(fill_val)
                cleaned[col] = cleaned[col].fillna(fill_val)
                logs.append(f"Filled {missing_count} missing value(s) in '{col}' using Median ({fill_val:.2f}).")
            else:
                logs.append(f"Skipped Median for non-numeric column '{col}'.")
        elif strat == "Mode":
            mode_series = cleaned[col].mode(dropna=True)
            if not mode_series.empty:
                fill_val = mode_series.iloc[0]
                cleaned[col] = cleaned[col].fillna(fill_val)
                logs.append(f"Filled {missing_count} missing value(s) in '{col}' using Mode ('{fill_val}').")

    return cleaned, logs


def remove_duplicates(df: pd.DataFrame, keep: str = "first") -> tuple[pd.DataFrame, list[str]]:
    """Remove exact duplicate rows from the DataFrame."""
    cleaned = df.copy()
    before_rows = len(cleaned)
    dup_count = int(cleaned.duplicated(keep=keep).sum())
    if dup_count == 0:
        return cleaned, ["No duplicate rows detected to remove."]

    cleaned = cleaned.drop_duplicates(keep=keep).reset_index(drop=True)
    removed = before_rows - len(cleaned)
    return cleaned, [f"Removed {removed} duplicate row(s) (kept '{keep}' occurrence)."]


def handle_outliers_iqr(
    df: pd.DataFrame,
    columns: list[str],
    method: str = "Cap to IQR Bounds",
) -> tuple[pd.DataFrame, list[str]]:
    """
    Detect and handle outliers in selected numeric columns using the IQR method.

    Supported methods:
    - "Do Nothing"
    - "Cap to IQR Bounds"
    - "Remove Outlier Rows"
    - "Replace with Median"
    """
    cleaned = df.copy()
    logs: list[str] = []

    if method == "Do Nothing" or not columns:
        return cleaned, logs

    valid_cols = [c for c in columns if c in get_numeric_columns(cleaned)]
    if not valid_cols:
        return cleaned, logs

    if method == "Remove Outlier Rows":
        mask_keep = pd.Series(True, index=cleaned.index)
        details: list[str] = []
        for col in valid_cols:
            bounds = compute_iqr_bounds(cleaned[col])
            if bounds["outlier_count"] > 0:
                col_valid = cleaned[col].isna() | (
                    (cleaned[col] >= bounds["lower_bound"]) & (cleaned[col] <= bounds["upper_bound"])
                )
                mask_keep &= col_valid
                details.append(f"{col} ({bounds['outlier_count']})")
        before_rows = len(cleaned)
        cleaned = cleaned.loc[mask_keep].reset_index(drop=True)
        removed = before_rows - len(cleaned)
        if removed > 0:
            logs.append(
                f"Removed {removed} outlier row(s) using IQR bounds across: {', '.join(details)}."
            )
        else:
            logs.append("No IQR outliers found to remove in the selected columns.")
        return cleaned, logs

    for col in valid_cols:
        bounds = compute_iqr_bounds(cleaned[col])
        outlier_count = int(bounds["outlier_count"])
        if outlier_count == 0:
            continue

        lower = bounds["lower_bound"]
        upper = bounds["upper_bound"]
        if method == "Cap to IQR Bounds":
            cleaned[col] = cleaned[col].clip(lower=lower, upper=upper)
            logs.append(
                f"Capped {outlier_count} outlier(s) in '{col}' to IQR bounds [{lower:.2f}, {upper:.2f}]."
            )
        elif method == "Replace with Median":
            median_val = float(cleaned[col].median())
            outlier_mask = (cleaned[col] < lower) | (cleaned[col] > upper)
            cleaned.loc[outlier_mask, col] = median_val
            logs.append(
                f"Replaced {outlier_count} outlier(s) in '{col}' with Median ({median_val:.2f})."
            )

    if not logs:
        logs.append("No IQR outliers required adjustment in the selected columns.")
    return cleaned, logs


def _looks_like_date_series(series: pd.Series) -> bool:
    """Heuristically check whether an object/string series primarily holds date strings."""
    sample = series.dropna().astype(str).str.strip()
    if sample.empty:
        return False
    sample = sample.head(25)
    parsed = pd.to_datetime(sample, errors="coerce", format="mixed", dayfirst=False)
    valid_ratio = parsed.notna().mean()
    # Avoid treating pure numbers like "1001" as dates
    numeric_only = sample.str.fullmatch(r"-?\d+(\.\d+)?").mean()
    return bool(valid_ratio >= 0.75 and numeric_only < 0.5)


def _clean_numeric_string(val: Any) -> Any:
    """Strip common currency symbols, commas, and percent signs from numeric-looking text."""
    if pd.isna(val):
        return np.nan
    text = str(val).strip()
    if not text:
        return np.nan
    cleaned_text = re.sub(r"[$€£,\s%]", "", text)
    return cleaned_text


def standardize_formats(
    df: pd.DataFrame,
    trim_whitespace: bool = True,
    text_case: str = "None",
    text_columns: list[str] | None = None,
    standardize_dates: bool = True,
    date_columns: list[str] | None = None,
    convert_numeric_strings: bool = False,
    numeric_string_columns: list[str] | None = None,
    clean_column_names: bool = False,
) -> tuple[pd.DataFrame, list[str]]:
    """Correct inconsistent whitespace, text casing, date formats, numeric strings, and column names."""
    cleaned = df.copy()
    logs: list[str] = []

    if clean_column_names:
        new_cols = [
            re.sub(r"\s+", "_", str(col).strip())
            for col in cleaned.columns
        ]
        if new_cols != list(cleaned.columns):
            cleaned.columns = new_cols
            logs.append("Standardized column names (trimmed whitespace and replaced spaces with '_').")

    object_cols = list(cleaned.select_dtypes(include=["object", "string"]).columns)

    if trim_whitespace and object_cols:
        changed_cols = []
        for col in object_cols:
            non_na = cleaned[col].notna()
            before = cleaned.loc[non_na, col].astype(str)
            after = before.str.strip().str.replace(r"\s+", " ", regex=True)
            if not before.equals(after):
                cleaned.loc[non_na, col] = after
                changed_cols.append(col)
        if changed_cols:
            logs.append(f"Trimmed extra whitespace in: {', '.join(changed_cols)}.")

    if text_case != "None":
        target_text_cols = text_columns if text_columns is not None else object_cols
        case_changed = []
        for col in target_text_cols:
            if col not in cleaned.columns:
                continue
            non_na = cleaned[col].notna()
            before = cleaned.loc[non_na, col].astype(str)
            if text_case == "Title Case":
                after = before.str.title()
            elif text_case == "Lowercase":
                after = before.str.lower()
            elif text_case == "Uppercase":
                after = before.str.upper()
            else:
                continue
            if not before.equals(after):
                cleaned.loc[non_na, col] = after
                case_changed.append(col)
        if case_changed:
            logs.append(f"Applied {text_case} formatting to: {', '.join(case_changed)}.")

    if standardize_dates:
        candidates = date_columns if date_columns is not None else [
            col for col in object_cols if _looks_like_date_series(cleaned[col])
        ]
        date_changed = []
        for col in candidates:
            if col not in cleaned.columns:
                continue
            parsed = pd.to_datetime(cleaned[col], errors="coerce", format="mixed", dayfirst=True)
            if parsed.notna().sum() > 0:
                formatted = parsed.dt.strftime("%Y-%m-%d")
                # Keep missing values as NaN
                formatted = formatted.where(parsed.notna(), np.nan)
                cleaned[col] = formatted
                date_changed.append(col)
        if date_changed:
            logs.append(f"Standardized date values to YYYY-MM-DD in: {', '.join(date_changed)}.")

    if convert_numeric_strings and numeric_string_columns:
        converted_cols = []
        for col in numeric_string_columns:
            if col not in cleaned.columns:
                continue
            cleaned_vals = cleaned[col].map(_clean_numeric_string)
            numeric_series = pd.to_numeric(cleaned_vals, errors="coerce")
            if numeric_series.notna().sum() > 0:
                cleaned[col] = numeric_series
                converted_cols.append(col)
        if converted_cols:
            logs.append(f"Converted numeric text values to numeric dtype in: {', '.join(converted_cols)}.")

    if not logs:
        logs.append("No formatting changes were required.")

    return cleaned, logs


def detect_date_candidate_columns(df: pd.DataFrame) -> list[str]:
    """Return object/string columns that appear to contain dates."""
    candidates = []
    for col in df.select_dtypes(include=["object", "string"]).columns:
        if _looks_like_date_series(df[col]):
            candidates.append(col)
    return candidates


def detect_numeric_string_columns(df: pd.DataFrame) -> list[str]:
    """Return object/string columns that appear to contain formatted numbers (e.g. '$1,200')."""
    candidates = []
    for col in df.select_dtypes(include=["object", "string"]).columns:
        sample = df[col].dropna().astype(str).head(25)
        if sample.empty:
            continue
        cleaned_vals = sample.map(_clean_numeric_string)
        parsed = pd.to_numeric(cleaned_vals, errors="coerce")
        if parsed.notna().mean() >= 0.75:
            candidates.append(col)
    return candidates
