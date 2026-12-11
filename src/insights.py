"""Automated insights and conclusions generator for cleaned datasets."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.data_analyzer import analyze_dataset, get_categorical_columns, get_numeric_columns
from src.data_cleaner import detect_date_candidate_columns


def generate_insights(df: pd.DataFrame, cleaning_logs: list[str] | None = None) -> dict[str, list[str]]:
    """
    Automatically extract beginner-friendly insights grouped into four categories:
    - extremes: Highest and lowest values
    - trends: Time-based or category dominance trends
    - relationships: Strongest numeric correlations and category group differences
    - statistics: Key data quality and statistical findings
    """
    if df is None or df.empty:
        return {
            "extremes": ["No rows available to derive min/max insights."],
            "trends": ["No rows available to detect trends."],
            "relationships": ["No rows available to evaluate column relationships."],
            "statistics": ["Upload or load a dataset to inspect statistical findings."],
        }

    analysis = analyze_dataset(df)
    numeric_cols = get_numeric_columns(df)
    categorical_cols = get_categorical_columns(df)

    extremes: list[str] = []
    trends: list[str] = []
    relationships: list[str] = []
    statistics: list[str] = []

    # 1. Highest and lowest values
    label_col = categorical_cols[0] if categorical_cols else None
    for col in numeric_cols[:5]:
        valid = df[col].dropna()
        if valid.empty:
            continue
        max_idx = valid.idxmax()
        min_idx = valid.idxmin()
        max_val = valid.loc[max_idx]
        min_val = valid.loc[min_idx]

        max_ctx = f" ({df.loc[max_idx, label_col]})" if label_col and pd.notna(df.loc[max_idx, label_col]) else ""
        min_ctx = f" ({df.loc[min_idx, label_col]})" if label_col and pd.notna(df.loc[min_idx, label_col]) else ""
        extremes.append(
            f"**{col}**: Highest value is **{max_val:,.2f}**{max_ctx} and lowest value is **{min_val:,.2f}**{min_ctx}."
        )
    if not extremes:
        extremes.append("No numeric columns found to calculate highest and lowest values.")

    # 2. Important trends (date trend + dominant categories)
    date_cols = detect_date_candidate_columns(df)
    if date_cols and numeric_cols:
        dcol = date_cols[0]
        target_num = numeric_cols[-1]  # Often Revenue/Total/Amount or primary metric
        temp = df[[dcol, target_num]].copy()
        temp["_dt"] = pd.to_datetime(temp[dcol], errors="coerce", format="mixed")
        temp = temp.dropna(subset=["_dt", target_num]).sort_values("_dt")
        if len(temp) >= 4:
            mid = len(temp) // 2
            first_half = float(temp.iloc[:mid][target_num].mean())
            second_half = float(temp.iloc[mid:][target_num].mean())
            if first_half != 0:
                pct_change = ((second_half - first_half) / abs(first_half)) * 100
                direction = "increased" if pct_change > 2 else ("decreased" if pct_change < -2 else "remained steady")
                trends.append(
                    f"Over time (`{dcol}`), average **{target_num}** {direction} by **{abs(pct_change):.1f}%** "
                    f"from the first half ({first_half:,.2f}) to the second half ({second_half:,.2f})."
                )

    for ccol in categorical_cols[:3]:
        if ccol in date_cols:
            continue
        vc = df[ccol].dropna().astype(str).value_counts()
        if not vc.empty and len(vc) < len(df) * 0.8:
            top_cat = vc.index[0]
            top_cnt = int(vc.iloc[0])
            top_pct = (top_cnt / len(df)) * 100
            trends.append(
                f"In **{ccol}**, the most frequent value is **'{top_cat}'** with **{top_cnt}** records (**{top_pct:.1f}%** of data)."
            )

    if not trends:
        trends.append("No clear time-series or categorical concentration trends were detected.")

    # 3. Column relationships
    if len(numeric_cols) >= 2:
        corr = df[numeric_cols].corr(numeric_only=True)
        pairs: list[tuple[float, str, str]] = []
        for i, col_a in enumerate(corr.columns):
            for j in range(i + 1, len(corr.columns)):
                col_b = corr.columns[j]
                val = corr.iloc[i, j]
                if pd.notna(val):
                    pairs.append((float(val), str(col_a), str(col_b)))
        if pairs:
            pairs.sort(key=lambda item: abs(item[0]), reverse=True)
            strongest_val, col_a, col_b = pairs[0]
            strength = (
                "strong" if abs(strongest_val) >= 0.7
                else "moderate" if abs(strongest_val) >= 0.4
                else "weak"
            )
            sign = "positive" if strongest_val >= 0 else "negative"
            relationships.append(
                f"Strongest numeric relationship: **{col_a}** and **{col_b}** show a **{strength} {sign} correlation** (`r = {strongest_val:.2f}`)."
            )
            if len(pairs) > 1:
                sec_val, s_a, s_b = pairs[1]
                relationships.append(
                    f"Secondary relationship: **{s_a}** and **{s_b}** have a correlation of `r = {sec_val:.2f}`."
                )

    non_date_cats = [c for c in categorical_cols if c not in date_cols and df[c].nunique(dropna=True) <= 20]
    if non_date_cats and numeric_cols:
        g_cat = non_date_cats[0]
        g_num = numeric_cols[-1]
        grouped_means = df.groupby(g_cat, dropna=True)[g_num].mean().dropna().sort_values(ascending=False)
        if len(grouped_means) >= 2:
            top_g = grouped_means.index[0]
            bot_g = grouped_means.index[-1]
            relationships.append(
                f"Across **{g_cat}**, **'{top_g}'** leads in average **{g_num}** ({grouped_means.iloc[0]:,.2f}), "
                f"compared to **'{bot_g}'** ({grouped_means.iloc[-1]:,.2f})."
            )

    if not relationships:
        relationships.append("At least two numeric columns or a category-numeric pair are needed to detect relationships.")

    # 4. Key statistical findings
    completeness = 100.0 - analysis["missing_pct"]
    statistics.append(
        f"Dataset completeness stands at **{completeness:.2f}%** across **{analysis['total_rows']:,} rows** and **{analysis['total_cols']} columns**."
    )
    statistics.append(
        f"Remaining duplicates: **{analysis['duplicate_count']}** | Remaining IQR outliers across numeric columns: **{analysis['total_outliers']}**."
    )
    for col in numeric_cols[:3]:
        s = df[col].dropna()
        if not s.empty:
            mean_v = float(s.mean())
            med_v = float(s.median())
            std_v = float(s.std()) if len(s) > 1 else 0.0
            skew_note = "right-skewed" if mean_v > med_v * 1.1 else ("left-skewed" if mean_v < med_v * 0.9 else "fairly balanced")
            statistics.append(
                f"**{col}** averages **{mean_v:,.2f}** (median: **{med_v:,.2f}**, std dev: **{std_v:,.2f}**), indicating a {skew_note} distribution."
            )

    if cleaning_logs:
        statistics.append(f"Total cleaning operations recorded in this session: **{len(cleaning_logs)}**.")

    return {
        "extremes": extremes,
        "trends": trends,
        "relationships": relationships,
        "statistics": statistics,
    }
