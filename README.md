# Too Much Finance: Econometrics

An econometrics project studying the relationship between financial development
and economic growth using World Development Indicators (WDI) data.

## Project structure

- `data/raw/` — source WDI files (CSV or Excel).
- `data/processed/` — cleaned analysis sample produced by the preparation script.
- `src/` — analysis scripts, intended to run in numerical order:
  1. `01_data_prep.py` — clean and prepare the data, including centering `q`.
  2. `02_descriptive.py` — calculate descriptive statistics and group countries.
  3. `03_regression.py` — estimate OLS and quadratic models; run HC3 and Cook's D analyses.
  4. `04_excel_export.py` — generate an Excel workbook with live formulas.
- `outputs/figures/` — generated figures (PNG, 300 dpi).
- `outputs/Too_Much_Finance_Final.xlsx` — generated Excel workbook.

## Setup

Use Python 3.10 or later:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Place the source WDI dataset in `data/raw/`. The analysis scripts are scaffold
files; implement the data-specific logic before running the pipeline.
