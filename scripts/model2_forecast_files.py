import os
import pandas as pd
import numpy as np

SRC = "output_full/traffic_monthly_facility.csv"
OUT = "model2_input"
LAST_FORECAST_YEAR = 2028        # data ends May 2025; 3.5 years out is defensible from 12 years of history
os.makedirs(OUT, exist_ok=True)


def title(t):
    print("\n" + "=" * 70 + "\n" + t + "\n" + "=" * 70)


# ---------------------------------------------------------------
# 1. LOAD HISTORY
# ---------------------------------------------------------------
title("1. LOAD MONTHLY HISTORY")
df = pd.read_csv(SRC)
df["MONTH_START"] = pd.to_datetime(df["MONTH_START"])
df = df.sort_values(["FAC_G2", "MONTH_START"]).reset_index(drop=True)
print("Rows:", len(df), "| Facilities:", df["FAC_G2"].nunique())
print("Period:", df["MONTH_START"].min().date(), "to", df["MONTH_START"].max().date())

BASE = df["MONTH_START"].min()
FACILITIES = sorted(df["FAC_G2"].unique())
last_month = df["MONTH_START"].max()

# ---------------------------------------------------------------
# 2. BUILD THE MODELLING COLUMNS
# ---------------------------------------------------------------
title("2. BUILD MODELLING COLUMNS")


def months_since(ts):
    return (ts.dt.year - BASE.year) * 12 + (ts.dt.month - BASE.month)


def add_features(t):
    """The same columns must exist in BOTH files, built the same way."""
    t = t.copy()
    t["TIME_INDEX"] = months_since(t["MONTH_START"])
    # One trend column per facility: TIME_INDEX for its own rows, 0 elsewhere.
    # This lets a linear model fit a SEPARATE slope per facility. Without it,
    # every facility would be forced to share one growth rate, which is wrong
    # when the GWB carries 13x what Bayonne does.
    for f in FACILITIES:
        t[f"TREND_{f.upper()}"] = np.where(t["FAC_G2"] == f, t["TIME_INDEX"], 0)
    t["DAYS_IN_MONTH"] = t["MONTH_START"].dt.days_in_month
    return t


hist = add_features(df)
TREND_COLS = [f"TREND_{f.upper()}" for f in FACILITIES]
print("Trend columns added:", TREND_COLS)

FEATURES = ["FAC_G2", "MONTH", "DAYS_IN_MONTH",
            "IS_COVID_PERIOD", "POST_CONGESTION_PRICING"] + TREND_COLS
KEEP = ["MONTH_START", "YR", "TOTAL"] + FEATURES
hist = hist[KEEP]
print("\nColumns in both files:", len(KEEP))
for c in KEEP:
    print("   -", c)

hist.to_csv(f"{OUT}/traffic_monthly_history.csv", index=False)
print("\nSaved", f"{OUT}/traffic_monthly_history.csv", "-", len(hist), "rows")

# ---------------------------------------------------------------
# 3. BUILD THE FUTURE ROWS
# ---------------------------------------------------------------
title("3. BUILD FUTURE ROWS")
future_months = pd.date_range(last_month + pd.DateOffset(months=1),
                              f"{LAST_FORECAST_YEAR}-12-01", freq="MS")
rows = [{"MONTH_START": m, "FAC_G2": f} for f in FACILITIES for m in future_months]
fut = pd.DataFrame(rows)
fut["YR"] = fut["MONTH_START"].dt.year
fut["MONTH"] = fut["MONTH_START"].dt.month
fut["IS_COVID_PERIOD"] = 0            # COVID is over; assumption stated in the report
fut["POST_CONGESTION_PRICING"] = 1    # pricing assumed to stay in force
fut["TOTAL"] = np.nan                 # what we are asking H2O to fill in
fut = add_features(fut)[KEEP]

fut.to_csv(f"{OUT}/traffic_monthly_future.csv", index=False)
print("Future months:", future_months.min().date(), "to", future_months.max().date())
print("Saved", f"{OUT}/traffic_monthly_future.csv", "-", len(fut), "rows",
      f"({len(FACILITIES)} facilities x {len(future_months)} months)")

assert list(hist.columns) == list(fut.columns), "Columns must match or H2O will refuse to predict"
print("Column check: history and future files match exactly")

# ---------------------------------------------------------------
# 4. REFERENCE FORECAST - a plain trend line, to sanity-check H2O later
# ---------------------------------------------------------------
title("4. REFERENCE FORECAST (simple trend - NOT the model, just a sanity check)")
print("If H2O's numbers are wildly different from these, something went wrong.\n")

ref = []
for f in FACILITIES:
    h = hist[(hist["FAC_G2"] == f) & (hist["IS_COVID_PERIOD"] == 0)]   # drop COVID months
    slope, intercept = np.polyfit(h["TIME_INDEX"] if "TIME_INDEX" in h else
                                  months_since(h["MONTH_START"]), h["TOTAL"], 1)
    for y in range(2026, LAST_FORECAST_YEAR + 1):
        idx = [(y - BASE.year) * 12 + (m - BASE.month) for m in range(1, 13)]
        ref.append({"FAC_G2": f, "YR": y,
                    "FORECAST_VEHICLES": sum(slope * i + intercept for i in idx)})

ref = pd.DataFrame(ref)
pivot = ref.pivot(index="FAC_G2", columns="YR", values="FORECAST_VEHICLES").round(0)
pivot["monthly_slope"] = [round(np.polyfit(months_since(hist[(hist["FAC_G2"] == f) &
                          (hist["IS_COVID_PERIOD"] == 0)]["MONTH_START"]),
                          hist[(hist["FAC_G2"] == f) & (hist["IS_COVID_PERIOD"] == 0)]["TOTAL"], 1)[0], 1)
                          for f in pivot.index]
print(pivot.to_string())
print("\nmonthly_slope = vehicles gained (or lost) per month on the fitted trend.")
print("Negative means that facility is declining.")

actual_2024 = df[df["YR"] == 2024].groupby("FAC_G2")["TOTAL"].sum()
print("\nActual 2024 for comparison:")
print(actual_2024.round(0).to_string())

ref.to_csv(f"{OUT}/reference_trend_forecast.csv", index=False)
print("\nSaved", f"{OUT}/reference_trend_forecast.csv")
title("DONE")