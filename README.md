# Too Much Finance: Econometrics

An econometrics project studying the relationship between financial development
and economic growth using World Development Indicators (WDI) data.

## Project structure

- `data/raw/` — source WDI files (CSV or Excel).
- `data/processed/` — cleaned analysis sample produced by the preparation script.
- `src/` — analysis scripts, run them in numerical order:
  1. `01_data_prep.py` — parse WDI, build the sample (`clean_sample.csv`) and the selection journal (`selection_journal.csv`).
  2. `02_descriptive.py` — descriptive statistics, credit groups, correlation matrix.
  3. `03_regression.py` — OLS (linear vs quadratic table), HC3, partial F-test and robust Wald for q², Koenker test, VIF, turning point with a delta-method CI, slopes at min/max and at 30% / 100% of GDP, SLM test, leverage/Cook's D, robustness checks, alternative specifications.
  4. `04_generate_charts.py` — figures (PNG, 300 dpi) and `outputs/tables/*.csv`; run **before** the Excel export, the workbook embeds the figures.
  5. `05_excel_export.py` — Excel workbook: live formulas, plus sheets «Модели_сравнение», «Альт_спецификации», «Графики».
  - `alt_specs.py` — helper module: alternative specifications (thresholds, slopes, SLM p-values).
- `outputs/figures/` — generated figures (fig1 curve, fig2 distribution + alternative thresholds, fig3 residual diagnostics).
- `outputs/tables/` — alternative specifications and slopes (CSV).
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
python src/04_generate_charts.py
python src/05_excel_export.py
```

Excel computes every value on opening. Matrix blocks (X'X, (X'X)⁻¹, β, HC3) are legacy array formulas:
to edit one, select the whole block and confirm with Ctrl+Shift+Enter.