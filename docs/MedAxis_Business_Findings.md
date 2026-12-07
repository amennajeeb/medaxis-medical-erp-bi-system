# MedAxis Medical Distribution: Business Findings

**Data as of 30-Nov-2026** · Source: MedAxis ERP gold layer (`medaxis_gold`), the same data the Power BI model reads.
Coverage: Jan-2025 to Nov-2026 · 2,000 quote/order lines · 150 import POs · 145 stock batches · 350 service tickets · 20 products · 19 customer accounts.
Every number below is reproducible with `python scripts/04_business_findings.py`.

---

## Executive summary: the 10 findings that matter most

| # | Finding | Why it matters | Recommended action |
|---|---|---|---|
| 1 | **AED 3.5M of overdue invoices are more than 180 days late**, and AED 1.74M is over a year late (81 invoices). That's 64% of all overdue money. | Old debt rarely gets collected in full. Overdue is 16.2% of everything ever billed, and estimated days sales outstanding (DSO) is **about 141 days**. | Escalate the >365-day book to legal/collections now, set up provisions, and put credit holds on repeat offenders. |
| 2 | **Stock covers about 432 days of sales** (inventory turns 0.8x a year). AED 16.9M is tied up in stock against about AED 20M of annual sales. | A typical distributor runs 60 to 120 days. Roughly AED 10M+ of working capital is locked in excess stock. | Cut reorder quantities for slow movers (gel pads 577 days of cover, ICU ventilators 389 days) and stop non-critical purchase orders. |
| 3 | **59% of consumable stock (AED 1.36M) is expired or expires within 90 days.** AED 51K has already expired (3 batches). | Expired medical stock is a write-off and a compliance risk (MOHAP/DHA). | Run promotions or transfers on the 0 to 90 day batches now, and enforce first-expiry-first-out (FEFO) picking. |
| 4 | **The "Shipping Cost Change %" simulator overstates the risk by about 7x.** It applies the % to *all* landed cost, but freight is only **7.7%** of landed cost. | A +25% shipping rise really costs about **AED 0.5M (margin 22.8% → 21.3%)**, not AED 6.5M (→ 3.5%). Management could overreact. | Use the new freight-only measure (added to the model; see the dashboard section). |
| 5 | **Only 54.7% of supplier POs arrive on time.** 3M (22%), Nihon Kohden (25%), Philips and Intersurgical (38%) are the worst. Late POs average 5.9 days late. | This drives safety stock up (finding 2) and puts hospital delivery promises at risk. | Add on-time-delivery penalties to supplier contracts, hold dual-source options for 3M and Philips SKUs, and use realistic lead times in planning. |
| 6 | **GCC export is shrinking fast:** Qatar −38%, Oman −25% (Jan to Nov, year on year), while the UAE grew +15%. GCC also has the lowest on-time-in-full delivery (OTIF: 84.7%). | GCC is 12% of revenue, and both distributors are declining. | Run an account review with Doha MedSupply and Muscat HealthCare, and fix GCC delivery reliability first. |
| 7 | **Revenue is concentrated:** 12 accounts make up 80% of revenue, and the top 10 make up 73%. | Losing one top hospital costs 7 to 9% of sales. | Run key-account plans for the top 10, and build a pipeline in clinics and homecare. |
| 8 | **Government tenders have the lowest win rate (70.3%)**, against 82.6% for Direct B2B. Lost quotes total **AED 15.4M** (31% of decided pipeline). AED 6.0M is still pending. | Each +5 points of tender win rate is worth roughly AED 0.6 to 0.7M. | Run lost-tender reviews (price vs spec vs compliance), and chase the AED 6.0M pending pipeline. |
| 9 | **AED 997K of stock has no batch/lot ID** (8 batches, including a AED 627K Anesthesia Workstation at Jebel Ali). | No traceability means no recall capability for medical devices, which is an audit failure risk. | Physically count and relabel these batches this month, and block goods receipt without a lot ID. |
| 10 | **Engineer Eng. Bilal Siddiqui meets on-time service 75% of the time** (70% in Abu Dhabi) against a team average of 87%. A further 35 jobs were completed with less than 10% of the time limit left. | One engineer accounts for 17 of the 47 late jobs. | Coaching or rebalancing for Bilal, and an early-warning alert at 80% of the time limit. |

---

## 1. Sales and growth

- **Won revenue AED 33.9M**, gross profit AED 7.7M, **profit margin 22.8%**. 1,493 won lines, average deal AED 22.7K.
- **Like-for-like growth +8.4%** (Jan to Nov 2026: AED 16.75M vs 2025: AED 15.45M).
- **Strong seasonality:** Q3 brings 31.9% of revenue (July and August peak at AED 2.0 to 2.4M). Q4 brings only 18.8%, and **November is the weakest month in both years** (AED 0.79M / 0.86M).
  *Action:* plan stock and campaigns for the July/August peak, and push tender submissions before Q4 budget freezes.
- **Channel mix:** Direct B2B 33%, Govt Tender 28%, Private Tender 24%, GCC Export 12%, B2C Homecare 2% (average deal only AED 3K).
- **Margins are flat at 22 to 26% in every channel, segment and product.** That points to cost-plus pricing with no premium for service-heavy or small-deal channels.
  *Action:* test value-based pricing on homecare and clinic channels (small deals, high service cost).
- **Price realisation:** net sales average **56.5% of list price** in every channel. Either list prices in the master data aren't maintained, or a blanket discount is applied. *Action:* refresh the price list and approve discounts by level.

## 2. Customers

- 19 active accounts. **Top 1 = 8.9%, top 5 = 39.9%, top 10 = 73.4%** of revenue; 12 accounts reach 80%.
- **Fastest growing (Jan to Nov year on year):** Emirates Pulmonology Center +151%, Mediclinic City Hospital +100%, Cleveland Clinic Abu Dhabi +95%, Dubai Hospital (DHA) +41%.
- **Declining:** Prime Medical Center Deira −47%, Doha MedSupply −38%, Al Zahra Sleep & Respiratory −35%, Rashid Hospital (DHA) −33%, NMC Al Nahda −25%, Muscat HealthCare −25%.
  *Action:* churn-risk calls with the declining six; they account for AED 6.5M of 2025 revenue.
- **Data quality:** the customer master has **75 customer IDs for only 19 real customers** (one homecare name appears under about 15 IDs). The gold `dim_customers` view also reads straight from bronze, skipping the silver cleaning step.
  *Action:* deduplicate the customer master (one ID per legal entity/TRN) and point the gold view to silver.

## 3. Products

- **3 products = 56.6% of revenue:** Anesthesia Workstation A70 (26%), ICU Ventilator Pro V800 (17%), Portable Ultrasound U60 (14%).
- Equipment is 84% of revenue and consumables 16%. Consumables have slightly better margin (24% vs 23%) and drive repeat orders.
  *Action:* attach consumable bundles to every equipment sale (for example, ventilator → breathing circuits and HEPA filters).
- **Division mix:** Surgical 39%, Critical Care 22%, Diagnostics 16%, Consumables 16%, Respiratory 4%, Emergency 3%.

## 4. Profit sensitivity to shipping costs

| Scenario | Current simulator (whole landed cost) | Freight-only (correct) |
|---|---|---|
| +10% | margin 15.1% (−AED 2.6M) | margin 22.2% (−AED 0.20M) |
| +25% | margin 3.5% (−AED 6.5M) | margin 21.3% (−AED 0.50M) |

- Landed cost is made up of product cost 87.9%, freight 7.7% and customs 4.4%.
- Breakeven: landed cost would have to rise **29.5%** for margin to reach zero. That's a product-price shock, not a freight shock.

## 5. Cash and collections

- Billing status: **Paid AED 26.9M · Pending AED 1.6M · Overdue AED 5.5M (217 invoices)**.
- **Overdue ageing:** 1 to 30 days AED 0.48M · 31 to 60 days AED 0.53M · 61 to 90 days AED 0.04M · 91 to 180 days AED 0.95M · 181 to 365 days AED 1.79M · **over 1 year AED 1.74M**.
- **Largest overdue accounts:** Burjeel AED 521K, SEHA Sheikh Khalifa AED 489K, Cleveland Clinic AED 460K, Zulekha AED 453K, Mediclinic AED 434K.
- **Shorter credit terms default more often:** 0-day terms 18.5% overdue, 30 days 15.4%, 60 days 14.7%, 90 days 11.4%. Cash and homecare customers need prepayment or card-on-file.
- Estimated **DSO ≈ 141 days** (open receivables divided by the last 12 months of billing).

## 6. Delivery (on time, in full)

- On-time-in-full (OTIF) **87.7%** overall. Worst for GCC Export (84.7%), Qatar (84.3%), Diagnostics (86.2%) and Consumables (86.7%). Best for Emergency products (96.6%).

## 7. Imports and suppliers

- AED 16.2M landed across 150 POs. **Germany is 59% of import spend, and one supplier (Drager) is 49%.** That's a single-supplier dependency.
- **Supplier on-time rate 54.7%**, average delay 2.2 days, and 5.9 days when a PO is late. By country: Japan 25%, Netherlands and UK 38%, Germany 60%, Australia 64%.
- Best suppliers: Ethicon 71%, Masimo 70%, GE HealthCare 67%.

## 8. Inventory

- **AED 16.9M stock, turns 0.8x, about 432 days on hand.** Value is spread evenly across Jebel Ali (AED 6.0M), Mussafah (AED 5.8M) and Sharjah Airport (AED 5.1M).
- **Overstock (days of cover based on the last 6 months of sales):** gel pads 577, ICU Ventilator 389, Syringe Pump 364, Sutures 359, Auto-CPAP 344, OT Light 323.
- **The "Low Stock Items = 18" KPI is misleading.** It flags a *single batch* below the reorder point. At network level every SKU is well above its reorder point (for example, ICU Ventilator 47 units vs a reorder point of 3).
  *Action:* redefine the KPI at SKU and network level. *Done:* the dashboard card is now labelled "Batches Below Reorder Point".
- Expired now: CPAP Full Face Mask (AED 31K, Sharjah) and Ultrasound Gel (AED 20K, Mussafah).

## 9. Service and equipment reliability

- 350 tickets; **86.6% done on time** (target 85%), average 23.4 hours. 47 late jobs ran over by 13.3 hours on average.
- By service center: Sharjah 90%, Abu Dhabi 85%, Dubai 85%. By request type: Calibration & QA is the weakest (84%).
- **Reliability (tickets per 10 units sold):** Patient Monitor M12 **4.2** (fleet average about 2.5), Anesthesia Workstation 3.1, OT Light 2.7, ECG 2.7. Portable Ultrasound has the most emergency breakdowns (14).
  *Action:* raise a quality claim with Philips on the M12, and use preventive maintenance contracts on the A70 installed base.
- Heaviest service users: Zulekha (33 tickets), NMC Al Nahda (31), Emirates Pulmonology (30). These accounts are candidates for paid annual maintenance contracts (AMCs).

## 10. Cross-functional risk accounts

Accounts that combine high overdue money, many service tickets and below-average delivery: **Burjeel Medical City** (AED 521K overdue, 26 tickets, 81% on-time service), **Zulekha Hospital** (AED 453K overdue, 33 tickets, 81% OTIF) and **Dubai Hospital (DHA)** (23% of billing overdue, 28 tickets). Before extending credit, review these together across Sales, Finance and Service.

## 11. 12-month forecast (Dec-2026 to Nov-2027)

Produced by `python scripts/05_forecast.py`, stored in `medaxis_gold.forecast_*`, and shown on the dashboard's **Forecast** page.

| Metric | Last 12 months (actual) | Next 12 months (forecast) | Likely range (80%) | Peak |
|---|---|---|---|---|
| Won sales | AED 18.4M | **AED 19.7M (+6.6%)** | AED 14.4M to 26.8M | Aug-2027 (Jul to Aug season) |
| Units sold | 6,656 | 7,091 (+6.5%) | 5,732 to 8,774 | Oct-2027 |
| Repair requests | 174 | 163 (−6.5%) | 123 to 216 | Jan-2027 |

- **Reorder plan:** at forecast demand **no product needs reordering in the next 3 months**. Every SKU holds at least 4.5 months of cover.
- **Excess stock:** **AED 4.1M of stock is above 6 months of forecast need.** Biggest items: ICU Ventilator V800 AED 1.56M, Portable Ultrasound U60 AED 0.78M, Patient Monitor M12 AED 0.52M, Defibrillator Gel Pads AED 0.27M, Electrocautery ESU-300 AED 0.25M, OT Light AED 0.25M.
  *Action:* pause purchase orders for these SKUs until cover falls below 6 months. This releases cash without risking stock-outs, and it backs up finding 2 from the demand side.
- **Accuracy check (backtest):** the method was fitted on Jan-2025 to May-2026 and asked to forecast Jun to Nov 2026, which it had not seen.
  - Average monthly error was 23% for sales, 17% for units and 19% for repairs.
  - It under-forecast sales by 23% because Jul and Aug 2026 were unusually large months.
  - A plain "same month last year" guess did slightly better on monthly sales (18%).
  - *Use the forecast for totals and ranges (budget, stock policy, staffing), not for single-month targets.* Accuracy will improve as more months of history arrive.
- **Method:** seasonal pattern (each calendar month vs an average month, shrunk 50% toward average because there are only two years) × recent level (last 12 months, de-seasonalised) × year-on-year growth (capped at ±10%). Stock policy: hold 4 to 6 months of cover; below 4 → order up to 6; above 6 → excess.

---

### Method notes
- Revenue is won quotes only (`Quote_Status = "Won"`), using `Net_Sales_AED`.
- Year-on-year comparisons use January to November for both years, because December 2026 isn't in the data yet.
- Ageing and days of cover use 30-Nov-2026, the snapshot date from the silver layer.
- The data appears to be a synthetic/demo dataset (perfectly uniform price realisation and margins). Findings show what the dashboard can surface; validate them against live ERP data before acting.
