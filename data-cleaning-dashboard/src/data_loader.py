"""Dataset loading and schema inspection utilities."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any, BinaryIO

import pandas as pd

SAMPLE_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "sample_sales_data.csv"


class DatasetLoadError(Exception):
    """Raised when an uploaded or sample dataset cannot be loaded cleanly."""


def load_csv_bytes(raw_bytes: bytes) -> pd.DataFrame:
    """Load CSV bytes using common encodings with helpful error handling."""
    encodings = ("utf-8", "utf-8-sig", "latin1", "cp1252")
    last_error: Exception | None = None

    for encoding in encodings:
        try:
            text_stream = io.StringIO(raw_bytes.decode(encoding))
            df = pd.read_csv(text_stream, sep=None, engine="python")
            if df.empty and len(df.columns) == 0:
                raise DatasetLoadError("The uploaded CSV file contains no columns or rows.")
            return df
        except UnicodeDecodeError as exc:
            last_error = exc
        except pd.errors.EmptyDataError as exc:
            raise DatasetLoadError("The uploaded CSV file is empty.") from exc
        except Exception as exc:
            last_error = exc

    raise DatasetLoadError(f"Could not parse the CSV file: {last_error}")


def load_excel_bytes(raw_bytes: bytes, sheet_name: str | int = 0) -> tuple[pd.DataFrame, list[str]]:
    """Load an Excel workbook (.xlsx/.xlsm) and return the selected DataFrame and sheet names."""
    try:
        excel_buffer = io.BytesIO(raw_bytes)
        excel_file = pd.ExcelFile(excel_buffer, engine="openpyxl")
        sheets = list(excel_file.sheet_names)
        if not sheets:
            raise DatasetLoadError("The uploaded Excel workbook has no worksheets.")
        df = pd.read_excel(excel_file, sheet_name=sheet_name)
        if df.empty and len(df.columns) == 0:
            raise DatasetLoadError("The selected Excel worksheet is empty.")
        return df, sheets
    except DatasetLoadError:
        raise
    except ImportError as exc:
        raise DatasetLoadError("Missing 'openpyxl' dependency required to read Excel files.") from exc
    except Exception as exc:
        raise DatasetLoadError(f"Could not read the Excel file: {exc}") from exc


def load_uploaded_file(uploaded_file: BinaryIO, file_name: str, sheet_name: str | int = 0) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load an uploaded CSV or Excel file and return (DataFrame, metadata)."""
    if uploaded_file is None:
        raise DatasetLoadError("No file was provided.")

    suffix = Path(file_name).suffix.lower()
    raw_bytes = uploaded_file.read()
    if not raw_bytes:
        raise DatasetLoadError("The uploaded file is empty (0 bytes).")

    if suffix == ".csv":
        df = load_csv_bytes(raw_bytes)
        metadata = {"source": file_name, "file_type": "CSV", "sheets": []}
        return df, metadata

    if suffix in {".xlsx", ".xlsm"}:
        df, sheets = load_excel_bytes(raw_bytes, sheet_name=sheet_name)
        metadata = {"source": file_name, "file_type": "Excel", "sheets": sheets}
        return df, metadata

    raise DatasetLoadError(
        f"Unsupported file format '{suffix}'. Please upload a .csv or .xlsx file."
    )


def load_sample_dataset(path: Path = SAMPLE_DATA_PATH) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load the built-in sample dataset for instant testing."""
    if not path.exists():
        raise DatasetLoadError(f"Sample dataset not found at {path}.")
    df = pd.read_csv(path)
    metadata = {"source": path.name, "file_type": "Sample CSV", "sheets": []}
    return df, metadata


def get_schema_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Return a clean table describing column names, dtypes, non-null counts, missing counts, and unique values."""
    total_rows = len(df)
    rows = []
    for col in df.columns:
        non_null = int(df[col].notna().sum())
        missing = int(df[col].isna().sum())
        missing_pct = round((missing / total_rows) * 100, 2) if total_rows > 0 else 0.0
        unique_count = int(df[col].nunique(dropna=True))
        sample_vals = df[col].dropna().astype(str).head(2).tolist()
        rows.append(
            {
                "Column Name": str(col),
                "Data Type": str(df[col].dtype),
                "Non-Null Count": non_null,
                "Missing Count": missing,
                "Missing (%)": missing_pct,
                "Unique Values": unique_count,
                "Sample Values": ", ".join(sample_vals) if sample_vals else "—",
            }
        )
    return pd.DataFrame(rows)
