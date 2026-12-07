"""
MedAxis 12-month forecast  ->  medaxis_gold.forecast_* tables (read by Power BI).

Method (deliberately simple and explainable; only 23 months of history):
  forecast(month) = base level x growth x seasonal index
  * base level      : average of the last 12 months after removing seasonality
  * growth          : like-for-like year-on-year growth (Jan-Nov 2026 vs Jan-Nov 2025), capped at +/-10% a year
  * seasonal index  : how each calendar month compares with an average month, shrunk 50% toward 1
                      because each month has only two observations
  * 80% range       : spread of past months around the fitted line, widening with distance ahead
Accuracy check (backtest): the same method is fitted on Jan-2025..May-2026 and asked to
forecast Jun..Nov-2026, which it has not seen; results go to forecast_accuracy.

Run:  python scripts/05_forecast.py
"""
import math

import numpy as np
import pandas as pd
from sqlalchemy import text
from db_config import get_engine

SNAPSHOT = pd.Timestamp("2026-11-30")
HORIZON = 12
SHRINK = 0.5
GROWTH_CAP = 0.10
Z80 = 1.2816

engine = get_engine("medaxis_gold")


def monthly_series():
    with engine.connect() as cn:
        sales = pd.read_sql(text(
            "SELECT DATE_FORMAT(Order_Date,'%Y-%m-01') AS m, SUM(Net_Sales_AED) AS sales, SUM(Qty) AS units "
            "FROM fact_sales WHERE Quote_Status='Won' GROUP BY 1"), cn)
        tickets = pd.read_sql(text(
            "SELECT DATE_FORMAT(Opened_Date,'%Y-%m-01') AS m, COUNT(*) AS tickets FROM fact_service_sla GROUP BY 1"), cn)
    df = sales.merge(tickets, on="m", how="outer").fillna(0)
    df["m"] = pd.to_datetime(df["m"])
    df = df.set_index("m").sort_index().astype(float)
    full = pd.date_range(df.index.min(), SNAPSHOT.replace(day=1), freq="MS")
    return df.reindex(full, fill_value=0.0)


def seasonal_index(y):
    raw = y.groupby(y.index.month).mean() / y.mean()
    idx = 1 + SHRINK * (raw - 1)
    idx = idx.reindex(range(1, 13)).fillna(1.0)
    return idx / idx.mean()


def yoy_growth(y):
    last = y.index.max()
    cur = y[(y.index.year == last.year) & (y.index.month <= last.month)].sum()
    prev = y[(y.index.year == last.year - 1) & (y.index.month <= last.month)].sum()
    g = cur / prev - 1 if prev else 0.0
    return float(np.clip(g, -GROWTH_CAP, GROWTH_CAP))


def fit_forecast(y, horizon=HORIZON):
    s = seasonal_index(y)
    g = yoy_growth(y)
    deseason = y / s.loc[y.index.month].values
    level = deseason.iloc[-12:].mean()          # centred 5.5 months before the last actual month
    # in-sample fitted line, used only to measure typical error
    k = np.arange(len(y)) - (len(y) - 1 - 5.5)
    fitted = level * (1 + g) ** (k / 12) * s.loc[y.index.month].values
    log_err = np.log(np.maximum(y.values, 1e-9) / fitted)
    sd = float(np.std(log_err[y.values > 0], ddof=1))
    future = pd.date_range(y.index.max() + pd.offsets.MonthBegin(1), periods=horizon, freq="MS")
    h = np.arange(1, horizon + 1)
    fc = level * (1 + g) ** ((h + 5.5) / 12) * s.loc[future.month].values
    spread = Z80 * sd * np.sqrt(1 + h / 12)
    return pd.DataFrame({"Forecast": fc, "Forecast_Low": fc * np.exp(-spread), "Forecast_High": fc * np.exp(spread)},
                        index=future), s, g


METRICS = [("sales", "Sales (AED)"), ("units", "Units Sold"), ("tickets", "Repair Requests")]


def build_monthly(df):
    rows, info = [], {}
    for col, label in METRICS:
        y = df[col]
        fc, s, g = fit_forecast(y)
        info[col] = (s, g)
        for m, v in y.items():
            rows.append({"Month_Date": m, "Metric": label, "Actual": v, "Forecast": None, "Forecast_Low": None, "Forecast_High": None})
        # anchor the forecast line on the last actual month so the two lines join
        rows[-1].update({"Forecast": y.iloc[-1], "Forecast_Low": y.iloc[-1], "Forecast_High": y.iloc[-1]})
        for m, r in fc.iterrows():
            rows.append({"Month_Date": m, "Metric": label, "Actual": None, **r.to_dict()})
    out = pd.DataFrame(rows)
    out["Month_Date"] = out["Month_Date"].dt.date
    return out, info


def backtest(df, test_months=6):
    rows = []
    for col, label in METRICS:
        y = df[col]
        train, test = y.iloc[:-test_months], y.iloc[-test_months:]
        fc, _, _ = fit_forecast(train, horizon=test_months)
        naive = y.shift(12).iloc[-test_months:]          # "same month last year"
        mape = float(np.mean(np.abs(fc["Forecast"].values - test.values) / test.values))
        naive_mape = float(np.mean(np.abs(naive.values - test.values) / test.values))
        total_err = float(fc["Forecast"].sum() / test.sum() - 1)
        inside = float(np.mean((test.values >= fc["Forecast_Low"].values) & (test.values <= fc["Forecast_High"].values)))
        rows.append({"Metric": label, "Test_Period": f"{test.index[0]:%b-%y} to {test.index[-1]:%b-%y}",
                     "Monthly_Error_Pct": mape, "Same_Month_Last_Year_Error_Pct": naive_mape,
                     "Six_Month_Total_Error_Pct": total_err, "Months_Inside_Range_Pct": inside,
                     "Six_Month_Actual": float(test.sum()), "Six_Month_Forecast": float(fc["Forecast"].sum())})
    return pd.DataFrame(rows)


def product_demand(info):
    s_units, g_units = info["units"]
    with engine.connect() as cn:
        units = pd.read_sql(text(
            "SELECT SKU_ID, SUM(Qty) AS units_12m FROM fact_sales "
            "WHERE Quote_Status='Won' AND Order_Date > '2025-11-30' GROUP BY SKU_ID"), cn)
        stock = pd.read_sql(text("SELECT SKU_ID, SUM(Closing_Stock) AS stock, SUM(Stock_Value_AED) AS stock_value "
                                 "FROM fact_inventory_fefo GROUP BY SKU_ID"), cn)
        prods = pd.read_sql(text("SELECT SKU_ID FROM dim_products"), cn)
    d = prods.merge(units, on="SKU_ID", how="left").merge(stock, on="SKU_ID", how="left").fillna(0)
    nxt = pd.date_range(SNAPSHOT + pd.Timedelta(days=1), periods=6, freq="MS")
    six_factor = float(s_units.loc[nxt.month].sum()) * (1 + g_units) ** (9 / 12)   # mid-point of next 6 months
    d["Units_Last_12M"] = d["units_12m"].astype(float)
    d["Forecast_Units_Next_6M"] = (d["Units_Last_12M"] / 12 * six_factor).round(0)
    d["Current_Stock_Units"] = d["stock"].astype(float)
    monthly = d["Forecast_Units_Next_6M"] / 6
    d["Months_of_Cover"] = np.where(monthly > 0, d["Current_Stock_Units"] / monthly, np.nan).round(1)
    # Policy: keep 4-6 months of cover (import lead time + safety). Below 4 -> top up to 6; above 6 -> excess.
    cover = d["Months_of_Cover"].fillna(999)
    d["Suggested_Order_Units"] = np.where(cover < 4, np.ceil(6 * monthly - d["Current_Stock_Units"]), 0).clip(min=0).astype(int)
    d["Excess_Units"] = np.maximum(0, np.floor(d["Current_Stock_Units"] - 6 * monthly)).astype(int)
    unit_cost = np.where(d["Current_Stock_Units"] > 0, d["stock_value"] / d["Current_Stock_Units"].replace(0, np.nan), 0)
    d["Excess_Value_AED"] = (d["Excess_Units"] * np.nan_to_num(unit_cost)).round(0)

    def status(c):
        if math.isnan(c) or c > 6:
            return "Overstocked"
        if c < 2:
            return "Order now"
        if c < 4:
            return "Order soon"
        return "Healthy"
    d["Stock_Status"] = d["Months_of_Cover"].apply(status)
    d["Stock_Status_Sort"] = d["Stock_Status"].map({"Order now": 1, "Order soon": 2, "Healthy": 3, "Overstocked": 4})
    return d[["SKU_ID", "Units_Last_12M", "Forecast_Units_Next_6M", "Current_Stock_Units", "Months_of_Cover",
              "Suggested_Order_Units", "Excess_Units", "Excess_Value_AED", "Stock_Status", "Stock_Status_Sort"]]


def main():
    df = monthly_series()
    monthly, info = build_monthly(df)
    acc = backtest(df)
    prod = product_demand(info)
    with engine.begin() as cn:
        monthly.to_sql("forecast_monthly", cn, if_exists="replace", index=False)
        acc.to_sql("forecast_accuracy", cn, if_exists="replace", index=False)
        prod.to_sql("forecast_product_demand", cn, if_exists="replace", index=False)

    pd.set_option("display.width", 200)
    for col, label in METRICS:
        s, g = info[col]
        f = monthly[(monthly.Metric == label) & monthly.Actual.isna()]
        last12 = df[col].iloc[-12:].sum()
        print(f"\n{label}: growth used {g:+.1%}; next 12 months {f.Forecast.sum():,.0f} "
              f"(range {f.Forecast_Low.sum():,.0f}-{f.Forecast_High.sum():,.0f}) vs last 12 months {last12:,.0f} "
              f"({f.Forecast.sum() / last12 - 1:+.1%}); peak {pd.Timestamp(f.loc[f.Forecast.idxmax(), 'Month_Date']):%b-%y}")
    print("\nBacktest (fit to May-26, forecast Jun-Nov 26):")
    print(acc.drop(columns=["Test_Period"]).round(3).to_string(index=False))
    print("\nProduct reorder view:")
    print(prod.sort_values("Months_of_Cover").to_string(index=False))


if __name__ == "__main__":
    main()
