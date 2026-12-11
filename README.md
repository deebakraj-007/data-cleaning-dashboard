# Data Cleaning & Visualization Dashboard

A modern, beginner-friendly Python web application built with **Streamlit** that lets users upload raw CSV or Excel datasets, automatically inspect data quality, clean missing values, duplicate records, outliers, and inconsistent formats, explore dynamic visualizations, compare before-and-after results, and export cleaned data and analysis reports.

---

## Technologies Used

- **Frontend:** Streamlit, HTML5, CSS3 (custom blue-and-white theme)
- **Backend:** Python 3.12
- **Libraries:**
  - `pandas` – Data loading, cleaning, and manipulation
  - `numpy` – Numerical computations
  - `matplotlib` & `seaborn` – Statistical and high-resolution static visualizations
  - `plotly` – Interactive charts and dashboards
  - `openpyxl` – Excel (`.xlsx`) reading and formatted export
  - `streamlit` – Interactive web interface

---

## Project Structure

```text
data-cleaning-dashboard/
├── app.py                     # Main Streamlit application & sidebar navigation
├── requirements.txt           # Python dependencies
├── README.md                  # Project documentation
├── .streamlit/
│   └── config.toml            # Blue & white Streamlit theme settings
├── assets/
│   └── style.css              # Custom HTML/CSS styling for cards and layout
├── data/
│   └── sample_sales_data.csv  # Sample CSV with missing values, duplicates, formats & outliers
├── src/
│   ├── data_loader.py         # CSV/Excel loading, sample dataset & schema inspection
│   ├── data_analyzer.py       # Automated analysis (missing, duplicates, stats, IQR outliers)
│   ├── data_cleaner.py        # Missing value handling, deduplication, IQR outliers & formatting
│   ├── visualizer.py          # Bar, Pie, Histogram, Box, Scatter, Heatmap & Line charts
│   ├── insights.py            # Automated insights (extremes, trends, relationships, stats)
│   └── report_generator.py    # Export CSV, Excel, HTML & Markdown project reports
├── ui/
│   ├── components.py          # Reusable KPI cards, headers, and insight cards
│   └── pages.py               # Views for all 7 navigation pages
└── tests/
    └── test_pipeline.py       # Automated tests for backend & Streamlit app
```

---

## Installation Steps

1. **Navigate to the project directory:**
   ```bash
   cd data-cleaning-dashboard
   ```

2. **Create and activate a virtual environment (recommended):**
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .\.venv\Scripts\Activate.ps1
   # macOS / Linux:
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

---

## How to Run the Application

Start the Streamlit development server:

```bash
streamlit run app.py
```

Open the local URL shown in your terminal (typically `http://localhost:8501`) in your browser.

---

## Project Features

1. **Home Dashboard:** Project overview, active dataset KPIs, quick upload widget, and one-click sample dataset loading.
2. **Dataset Upload:** Supports `.csv` and `.xlsx`/`.xlsm` (including multi-sheet Excel selection), displays row/column counts, data preview, and schema/data types.
3. **Data Analysis:** Automatically reports record counts, column counts, missing values breakdown, duplicate rows, numerical/categorical statistical summaries, data types, and IQR outlier metrics.
4. **Data Cleaning:**
   - Handle missing values using **Mean**, **Median**, **Mode**, or **Remove Rows**.
   - Detect and remove **duplicate records**.
   - Detect outliers via the **IQR method** and handle them by **Capping**, **Removing**, or **Replacing with Median**.
   - Standardize inconsistent formats (whitespace trimming, text casing, mixed date formats `YYYY-MM-DD`, numeric text strings, and column names).
   - Includes a one-click **Recommended Auto-Clean** option and a **Reset to Original** control.
5. **Data Visualization:** Dynamically generates **Bar Charts**, **Pie Charts**, **Histograms**, **Box Plots**, **Scatter Plots**, **Correlation Heatmaps**, and **Line Charts** using **Plotly**, **Seaborn**, and **Matplotlib**.
6. **Before & After Comparison:** Side-by-side metrics, comparison charts, dataset previews, cleaning logs, and automated insights.
7. **Download Report & Insights:** Download cleaned datasets as **CSV** or **Excel**, download **PNG/HTML charts**, and export a full **HTML** or **Markdown** project analysis report with automated insights.
