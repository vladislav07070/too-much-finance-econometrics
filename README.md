# Too Much Finance: Econometrics

An econometrics project studying the relationship between financial development
and economic growth using World Development Indicators (WDI) data.

## Project structure

- `data/raw/` — source WDI files (CSV or Excel).
- `data/processed/` — cleaned analysis sample produced by the preparation script.
- `src/` — analysis scripts, run them in numerical order:
  1. `01_data_prep.py` — parse WDI, build the sample (`clean_sample.csv`) and the selection journal (`selection_journal.csv`).
  2. `02_descriptive.py` — descriptive statistics, credit groups, correlation matrix.
  3. `03_regression.py` — OLS (linear vs quadratic), HC3, partial F-test, Koenker test, VIF, turning point with a delta-method CI, leverage/Cook's D, robustness checks.
  4. `04_excel_export.py` — Excel workbook where every result is a live formula.
  5. `05_generate_charts.py` — figures (PNG, 300 dpi).
- `outputs/figures/` — generated figures.
- `outputs/Too_Much_Finance_Final.xlsx` — generated Excel workbook.

## Setup

Use Python 3.10 or later:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Run the pipeline:

```powershell
python src/01_data_prep.py
python src/02_descriptive.py
python src/03_regression.py
python src/04_excel_export.py
python src/05_generate_charts.py
```

Excel computes every value on opening. Matrix blocks (X'X, (X'X)⁻¹, β, HC3) are legacy array formulas:
to edit one, select the whole block and confirm with Ctrl+Shift+Enter.