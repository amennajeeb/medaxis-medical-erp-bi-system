# MedAxis Medical Distribution: ERP to Power BI Executive Dashboard

An end-to-end BI project for a Dubai-based medical equipment and consumables distributor (UAE and GCC). Raw ERP exports are loaded into MySQL, cleaned through a **bronze → silver → gold** layer design, and served to a **7-page Power BI executive dashboard**. The project also includes a **12-month Python forecast** and a written **business findings report**.

> Data as of **30-Nov-2026**. Coverage: Jan-2025 to Nov-2026, with 2,000 quote/order lines, 150 import POs, 145 stock batches, 350 service tickets, 20 products and 19 customer accounts. The dataset is synthetic/demo data.

![Sales & Profit](docs/screenshots/01_sales_profit.png)

**Walkthrough video (76 s):** [video/MedAxis_PowerBI_Walkthrough.mp4](video/MedAxis_PowerBI_Walkthrough.mp4). It shows real slicer clicks on every page, with captions.

---

## The business problem

MedAxis sells ICU ventilators, monitors, anesthesia workstations and medical consumables to hospitals, clinics and GCC distributors. Management had ERP exports but no single view of:

- **Sales and profit** by channel, customer and product, and how sensitive margins are to shipping costs
- **Stock and expiry risk**: medical consumables expire, and expired stock is both a write-off and a compliance issue
- **Imports and cash**: supplier on-time delivery, landed cost and overdue customer payments
- **After-sales service**: whether field engineers meet repair time targets
- **What's coming next**: expected sales, how much stock is really needed, and where cash is locked up

## Architecture

```
 Excel ERP export (6 sheets)
        │  scripts/01_bronze_ingest.py        (pandas → MySQL, raw as-is)
        ▼
 medaxis_bronze   raw_sales, raw_inventory, raw_purchases, raw_service_sla, raw_products, raw_customers
        │  sql/02_silver_cleaning.sql         (dedupe 25 sales rows, fix dates, flag missing batch IDs,
        ▼                                      expiry buckets, data-quality audit log)
 medaxis_silver   clean_sales, clean_inventory, silver_data_quality_audit
        │  sql/03_gold_bi_views.sql           (star schema views for BI)
        ▼
 medaxis_gold     dim_products, dim_customers, fact_sales, fact_inventory_fefo,
                  fact_purchase_imports, fact_service_sla
        │  scripts/05_forecast.py             (seasonal forecast + backtest → forecast_* tables)
        ▼
 medaxis_gold     forecast_monthly, forecast_product_demand, forecast_accuracy
        │  Power BI import (MySQL connector)
        ▼
 Power BI (PBIP)  semantic model (TMDL) + 7-page report (PBIR)
```

**Tech stack:** MySQL 8 · Python (pandas, numpy, SQLAlchemy) · Power BI Desktop (PBIP / TMDL / PBIR) · DAX

## Dashboard pages

| # | Page | What it answers |
|---|---|---|
| 1 | **Sales & Profit** | Total sales, margin, tender win rate; monthly trend; sales by channel, category and top customers; a *Shipping Cost Change %* what-if |
| 2 | **Stock & Expiry** | Stock value, stock expiring within 90 days, batches below reorder point, batches missing a lot ID; expiry ageing |
| 3 | **Imports & Payments** | Landed cost by supplier/country, overdue invoices, payment status |
| 4 | **Service & Support** | On-time repair % vs the 85% target, by service center, request type and engineer |
| 5 | **Products** | Profit vs sales matrix, top sellers, repair-prone products, full scorecard with product icons |
| 6 | **Risks & Actions** | Overdue ageing, supplier on-time rate (worst first), repairs per 10 units sold, key findings panel |
| 7 | **Forecast** | Next 12 months of sales and repair requests with an 80% likely range; reorder plan vs forecast demand |

| | |
|---|---|
| ![Stock & Expiry](docs/screenshots/02_stock_expiry.png) | ![Imports & Payments](docs/screenshots/03_imports_payments.png) |
| ![Service & Support](docs/screenshots/04_service_support.png) | ![Products](docs/screenshots/05_products.png) |
| ![Risks & Actions](docs/screenshots/06_risks_actions.png) | ![Forecast](docs/screenshots/07_forecast.png) |

## Key findings

Full write-up with numbers and recommended actions: **[docs/MedAxis_Business_Findings.md](docs/MedAxis_Business_Findings.md)**

1. **AED 3.5M of overdue invoices are more than 180 days late** (AED 1.74M over a year). Estimated days sales outstanding is about 141 days.
2. **Stock covers about 432 days of sales.** The forecast shows **AED 4.1M of stock above 6 months of need**, so no reorders are needed for 3 months.
3. **59% of consumable stock is expired or expires within 90 days.**
4. **The original shipping-cost what-if overstated risk about 7x.** Freight is only 7.7% of landed cost, so a corrected freight-only measure was added.
5. **Only 55% of supplier POs arrive on time** (3M 22%, Nihon Kohden 25%).
6. **GCC exports are shrinking:** Qatar down 38% and Oman down 25% year on year, while the UAE grew 15%.
7. **Forecast:** about **AED 19.7M sales in the next 12 months (+6.6%)**, likely range AED 14.4M to 26.8M, peaking Jul to Aug 2027.

## Forecast method (and its honest accuracy)

`scripts/05_forecast.py` uses a deliberately simple, explainable model, because there are only 23 months of history:

**forecast = recent level × year-on-year growth × seasonal index**

- The seasonal index compares each calendar month with an average month, shrunk 50% toward average because each month has only two observations.
- The 80% range comes from the spread of past months around the fitted line, widening further ahead.
- **Backtest:** the model was fitted on Jan-2025 to May-2026 and scored on Jun to Nov 2026, which it hadn't seen. Monthly error was 23% for sales, 17% for units and 19% for repairs. Use it for totals, budgets and stock policy, not single-month targets.
- **Stock policy:** keep 4 to 6 months of cover. Below 4 months → order up to 6. Above 6 months → excess, reported in AED.

## Model design notes

- **Star schema:** `fact_sales`, `fact_inventory_fefo`, `fact_purchase_imports` and `fact_service_sla`, around `dim_products`, `dim_customers` and a calculated `Dim_Date`.
- **Measures live in a `_Measures` table**, with descriptions on every new measure.
- **Plain-English display names** are applied at the visual level, so the underlying column and measure names stay unchanged. Existing DAX was never broken by a rename.
- **Product icons** are original vector illustrations (no third-party photos), served as an SVG image measure (`Product Photo`).

## Project structure

```
data/      MedAxis_Medical_Ops_Dataset.xlsx         raw ERP export
sql/       02_silver_cleaning.sql, 03_gold_bi_views.sql
scripts/   db_config.py                             MySQL connection from .env / environment variables
           01_bronze_ingest.py                      Excel → medaxis_bronze
           04_business_findings.py                  prints every figure in the findings report
           05_forecast.py                           forecast + backtest → medaxis_gold.forecast_*
assets/    theme, page backgrounds (src/svg = background SVGs), products/ = icon SVGs
powerbi/   MedAxis_Executive_BI.pbip                open this in Power BI Desktop
docs/      MedAxis_Business_Findings.md, screenshots/
video/     MedAxis_PowerBI_Walkthrough.mp4           76-second captioned walkthrough
```

## How to run it

**Prerequisites:** MySQL 8, Python 3.10+, and Power BI Desktop (recent version, with PBIP/TMDL support).

**Database connection:** copy `.env.example` to `.env` and fill in your MySQL host, user and password. The Python scripts read it through `scripts/db_config.py`. No credentials are stored in the code, and `.env` is git-ignored. The Power BI model connects to `localhost:3306`. If your server is somewhere else, change it in Power Query (Transform data → Data source settings).

```bash
pip install -r requirements.txt
cp .env.example .env        # then edit .env with your MySQL password

# 0. Create the three layer databases (once)
mysql -u <user> -p -e "CREATE DATABASE IF NOT EXISTS medaxis_bronze; CREATE DATABASE IF NOT EXISTS medaxis_silver; CREATE DATABASE IF NOT EXISTS medaxis_gold;"

# 1. Bronze: load the Excel export into MySQL (creates medaxis_bronze tables)
python scripts/01_bronze_ingest.py

# 2. Silver and gold: clean the data and build the BI views
mysql -u <user> -p < sql/02_silver_cleaning.sql
mysql -u <user> -p < sql/03_gold_bi_views.sql

# 3. Forecast: writes medaxis_gold.forecast_* tables
python scripts/05_forecast.py

# 4. (optional) Reprint every number in the findings report
python scripts/04_business_findings.py
```

Then open `powerbi/MedAxis_Executive_BI.pbip` in Power BI Desktop and click **Refresh**.

## Limitations

- The data is synthetic. Margins and price realisation are unusually uniform, so validate findings against live ERP data before acting on them.
- The customer master has duplicate IDs (75 IDs for 19 real customers). This is documented in the findings report.
- The forecast relies on only two seasonal cycles, so treat it as a planning guide and rerun it as new months arrive.

## License

[MIT](LICENSE). The dataset is synthetic and was created for this portfolio project .
