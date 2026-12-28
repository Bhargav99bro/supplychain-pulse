# SupplyChain Pulse
**Data analytics project 05 · inventory and supplier operations intelligence**

A small, local business intelligence application that turns purchase orders and daily SKU inventory into actionable service-level metrics. It deliberately uses an original, deterministic **fictional simulation**, not scraped, proprietary or live company information.

## Problem and business question
A company can have high customer fill rates while suppliers repeatedly miss delivery promises. Aggregate metrics alone hide SKU-level stockouts and inbound bottlenecks. This project asks: **which supplier and product observations merit a replenishment or delivery review, and why?**

## Run on Windows
1. Extract the ZIP to a new folder and install Python 3.10+ if needed.
2. Double-click `run-windows.bat`. A local browser opens at **http://127.0.0.1:8875**.
3. Alternatively open PowerShell in the folder: `py -3 -m supplypulse.server --open`.
4. Choose a date interval, supplier, category or product; apply filters. Click a supplier row or product to drill down. Export selected SKU metrics as CSV.
5. Generate the optional offline Excel analysis workbook by installing `requirements-optional.txt` and running `py -3 -m supplypulse.export`, then open `docs/SupplyChain_Pulse_Analysis.xlsx`.
6. Press Ctrl+C in the terminal to shut down.

No package installation or internet connection is required for the core dashboard. Excel regeneration is optional: `py -3 -m pip install -r requirements-optional.txt`, then `py -3 -m supplypulse.export`.

On Linux/macOS: `python3 -m supplypulse.server --open` or `sh run.sh`. If port 8875 is occupied, pass `--port 8876`.

## Snapshot of the default synthetic case
Seed 240519 · 1 Jan–29 Jun 2026 · 8 suppliers · 32 SKUs · 1,019 purchase orders · 5,760 daily SKU observations.

| Measure | Result | Definition |
|---|---:|---|
| OTIF | **76.94%** (764/993) | Due order received on/before due date and in full, divided by due orders matured by cutoff. |
| Mean actual lead time | **4.94 days** | Receipt date − order date; only received orders in due cohort. |
| Supplier unit fill | **97.44%** | Total units ultimately received by dataset cutoff / due-cohort ordered units. |
| Customer immediate fill | **97.41%** | 120,181 fulfilled / 123,372 demand units. |
| Lost demand | **3,191 units** | Demand not immediately fulfilled. |
| Stockout exposure | **3.16%** (182/5,760) | SKU-days with any unfulfilled demand / observed SKU-days. |
| At-risk SKU signal | **21/32** | Ending stock below reorder point or zero. This is not a stockout forecast. |

**Interpretation:** the fictional Meridian Electronics scorecard has 52.10% OTIF across 119 due orders and mean lead time 8.72 days versus 8 planned. The Panel SKU loses 427 units across 16 stockout days and ends below its reorder point (187 vs 291). A real operations team would inspect these actual transactions, SLA definitions, economic costs and demand risk before changing replenishment or supplier terms. The simulated data does not establish causality or actual savings.

**Technical verification:** 24 automated tests passed, including actual HTTP route requests, independent OTIF recomputation in Python, filter drill-down, deterministic repeat generation, inventory continuity and receipt reconciliation. All 6 SQL data-quality checks returned zero errors. JavaScript parsed successfully. Twenty repeated unfiltered local SQL-backed dashboard computations in this build environment: median 28.64 ms, max 77.74 ms; not a production benchmark. See `docs/test-results.txt` and `docs/analysis-report.json`. Browser UI visual rendering on target Windows was not independently verified in this environment.

## Data model and lineage

```
suppliers 1 ── * products 1 ── * purchase_orders
                       └─── * inventory_daily
metadata: simulation seed, observation start, and as-of date
```

- **suppliers:** fictional identifier, name, planned lead time.
- **products:** SKU, category, supplier, reorder point, target stock and nominal unit cost.
- **purchase_orders:** order date, due date, actual observed receipt date (NULL when not received by cutoff), order and observed received units.
- **inventory_daily:** one row per calendar date/SKU; opening stock, receipts, demand, immediate fulfillment, lost demand and closing stock.
- Simulation uses weekday effects, seeded demand variation, a promo surge, supplier-specific delays and incomplete deliveries. Orders are created from inventory position and target stock, and due dates reflect planned lead time.
- Daily balance: opening + receipts − fulfilled = closing. Demand = fulfilled + lost demand. Receipts reconcile to observed purchase orders. No negative stock. Data quality rules are executable in SQL.

**Date semantics:** filters choose a due-date cohort for purchase orders and observation-day cohort for inventory. Actual order receipts remain known up to the overall dataset as-of date even if an earlier due cohort is filtered. This is a retrospective report, not historical point-in-time backtesting. Supplier fill is distinct from customer fill. If no denominator exists, the API returns NULL and the UI displays N/A. Rank and percentages are weighted by counts/units, not averaged across SKU percentages.

## SQL and reproducibility
- `sql/metrics.sql`: OTIF, lead time, supplier unit fill and overdue orders
- `sql/inventory.sql`: customer fill, stockout exposure, lost demand
- `sql/supplier_drill.sql`, `sql/product_drill.sql`: granular rollups and signals
- `sql/monthly_trend.sql`: month-by-month weighted service measures
- `sql/data_quality.sql`: inventory, demand, PO quantity and receipt checks
- `python -m supplypulse.generate --output data/another.db`: generate a separate scenario database.
- `python -m supplypulse.generate --output data/another.db --replace`: deliberately overwrite that synthetic file.
- `python -m supplypulse.server --db data/another.db --open`: use new scenario.
- `python -m unittest discover -s tests -v`: run local test suite.
- `python -m supplypulse.export`: optional Excel export using the same queries.

The repository intentionally excludes generated binary data and Excel files. The local web entry point generates the default database on first run; the optional Excel exporter reproduces the workbook.

## Local architecture
Browser → localhost HTTP endpoints (/api/catalog, /api/dashboard) → bound SQLite queries → synthetic relational dataset. The dashboard is dependency-light HTML/CSS/JavaScript with accessible tables, SVG lines, supplier bars, responsive cards and CSV download. Excel workbook includes 10 sheets, source tables, charts, formatted metric summary and QA checks. The app is intended for local use only and binds 127.0.0.1.

## Scope and limitations
This is a synthetic business case (not a deployed enterprise system). Supplier behavior and demand are stipulated, not predicted. Simplified single-receipt orders do not model split receipts, backorder fulfillment, cost optimization, inventory carrying costs, or supplier governance. Browser visual checking on Windows remains to be completed by the project owner. Nothing depends on generative AI at runtime. Code and simulated data were created with AI-assisted development, with documented verification; the owner should review the project independently before describing personal implementation or testing contributions.

## Suggested demo
Start with all suppliers and compare OTIF with the generally high customer fill. Click Meridian Electronics, inspect its supplier scorecard and largest lost-unit SKU. Click Panel, narrow to an individual period, review the monthly service trend and ending stock. Export the filtered CSV and open the Excel workbook to reconcile.


## Verified demo evidence

The graphic below is generated from the measured synthetic demo results. It is not a screenshot or production deployment evidence.

![Measured synthetic demo results](docs/verification-evidence.png)

Rendered output from the actual generated Excel KPI Summary sheet:

![Excel KPI Summary render](docs/workbook-render.png)
