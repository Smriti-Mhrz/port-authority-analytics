
import os
import pandas as pd

TRAFFIC_FILE = "All Recorded Traffic.txt"
WEATHER_FILE = "weather_nyc_daily.csv"
EVENTS_FILE = "holidays_events.csv"
SPEED_FILE = "speed_clean.csv"
OUT = "output_full"
os.makedirs(OUT, exist_ok=True)

CLASS_COLS = ["CLASS_1", "CLASS_2", "CLASS_3", "CLASS_4", "CLASS_5",
              "CLASS_6", "CLASS_7", "CLASS_8", "CLASS_9", "CLASS_11"]   # no CLASS_10 in the file
SUM_COLS = ["TOTAL", "CASH", "EZPASS", "VIOLATION", "AUTOS", "SMALL_T", "LARGE_T", "BUSES"] + CLASS_COLS
FAC_TO_SPEED_CODE = {"Holland": "HT", "Lincoln": "LT", "Bayonne": "BB",
                     "Goethals": "GB", "Outerbridge": "OBX", "GWB": "GWB"}

# Congestion pricing began 2025-01-05 for the Manhattan CBD (below 60th St).
# Holland and Lincoln empty directly into that zone. The GWB lands at 178th St and the
# Staten Island bridges are nowhere near it, so they are the "unaffected" comparison group.
CONGESTION_START = pd.Timestamp("2025-01-05")
CBD_FACILITIES = ["Holland", "Lincoln"]
COVID_START, COVID_END = pd.Timestamp("2020-03-01"), pd.Timestamp("2021-06-30")


def title(text):
    print("\n" + "=" * 60 + "\n" + text + "\n" + "=" * 60)


def add_ppr2_flags(t, date_col="DATE"):
    """The engineered columns PPR2 needs. Date attributes, so they are set after aggregating."""
    d = t[date_col]
    t["POST_CONGESTION_PRICING"] = (d >= CONGESTION_START).astype(int)
    t["IS_COVID_PERIOD"] = ((d >= COVID_START) & (d <= COVID_END)).astype(int)
    t["IN_CBD_ZONE"] = t["FAC_G2"].astype(str).isin(CBD_FACILITIES).astype(int)
    return t


# ---------------------------------------------------------------
# STEP 1: LOAD
# ---------------------------------------------------------------
title("STEP 1: LOAD (full file)")
df = pd.read_csv(
    TRAFFIC_FILE, sep="\t", encoding="utf-8-sig", na_values=["NULL"],
    dtype={c: "category" for c in ["LANEMODE", "FAC_B", "FAC_G", "FAC_G2", "Day_Name"]},
)
df.columns = df.columns.str.strip().str.replace(" ", "_").str.upper()
df["DATE"] = pd.to_datetime(df["DATE"])
rows_raw = len(df)
total_raw = df["TOTAL"].sum()
print("Rows loaded:", f"{rows_raw:,}", "| Columns:", df.shape[1])
print("Date range:", df["DATE"].min().date(), "to", df["DATE"].max().date())

# ---------------------------------------------------------------
# STEP 2: CLEAN (same rules as traffic_analysis.py Step 3)
# ---------------------------------------------------------------
title("STEP 2: CLEAN")
df = df.drop_duplicates().copy()
print("Exact duplicate rows removed:", rows_raw - len(df))
df[CLASS_COLS] = df[CLASS_COLS].fillna(0)
df["HOUR"] = df["TIME"] // 100
grp = df.groupby(["FAC_B", "HOUR"], observed=True)["TOTAL"]
q1 = grp.transform(lambda s: s.quantile(0.25))
q3 = grp.transform(lambda s: s.quantile(0.75))
df["TOTAL_OUTLIER"] = (df["TOTAL"] > q3 + 1.5 * (q3 - q1)).astype(int)
del q1, q3, grp
print("Rows after cleaning:", f"{len(df):,}")
print("Outliers flagged (kept):", f"{df['TOTAL_OUTLIER'].sum():,}", f"({df['TOTAL_OUTLIER'].mean():.2%})")

total_clean = df["TOTAL"].sum()          # every table below must add back up to this
rows_clean = len(df)

# Load Speed once - used by BOTH the daily table and the monthly table
speed_monthly = None
if os.path.exists(SPEED_FILE):
    sp = pd.read_csv(SPEED_FILE)
    sp["Month_Year"] = pd.to_datetime(sp["Month_Year"])
    sp["YR"], sp["MONTH"] = sp["Month_Year"].dt.year, sp["Month_Year"].dt.month
    # Speed has an EB and a WB row per month. Traffic has no direction, so average them.
    speed_monthly = (sp.groupby(["Facility", "YR", "MONTH"])
                     .agg(AVG_SPEED_MONTHLY=("Avg_Speed", "mean"),
                          FREEFLOW=("Freeflow", "mean"),
                          SPEED_DELTA=("Delta", "mean"))
                     .reset_index())
    print("Speed loaded:", len(speed_monthly), "facility-months",
          f"({sp['Month_Year'].min().date()} to {sp['Month_Year'].max().date()})")
else:
    print(SPEED_FILE, "not found - Speed will be skipped in both tables")

# ---------------------------------------------------------------
# STEP 3: HOURLY TABLE  (DATE x HOUR x facility)
# ---------------------------------------------------------------
title("STEP 3: HOURLY FACILITY TABLE")
keys_h = ["DATE", "HOUR", "FAC_G", "FAC_G2"]
hourly = (df.groupby(keys_h, observed=True)[SUM_COLS].sum()
          .join(df.groupby(keys_h, observed=True).agg(
              LANE_ROWS=("TOTAL", "size"), OUTLIER_ROWS=("TOTAL_OUTLIER", "sum")))
          .reset_index())
hourly["DAY_NAME"] = hourly["DATE"].dt.day_name()
hourly["YR"] = hourly["DATE"].dt.year
hourly["MONTH"] = hourly["DATE"].dt.month
hourly["VIOLATION_RATE"] = (hourly["VIOLATION"] / hourly["TOTAL"]).round(5)
hourly = add_ppr2_flags(hourly)
print("Hourly rows:", f"{len(hourly):,}", "| TOTAL matches cleaned data:", hourly["TOTAL"].sum() == total_clean)
hourly.to_csv(f"{OUT}/traffic_hourly_facility.csv", index=False)

# ---------------------------------------------------------------
# STEP 4: THE FINAL DATASET - daily facility table, all 4 sources in one place
# ---------------------------------------------------------------
title("STEP 4: FINAL DATASET (daily) = TRAFFIC + WEATHER + HOLIDAYS + SPEED")
keys_d = ["DATE", "FAC_G", "FAC_G2"]
daily = hourly.groupby(keys_d, observed=True)[SUM_COLS + ["LANE_ROWS", "OUTLIER_ROWS"]].sum().reset_index()

# lanes that logged at least one row that day (the count drops from ~70 to ~33 from 2023)
lanes = (df[["DATE", "FAC_B", "LANE", "FAC_G2"]].drop_duplicates()
         .groupby(["DATE", "FAC_G2"], observed=True).size().rename("LANES_LOGGED").reset_index())
daily = daily.merge(lanes, on=["DATE", "FAC_G2"], how="left")

daily["DAY_NAME"] = daily["DATE"].dt.day_name()
daily["YR"] = daily["DATE"].dt.year
daily["MONTH"] = daily["DATE"].dt.month
daily["VIOLATION_RATE"] = (daily["VIOLATION"] / daily["TOTAL"]).round(5)
daily["TOTAL_PER_LANE"] = (daily["TOTAL"] / daily["LANES_LOGGED"]).round(1)   # fair across the 2023 lane change
daily = add_ppr2_flags(daily)

# Model 3 target: was this a high-violation day FOR THIS FACILITY (top 25% of its own days)?
# Compared within facility, because a busy bridge and a quiet one are not comparable on raw rate.
cut = daily.groupby("FAC_G2", observed=True)["VIOLATION_RATE"].transform(lambda s: s.quantile(0.75))
daily["HIGH_VIOLATION"] = (daily["VIOLATION_RATE"] > cut).astype(int)
print("HIGH_VIOLATION days flagged:", f"{int(daily['HIGH_VIOLATION'].sum()):,}",
      f"({daily['HIGH_VIOLATION'].mean():.1%} - should be close to 25%)")

n_before = len(daily)

# --- source 2: weather ---
if os.path.exists(WEATHER_FILE):
    w = pd.read_csv(WEATHER_FILE)
    w["DATE"] = pd.to_datetime(w["DATE"])
    w = w.drop(columns=[c for c in ["STATION"] if c in w.columns]).drop_duplicates("DATE")
    daily = daily.merge(w, on="DATE", how="left")
    print("Weather joined. Rows with weather:", f"{daily['TMAX'].notna().sum():,}", "of", f"{len(daily):,}")
else:
    print(WEATHER_FILE, "not found - weather skipped")

# --- source 3: holidays + NYC events ---
if os.path.exists(EVENTS_FILE):
    e = pd.read_csv(EVENTS_FILE)
    e["Date"] = pd.to_datetime(e["Date"])
    e["IS_HOLIDAY"] = (e["Event_Type"] == "Holiday").astype(int)
    e["IS_NYC_EVENT"] = (e["Event_Type"] == "NYC_Event").astype(int)
    e = e.groupby("Date", as_index=False).agg(IS_HOLIDAY=("IS_HOLIDAY", "max"), IS_NYC_EVENT=("IS_NYC_EVENT", "max"),
                                              EVENT_NAMES=("Event_Name", lambda x: "; ".join(x)))
    daily = daily.merge(e, left_on="DATE", right_on="Date", how="left").drop(columns=["Date"])
    daily[["IS_HOLIDAY", "IS_NYC_EVENT"]] = daily[["IS_HOLIDAY", "IS_NYC_EVENT"]].fillna(0).astype(int)
    print("Holiday rows:", int(daily["IS_HOLIDAY"].sum()), "| NYC event rows:", int(daily["IS_NYC_EVENT"].sum()))
else:
    print(EVENTS_FILE, "not found - holidays/events skipped")

# --- source 4: speed (monthly value attached to each day of that month) ---
daily["FACILITY_CODE"] = daily["FAC_G2"].astype(str).map(FAC_TO_SPEED_CODE)
unmapped = daily.loc[daily["FACILITY_CODE"].isna(), "FAC_G2"].unique().tolist()
print("Facilities with no Speed code (should be none):", unmapped)
if speed_monthly is not None:
    daily = daily.merge(speed_monthly, left_on=["FACILITY_CODE", "YR", "MONTH"],
                        right_on=["Facility", "YR", "MONTH"], how="left").drop(columns=["Facility"])
    daily["HAS_SPEED_DATA"] = daily["AVG_SPEED_MONTHLY"].notna().astype(int)
    print("Days with Speed coverage:", f"{int(daily['HAS_SPEED_DATA'].sum()):,}", "of", f"{len(daily):,}",
          "- Speed only covers Jan 2024 to Apr 2025, so most days are 0 BY DESIGN, not missing")
    print("  NOTE: AVG_SPEED_MONTHLY is a MONTHLY average repeated across that month's days.")
    print("        Do not read it as a daily measurement. Use HAS_SPEED_DATA to filter when modelling on it.")

print("\nDaily rows before joins:", f"{n_before:,}", "after all joins:", f"{len(daily):,}",
      "-> must match (proves no row duplication)")
print("TOTAL still matches cleaned data:", daily["TOTAL"].sum() == total_clean)
daily.to_csv(f"{OUT}/traffic_daily_facility.csv", index=False)
print("Saved", f"{OUT}/traffic_daily_facility.csv", "- THIS IS THE FINAL DATASET")

# ---------------------------------------------------------------
# STEP 5: MONTHLY TABLE  (Model 2 - time series input)
# ---------------------------------------------------------------
title("STEP 5: MONTHLY FACILITY TABLE (time series input)")
monthly = (daily.groupby(["YR", "MONTH", "FAC_G", "FAC_G2"], observed=True)
           [["TOTAL", "CASH", "EZPASS", "VIOLATION", "AUTOS", "SMALL_T", "LARGE_T", "BUSES", "OUTLIER_ROWS"]]
           .sum().reset_index())
# Azure AutoML forecasting needs a real datetime column, not YR + MONTH
monthly["MONTH_START"] = pd.to_datetime(dict(year=monthly["YR"], month=monthly["MONTH"], day=1))
monthly["VIOLATION_RATE"] = (monthly["VIOLATION"] / monthly["TOTAL"]).round(5)
monthly["DAYS_IN_MONTH"] = daily.groupby(["YR", "MONTH", "FAC_G2"], observed=True).size().values
monthly = add_ppr2_flags(monthly, date_col="MONTH_START")
monthly["FACILITY_CODE"] = monthly["FAC_G2"].astype(str).map(FAC_TO_SPEED_CODE)

n_before = len(monthly)
if speed_monthly is not None:
    monthly = monthly.merge(speed_monthly, left_on=["FACILITY_CODE", "YR", "MONTH"],
                            right_on=["Facility", "YR", "MONTH"], how="left").drop(columns=["Facility"])
    monthly["HAS_SPEED_DATA"] = monthly["AVG_SPEED_MONTHLY"].notna().astype(int)
    print("Speed matched on", int(monthly["HAS_SPEED_DATA"].sum()), "of", len(monthly), "facility-months")
print("Monthly rows before join:", n_before, "after:", len(monthly), "-> must match")
print("TOTAL still matches cleaned data:", monthly["TOTAL"].sum() == total_clean)

# A forecast needs an unbroken monthly series per facility - check that here
span = monthly.groupby("FAC_G2", observed=True)["MONTH_START"].agg(["min", "max", "count"])
span["expected_months"] = ((span["max"].dt.year - span["min"].dt.year) * 12
                           + (span["max"].dt.month - span["min"].dt.month) + 1)
span["no_gaps"] = span["count"] == span["expected_months"]
print("\nMonthly series per facility (no_gaps must all be True for Azure forecasting):")
print(span.to_string())
monthly.to_csv(f"{OUT}/traffic_monthly_facility.csv", index=False)

# ---------------------------------------------------------------
# STEP 6: PROOF PAGE - paste this into the report
# ---------------------------------------------------------------
title("STEP 6: SUMMARY CHECKS")
print("Raw rows:", f"{rows_raw:,}", "| after dedupe:", f"{rows_clean:,}")
print("Raw TOTAL sum:", f"{total_raw:,.0f}", "| cleaned TOTAL sum:", f"{total_clean:,.0f}")
print("Hourly / daily / monthly TOTAL all equal cleaned TOTAL:",
      hourly["TOTAL"].sum() == daily["TOTAL"].sum() == monthly["TOTAL"].sum() == total_clean)

print("\nVehicles, violations and lanes per year:")
yr = daily.groupby("YR").agg(VEHICLES=("TOTAL", "sum"), VIOLATIONS=("VIOLATION", "sum"))
yr["VIOLATION_RATE"] = (yr["VIOLATIONS"] / yr["VEHICLES"]).round(4)
yr["AVG_LANES_PER_FACILITY_DAY"] = daily.groupby("YR")["LANES_LOGGED"].mean().round(1)
print(yr.to_string())

# Goal 4 first look: did CBD facilities lose traffic in 2025 while the others held up?
print("\nGoal 4 first look - average daily vehicles per facility, Jan-May 2024 vs Jan-May 2025:")
win = daily[(daily["MONTH"] <= 5) & (daily["YR"].isin([2024, 2025]))]
piv = win.pivot_table(index=["IN_CBD_ZONE", "FAC_G2"], columns="YR", values="TOTAL",
                      aggfunc="mean", observed=True)
if 2024 in piv.columns and 2025 in piv.columns:
    piv["pct_change"] = ((piv[2025] / piv[2024] - 1) * 100).round(1)
print(piv.round(0).to_string())
print("IN_CBD_ZONE 1 = Holland + Lincoln (inside the congestion zone), 0 = GWB + outer bridges")
print("This is a first look only, not the model. Only 5 months of post-pricing data exist.")

print("\nFiles saved in", OUT, ":")
for f in sorted(os.listdir(OUT)):
    print(" ", f, f"{os.path.getsize(os.path.join(OUT, f)) / 1e6:.1f} MB")
title("DONE")