"""Business findings analysis over the medaxis_gold views (same data the Power BI model reads).
Run:  python scripts/04_business_findings.py   -> prints every figure used in docs/MedAxis_Business_Findings.md
Snapshot date matches the silver layer: 2026-11-30.
"""
import pandas as pd
from db_config import get_engine

pd.set_option("display.width", 200, "display.max_columns", 30, "display.float_format", lambda v: f"{v:,.2f}")
SNAP = pd.Timestamp("2026-11-30")
e = get_engine("medaxis_gold")
q = lambda t: pd.read_sql(f"select * from {t}", e)
sales, cust, prod = q("fact_sales"), q("dim_customers"), q("dim_products")
inv, imp, srv = q("fact_inventory_fefo"), q("fact_purchase_imports"), q("fact_service_sla")
for df, cols in [(sales, ["Order_Date", "Due_Date"]), (imp, ["PO_Date"]), (srv, ["Opened_Date"]), (inv, ["Expiry_Date", "Received_Date"])]:
    for c in cols:
        df[c] = pd.to_datetime(df[c])

s = sales.merge(cust, on="Customer_ID", how="left").merge(prod[["SKU_ID", "Product_Name", "Division", "Brand", "Is_Consumable", "List_Price_AED"]], on="SKU_ID", how="left")
won = s[s.Quote_Status == "Won"].copy()
won["Year"], won["Month"] = won.Order_Date.dt.year, won.Order_Date.dt.month
H = lambda t: print(f"\n{'=' * 8} {t} {'=' * 8}")

H("1. SALES SIZE & GROWTH")
rev, cogs = won.Net_Sales_AED.sum(), won.Landed_COGS_AED.sum()
print(f"Won revenue {rev:,.0f} | GP {rev - cogs:,.0f} | GM {(rev - cogs) / rev:.2%} | won lines {len(won)} | avg deal {won.Net_Sales_AED.mean():,.0f}")
print("Quote status mix:\n", s.Quote_Status.value_counts().to_string())
lost = s[s.Quote_Status == "Lost"].Net_Sales_AED.sum()
print(f"Lost quote value {lost:,.0f}  ({lost / (lost + rev):.1%} of decided pipeline)")
ytd = won[won.Month <= 11].groupby("Year").Net_Sales_AED.sum()
print("Jan-Nov revenue by year:\n", ytd.to_string(), f"\nYoY (Jan-Nov) {ytd.pct_change().iloc[-1]:.1%}" if len(ytd) > 1 else "")
m = won.groupby(won.Order_Date.dt.to_period("M")).Net_Sales_AED.sum()
print("Best months:\n", m.nlargest(3).to_string(), "\nWeakest months:\n", m.nsmallest(3).to_string())
print("Month-of-year avg revenue:\n", won.groupby(["Year", "Month"]).Net_Sales_AED.sum().groupby("Month").mean().round(0).to_string())
q4 = won.groupby(won.Order_Date.dt.quarter).Net_Sales_AED.sum()
print("Revenue by quarter (both years):\n", (q4 / q4.sum()).map("{:.1%}".format).to_string())

H("2. CHANNEL / SEGMENT / GEOGRAPHY")
def mix(g):
    t = won.groupby(g).agg(Revenue=("Net_Sales_AED", "sum"), COGS=("Landed_COGS_AED", "sum"), Lines=("Order_Reference", "count"))
    t["GM%"] = (t.Revenue - t.COGS) / t.Revenue
    t["Share"] = t.Revenue / t.Revenue.sum()
    t["AvgDeal"] = t.Revenue / t.Lines
    return t.drop(columns="COGS").sort_values("Revenue", ascending=False)
for g in ["Channel", "Segment", "Country", "City"]:
    print(mix(g).to_string())
dec = s[s.Quote_Status.isin(["Won", "Lost"])]
wr = dec.groupby("Channel").Quote_Status.apply(lambda x: (x == "Won").mean())
print("Win rate by channel (decided quotes):\n", wr.map("{:.1%}".format).to_string())
print("Win rate by segment:\n", dec.groupby("Segment").Quote_Status.apply(lambda x: (x == "Won").mean()).map("{:.1%}".format).to_string())
print("Open/pending quote value by channel:\n", s[~s.Quote_Status.isin(["Won", "Lost"])].groupby(["Quote_Status"]).Net_Sales_AED.agg(["count", "sum"]).to_string())

H("3. CUSTOMER CONCENTRATION")
c = won.groupby(["Customer_Name", "Segment"]).Net_Sales_AED.sum().sort_values(ascending=False)
print(f"Customers buying {len(c)} of {len(cust)} | top1 {c.iloc[0] / rev:.1%} | top5 {c.iloc[:5].sum() / rev:.1%} | top10 {c.iloc[:10].sum() / rev:.1%} | top20 {c.iloc[:20].sum() / rev:.1%}")
cum = c.cumsum() / rev
print(f"Customers needed for 80% of revenue: {(cum < 0.8).sum() + 1}")
print("Top 10:\n", c.head(10).to_string())
inactive = set(cust.Customer_Name) - set(won.Customer_Name)
print("Customers with no won sale:", len(inactive), sorted(inactive)[:15])
last = won.groupby("Customer_Name").Order_Date.max()
dorm = last[last < SNAP - pd.Timedelta(days=180)].sort_values()
print(f"Dormant >180 days (lapsed buyers): {len(dorm)}\n", dorm.head(12).to_string())
c25 = won[(won.Year == 2025) & (won.Month <= 11)].groupby("Customer_Name").Net_Sales_AED.sum()
c26 = won[(won.Year == 2026)].groupby("Customer_Name").Net_Sales_AED.sum()
yo = pd.concat([c25, c26], axis=1, keys=["2025", "2026"]).fillna(0)
yo["chg"] = yo["2026"] - yo["2025"]
print("Biggest decliners Jan-Nov 2025 -> Jan-Nov 2026:\n", yo.nsmallest(5, "chg").round(0).to_string(), "\nBiggest growers:\n", yo.nlargest(5, "chg").round(0).to_string())

H("4. PRODUCT ECONOMICS")
p = won.groupby(["Product_Name", "Division", "Is_Consumable"]).agg(Revenue=("Net_Sales_AED", "sum"), COGS=("Landed_COGS_AED", "sum"), Units=("Qty", "sum")).sort_values("Revenue", ascending=False)
p["GM%"] = (p.Revenue - p.COGS) / p.Revenue
p["Share"] = p.Revenue / rev
print(p.drop(columns="COGS").to_string())
print(f"Top 3 products share {p.Share.iloc[:3].sum():.1%}")
won["Realised_vs_List"] = won.Net_Sales_AED / (won.Qty * won.List_Price_AED)
print("Average realised price vs list (discount depth) by channel:\n", won.groupby("Channel").Realised_vs_List.mean().map("{:.1%}".format).to_string())
print("by product (lowest 5):\n", won.groupby("Product_Name").Realised_vs_List.mean().nsmallest(5).map("{:.1%}".format).to_string())
print("Division mix:\n", mix("Division").to_string())
print("Consumables vs equipment:\n", mix("Is_Consumable").to_string())

H("5. SHIPPING-COST SENSITIVITY (Freight Shock)")
for shock in [0.05, 0.10, 0.15, 0.20, 0.25]:
    gm = (rev - cogs * (1 + shock)) / rev
    print(f"COGS +{shock:.0%}: GM {gm:.2%}  (profit lost {cogs * shock:,.0f})")
print(f"Break-even COGS increase (GM -> 0): {rev / cogs - 1:.1%}")
fr_share = imp.Freight_Cost_AED.sum() / imp.Total_Landed_Cost_AED.sum()
print(f"Freight is {fr_share:.1%} of landed cost -> a 25% freight-only rise lifts landed cost by {fr_share * 0.25:.2%}")

H("6. RECEIVABLES / CASH")
print("Payment status (won):\n", won.groupby("Payment_Status").Gross_Invoice_AED.agg(["count", "sum"]).to_string())
od = won[won.Payment_Status == "Overdue"].copy()
od["DaysPastDue"] = (SNAP - od.Due_Date).dt.days
bins = pd.cut(od.DaysPastDue, [-9999, 0, 30, 60, 90, 180, 365, 9999], labels=["not yet due", "1-30", "31-60", "61-90", "91-180", "181-365", ">365"])
print("Overdue ageing (days past due at 30-Nov-26):\n", od.groupby(bins, observed=False).Gross_Invoice_AED.agg(["count", "sum"]).to_string())
print(f"Overdue = {od.Gross_Invoice_AED.sum() / won.Gross_Invoice_AED.sum():.1%} of all won invoicing")
print("Overdue by segment (and % of segment billing):\n", (won.groupby("Segment").apply(lambda g: pd.Series({"Overdue": g[g.Payment_Status == "Overdue"].Gross_Invoice_AED.sum(), "Rate": g[g.Payment_Status == "Overdue"].Gross_Invoice_AED.sum() / g.Gross_Invoice_AED.sum()}), include_groups=False)).sort_values("Overdue", ascending=False).to_string())
print("Top overdue customers:\n", od.groupby(["Customer_Name", "Credit_Terms_Days"]).Gross_Invoice_AED.sum().nlargest(10).to_string())
print("Overdue rate by credit terms:\n", won.groupby("Credit_Terms_Days").apply(lambda g: (g.Payment_Status == "Overdue").mean(), include_groups=False).map("{:.1%}".format).to_string())
last12 = won[won.Order_Date > SNAP - pd.Timedelta(days=365)].Gross_Invoice_AED.sum()
open_ar = won[won.Payment_Status != "Paid"].Gross_Invoice_AED.sum()
print(f"Open AR {open_ar:,.0f} | approx DSO {open_ar / last12 * 365:,.0f} days (open AR / last-12m billing x 365)")

H("7. DELIVERY (OTIF)")
print(f"OTIF overall {(won.OTIF_Met == 'Yes').mean():.1%}")
for g in ["Channel", "Segment", "Division", "Country"]:
    print(f"OTIF by {g}:\n", won.groupby(g).OTIF_Met.apply(lambda x: (x == "Yes").mean()).sort_values().map("{:.1%}".format).to_string())

H("8. IMPORTS & SUPPLIERS")
tl = imp.Total_Landed_Cost_AED.sum()
print(f"POs {len(imp)} | landed {tl:,.0f} | FOB {imp.FOB_Value_AED.sum() / tl:.1%} freight {imp.Freight_Cost_AED.sum() / tl:.1%} customs {imp.Customs_Clearing_AED.sum() / tl:.1%}")
o = imp.groupby("Origin_Country").agg(Landed=("Total_Landed_Cost_AED", "sum"), FOB=("FOB_Value_AED", "sum"), Freight=("Freight_Cost_AED", "sum"), POs=("PO_Number", "count"), Var=("Lead_Time_Variance_Days", "mean"), OnTime=("Supplier_On_Time", lambda x: (x == "Yes").mean()))
o["Share"], o["Freight%FOB"] = o.Landed / tl, o.Freight / o.FOB
print(o.sort_values("Landed", ascending=False).to_string())
sp = imp.groupby("Supplier_Brand").agg(Landed=("Total_Landed_Cost_AED", "sum"), POs=("PO_Number", "count"), AvgVar=("Lead_Time_Variance_Days", "mean"), MaxVar=("Lead_Time_Variance_Days", "max"), OnTime=("Supplier_On_Time", lambda x: (x == "Yes").mean()), Contract=("Contracted_Lead_Time_Days", "mean"))
print(sp.sort_values("OnTime").to_string())
print(f"Supplier on-time overall {(imp.Supplier_On_Time == 'Yes').mean():.1%} | avg delay {imp.Lead_Time_Variance_Days.mean():.1f} d | late POs avg delay {imp[imp.Lead_Time_Variance_Days > 0].Lead_Time_Variance_Days.mean():.1f} d")
print("Import spend by month:\n", imp.groupby(imp.PO_Date.dt.to_period("Q")).Total_Landed_Cost_AED.sum().round(0).to_string())

H("9. INVENTORY")
sv = inv.Stock_Value_AED.sum()
print(f"Stock value {sv:,.0f} | batches {len(inv)} | SKUs {inv.SKU_ID.nunique()}")
print("By bucket:\n", inv.groupby("Expiry_Bucket").Stock_Value_AED.agg(["count", "sum"]).to_string())
exp = inv[inv.Expiry_Bucket == "Expired"]
print(f"Already expired (write-off risk): {exp.Stock_Value_AED.sum():,.0f} across {len(exp)} batches:\n", exp[["Batch_Lot_ID", "Product_Name", "Warehouse", "Expiry_Date", "Stock_Value_AED"]].to_string())
cons = inv[inv.Is_Consumable == "Yes"]
r90 = cons[cons.Expiry_Bucket.isin(["Expired", "0-30 Days", "31-60 Days", "61-90 Days"])].Stock_Value_AED.sum()
print(f"Consumable stock {cons.Stock_Value_AED.sum():,.0f}; expired or <90d {r90:,.0f} = {r90 / cons.Stock_Value_AED.sum():.1%} of consumable stock")
low = inv.groupby(["SKU_ID", "Product_Name"]).agg(Stock=("Closing_Stock", "sum"), ROP=("Reorder_Point", "max"))
print("Below reorder point at a batch level:", inv[inv.Closing_Stock < inv.Reorder_Point].SKU_ID.nunique(), "SKUs")
print("Network-level stock vs reorder point:\n", low.assign(Gap=low.Stock - low.ROP).sort_values("Gap").head(10).to_string())
print("Missing batch IDs:\n", inv[inv.Batch_Lot_ID == "UNASSIGNED-AUDIT"][["Product_Name", "Warehouse", "Stock_Value_AED"]].to_string())
# days of cover = stock units / avg daily units sold (last 6 months)
recent = won[won.Order_Date > SNAP - pd.Timedelta(days=182)].groupby("SKU_ID").Qty.sum() / 182
cover = inv.groupby(["SKU_ID", "Product_Name"]).agg(Units=("Closing_Stock", "sum"), Value=("Stock_Value_AED", "sum")).reset_index()
cover["DailySales"] = cover.SKU_ID.map(recent).fillna(0)
cover["DaysCover"] = cover.Units / cover.DailySales.replace(0, float("nan"))
print("Days of stock cover (stock / last-6m daily sales):\n", cover.sort_values("DaysCover", ascending=False)[["Product_Name", "Units", "Value", "DaysCover"]].round(0).to_string())
print("By warehouse:\n", inv.groupby("Warehouse").agg(Value=("Stock_Value_AED", "sum"), Batches=("Batch_Lot_ID", "count")).to_string())
turns = won[won.Order_Date > SNAP - pd.Timedelta(days=365)].Landed_COGS_AED.sum() / sv
print(f"Inventory turns (last-12m COGS / stock value) {turns:.1f}x  = {365 / turns:,.0f} days on hand")

H("10. SERVICE & RELIABILITY")
print(f"Tickets {len(srv)} | SLA met {(srv.SLA_Met == 'Yes').mean():.1%} | avg hrs {srv.Actual_Resolution_Hours.mean():.1f} | median {srv.Actual_Resolution_Hours.median():.1f}")
srv["Ratio"] = srv.Actual_Resolution_Hours / srv.SLA_Target_Hours
for g in ["Service_Hub", "Ticket_Type", "Assigned_Engineer"]:
    t = srv.groupby(g).agg(Tickets=("Ticket_ID", "count"), SLA=("SLA_Met", lambda x: (x == "Yes").mean()), AvgHrs=("Actual_Resolution_Hours", "mean"), Target=("SLA_Target_Hours", "mean"), P90=("Actual_Resolution_Hours", lambda x: x.quantile(0.9)))
    print(t.sort_values("SLA").to_string())
breach = srv[srv.SLA_Met == "No"]
print(f"Breaches {len(breach)} | avg overrun {(breach.Actual_Resolution_Hours - breach.SLA_Target_Hours).mean():.1f} h | near-misses (met but >90% of target): {((srv.SLA_Met == 'Yes') & (srv.Ratio > 0.9)).sum()}")
print("Engineer x hub SLA:\n", srv.pivot_table(index="Assigned_Engineer", columns="Service_Hub", values="SLA_Met", aggfunc=lambda x: f"{(x == 'Yes').mean():.0%} ({len(x)})").to_string())
sp2 = srv.merge(prod[["SKU_ID", "Product_Name", "Division"]], on="SKU_ID")
units = won.groupby("SKU_ID").Qty.sum()
rel = sp2.groupby(["SKU_ID", "Product_Name"]).agg(Tickets=("Ticket_ID", "count"), Breakdowns=("Ticket_Type", lambda x: (x == "Emergency Breakdown").sum())).reset_index()
rel["UnitsSold"] = rel.SKU_ID.map(units)
rel["TicketsPer10Units"] = rel.Tickets / rel.UnitsSold * 10
print("Reliability (tickets per 10 units sold):\n", rel.sort_values("TicketsPer10Units", ascending=False).round(2).to_string())
cs = sp2.merge(cust[["Customer_ID", "Customer_Name", "Segment"]], on="Customer_ID").groupby(["Customer_Name", "Segment"]).Ticket_ID.count().nlargest(8)
print("Customers raising most tickets:\n", cs.to_string())
print("Ticket trend by quarter:\n", srv.groupby(srv.Opened_Date.dt.to_period("Q")).agg(Tickets=("Ticket_ID", "count"), SLA=("SLA_Met", lambda x: (x == "Yes").mean())).to_string())

H("11. CROSS-FUNCTIONAL RISK")
custrisk = won.groupby("Customer_Name").agg(Revenue=("Net_Sales_AED", "sum"), Overdue=("Gross_Invoice_AED", lambda x: x[won.loc[x.index, "Payment_Status"] == "Overdue"].sum()), OTIF=("OTIF_Met", lambda x: (x == "Yes").mean()))
tick = sp2.merge(cust[["Customer_ID", "Customer_Name"]], on="Customer_ID").groupby("Customer_Name").agg(Tickets=("Ticket_ID", "count"), SLA=("SLA_Met", lambda x: (x == "Yes").mean()))
cr = custrisk.join(tick, how="left").fillna({"Tickets": 0})
cr["Overdue%"] = cr.Overdue / cr.Revenue
print("Top accounts with overdue + service exposure:\n", cr.sort_values("Overdue", ascending=False).head(10).round(2).to_string())
print("Importing vs selling: SKUs imported but stock below reorder:", sorted(set(imp.SKU_ID) & set(inv[inv.Closing_Stock < inv.Reorder_Point].SKU_ID)))
