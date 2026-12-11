"""
Traffic dataset - Cleaning + EDA (simple version)

How to run:
  1. Put this file in the same folder as "All Recorded Traffic.txt"
  2. pip install pandas matplotlib pyarrow
  3. In the VS Code terminal (PowerShell):  python traffic_analysis.py | Tee-Object -FilePath log.txt
     (this shows the results AND saves them in log.txt)

Results (tables, charts, samples, clean data) are saved in a folder called "output".
"""

import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # save charts as image files
import matplotlib.pyplot as plt

FILE = "All Recorded Traffic.txt"
os.makedirs("output", exist_ok=True)

CLASS_COLS = ["CLASS_1", "CLASS_2", "CLASS_3", "CLASS_4", "CLASS_5",
              "CLASS_6", "CLASS_7", "CLASS_8", "CLASS_9", "CLASS_11"]  # there is no CLASS_10 in the file
TEXT_COLS = ["LANEMODE", "FAC_B", "FAC_G", "FAC_G2", "DAY_NAME"]


def title(text):
    print("\n" + "=" * 60 + "\n" + text + "\n" + "=" * 60)


# ---------------------------------------------------------------
# STEP 1: LOAD THE DATA
# ---------------------------------------------------------------
title("STEP 1: LOAD")
df = pd.read_csv(
    FILE,
    sep="\t",                 # the file is tab-separated
    encoding="utf-8-sig",     # removes the hidden BOM character at the start
    na_values=["NULL"],       # the file writes missing values as the word NULL
    dtype={c: "category" for c in ["LANEMODE", "FAC_B", "FAC_G", "FAC_G2", "Day_Name"]},  # saves memory
)
df.columns = df.columns.str.strip().str.replace(" ", "_").str.upper()   # "CLASS 1" -> "CLASS_1"
df["DATE"] = pd.to_datetime(df["DATE"])

print("Rows:", len(df), "| Columns:", df.shape[1])
print("Date range:", df["DATE"].min().date(), "to", df["DATE"].max().date())
print("\nRows per year:\n", df.groupby("YR").size())
print("\nData types:\n", df.dtypes)


# ---------------------------------------------------------------
# STEP 2: CHECK DATA QUALITY (we only look here, nothing is changed)
# ---------------------------------------------------------------
title("STEP 2: DATA QUALITY CHECKS")

print("Missing values (only columns that have some):")
missing = df.isnull().sum()
print(missing[missing > 0])

print("\nBlank text values:")
for col in TEXT_COLS:
    print(" ", col, (df[col].astype(str).str.strip() == "").sum())

print("\nExact duplicate rows:", df.duplicated().sum())

print("\nInconsistent data (all should be 0):")
print("  MONTH does not match DATE:  ", (df["MONTH"] != df["DATE"].dt.month).sum())
print("  YR does not match DATE:     ", (df["YR"] != df["DATE"].dt.year).sum())
print("  DAY_NAME does not match DATE:", (df["DAY_NAME"].astype(str) != df["DATE"].dt.day_name()).sum())
print("  FAC codes with >1 FAC_B name:", (df.groupby("FAC", observed=True)["FAC_B"].nunique() > 1).sum())

print("\nFacility names (FAC, FAC_B, FAC_G, FAC_G2):")
print(df[["FAC", "FAC_B", "FAC_G", "FAC_G2"]].drop_duplicates().sort_values("FAC").to_string(index=False))


# ---------------------------------------------------------------
# STEP 3: CLEAN THE DATA
# ---------------------------------------------------------------
title("STEP 3: CLEANING")

# 3a. remove exact duplicate rows
before = len(df)
df = df.drop_duplicates().copy()
print("Duplicate rows removed:", before - len(df))

# 3b. blank CLASS values mean "0 vehicles of that class"
df[CLASS_COLS] = df[CLASS_COLS].fillna(0)

# 3c. check that assumption: the numbers should add up to TOTAL
print("Rows where sum of CLASS columns != TOTAL:      ", (df[CLASS_COLS].sum(axis=1) != df["TOTAL"]).sum())
print("Rows where CASH + EZPASS + VIOLATION != TOTAL: ", ((df["CASH"] + df["EZPASS"] + df["VIOLATION"]) != df["TOTAL"]).sum())
print("Rows where AUTOS + SMALL_T + LARGE_T + BUSES != TOTAL:",
      ((df["AUTOS"] + df["SMALL_T"] + df["LARGE_T"] + df["BUSES"]) != df["TOTAL"]).sum())

# 3d. new helper columns we will need later
df["HOUR"] = df["TIME"] // 100            # TIME is hhmm, e.g. 1800 -> 18
df["WEEK"] = df["DATE"].dt.isocalendar().week

# 3e. find outliers (unusually high TOTAL for that facility at that hour) - flag them, do NOT delete
group = df.groupby(["FAC_B", "HOUR"], observed=True)["TOTAL"]
q1 = group.transform(lambda s: s.quantile(0.25))
q3 = group.transform(lambda s: s.quantile(0.75))
df["TOTAL_OUTLIER"] = (df["TOTAL"] > q3 + 1.5 * (q3 - q1)).astype(int)
print("Outliers flagged:", df["TOTAL_OUTLIER"].sum(), f"({df['TOTAL_OUTLIER'].mean():.2%}) - kept in the data")
print("Rows after cleaning:", len(df))


# ---------------------------------------------------------------
# STEP 4: EDA (descriptive statistics, correlation, charts)
# ---------------------------------------------------------------
title("STEP 4: EDA")

num_cols = ["TIME", "TOTAL"] + CLASS_COLS + ["CASH", "EZPASS", "VIOLATION", "AUTOS", "SMALL_T", "LARGE_T", "BUSES"]
stats = df[num_cols].agg(["mean", "median", "var", "std", "min", "max"]).T
stats["mode"] = [df[c].mode()[0] for c in num_cols]
stats["range"] = stats["max"] - stats["min"]
stats = stats.rename(columns={"var": "variance", "std": "std_dev"}).round(2)
print(stats)
stats.to_csv("output/descriptive_stats.csv")

corr_cols = ["TOTAL", "CASH", "EZPASS", "VIOLATION", "AUTOS", "SMALL_T", "LARGE_T", "BUSES", "HOUR", "MONTH"]
corr = df[corr_cols].corr().round(2)
print("\nCorrelation matrix:\n", corr)
corr.to_csv("output/correlation_matrix.csv")

# charts
plt.figure(figsize=(9, 7))
plt.imshow(corr, cmap="coolwarm", vmin=-1, vmax=1)
plt.xticks(range(len(corr_cols)), corr_cols, rotation=60, ha="right")
plt.yticks(range(len(corr_cols)), corr_cols)
plt.colorbar()
plt.title("Correlation matrix")
plt.tight_layout()
plt.savefig("output/chart_correlation.png")
plt.close()

plt.figure(figsize=(8, 5))
plt.hist(df["TOTAL"].clip(upper=df["TOTAL"].quantile(0.99)), bins=50)
plt.title("Vehicles per lane per time slot (TOTAL, capped at 99th percentile)")
plt.savefig("output/chart_total_histogram.png")
plt.close()

day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
bar_charts = {
    "chart_total_by_facility.png": df.groupby("FAC_B", observed=True)["TOTAL"].sum(),
    "chart_total_by_weekday.png": df.groupby("DAY_NAME", observed=True)["TOTAL"].sum().reindex(day_order),
    "chart_total_by_hour.png": df.groupby("HOUR")["TOTAL"].sum(),
    "chart_violations_by_year.png": df.groupby("YR")["VIOLATION"].sum(),
}
for filename, data in bar_charts.items():
    data.plot(kind="bar", figsize=(8, 5), title=filename.replace("chart_", "").replace(".png", "").replace("_", " "))
    plt.tight_layout()
    plt.savefig("output/" + filename)
    plt.close()
print("\nCharts saved in the output folder.")


# ---------------------------------------------------------------
# STEP 5: SAMPLING (1% samples)
# ---------------------------------------------------------------
title("STEP 5: SAMPLING")

simple_sample = df.sample(frac=0.01, random_state=42)                       # simple random sample
stratified_sample = df.groupby(["YR", "FAC_B"], observed=True, group_keys=False).sample(
    frac=0.01, random_state=42)                                             # same % from every year+facility

simple_sample.to_csv("output/sample_simple_random.csv", index=False)
stratified_sample.to_csv("output/sample_stratified.csv", index=False)
print("Simple random sample rows:", len(simple_sample))
print("Stratified sample rows:   ", len(stratified_sample))
print("Mean TOTAL -> full data:", round(df["TOTAL"].mean(), 2),
      "| simple:", round(simple_sample["TOTAL"].mean(), 2),
      "| stratified:", round(stratified_sample["TOTAL"].mean(), 2))


# ---------------------------------------------------------------
# STEP 6: SAVE THE CLEAN TRAFFIC DATA (used later for integration)
# ---------------------------------------------------------------
title("STEP 6: SAVE")
try:
    df.to_parquet("output/traffic_clean.parquet", index=False)
    print("Saved output/traffic_clean.parquet")
except ImportError:
    print("Could not save parquet. Run: pip install pyarrow   (all other results are already saved)")

# ---------------------------------------------------------------
# STEP 7: INTEGRATE WITH FACILITY MOBILITY SPEEDS
# ---------------------------------------------------------------
title("STEP 7: INTEGRATE WITH SPEED DATA")

SPEED_FILE = "speed_clean.csv"  # the cleaned Speed file (from speed_analysis.py)

if not os.path.exists(SPEED_FILE):
    print(f"'{SPEED_FILE}' not found next to this script - skipping this step.")
else:
    speed = pd.read_csv(SPEED_FILE)
    speed["Month_Year"] = pd.to_datetime(speed["Month_Year"])
    speed["YR"] = speed["Month_Year"].dt.year
    speed["MONTH"] = speed["Month_Year"].dt.month

    # FAC_G2 collapses Traffic's 8 facility names down to the same 6 facilities Speed uses
    FAC_TO_SPEED_CODE = {"Holland": "HT", "Lincoln": "LT", "Bayonne": "BB",
                         "Goethals": "GB", "Outerbridge": "OBX", "GWB": "GWB"}

    # Aggregate Traffic up to monthly per facility - this is the grain Speed is at
    traffic_monthly = (df.groupby(["YR", "MONTH", "FAC_G2"], observed=True)
                       .agg(TOTAL=("TOTAL", "sum"), VIOLATION=("VIOLATION", "sum"),
                            CASH=("CASH", "sum"), EZPASS=("EZPASS", "sum"))
                       .reset_index())
    traffic_monthly["FACILITY_CODE"] = traffic_monthly["FAC_G2"].map(FAC_TO_SPEED_CODE)
    print("Traffic facilities with no Speed code mapping (should be none):",
          traffic_monthly.loc[traffic_monthly["FACILITY_CODE"].isna(), "FAC_G2"].unique().tolist())

    # Speed has EB and WB rows per month - average them, since Traffic has no direction
    speed_monthly = (speed.groupby(["Facility", "YR", "MONTH"])
                     .agg(AVG_SPEED=("Avg_Speed", "mean"), FREEFLOW=("Freeflow", "mean"),
                          DELTA=("Delta", "mean"))
                     .reset_index())

    rows_before = len(traffic_monthly)
    integrated = traffic_monthly.merge(
        speed_monthly, left_on=["FACILITY_CODE", "YR", "MONTH"],
        right_on=["Facility", "YR", "MONTH"], how="left")
    print("Traffic-monthly rows before join:", rows_before, " after join:", len(integrated),
          "- these must match (confirms no row duplication from the join)")

    integrated["HAS_SPEED_DATA"] = integrated["AVG_SPEED"].notna().astype(int)
    print("Rows with matching Speed data:", integrated["HAS_SPEED_DATA"].sum(),
          "out of", len(integrated), "(Speed only covers Jan 2024-Apr 2025, so most rows will be 0)")

    integrated.to_csv("output/integrated_traffic_speed_monthly.csv", index=False)
    print("Saved output/integrated_traffic_speed_monthly.csv -", len(integrated), "rows")

# ---------------------------------------------------------------
# STEP 8: INTEGRATE WITH WEATHER + HOLIDAYS/EVENTS
# ---------------------------------------------------------------
title("STEP 8: INTEGRATE WITH WEATHER + HOLIDAYS/EVENTS")

WEATHER_FILE = "weather_nyc_daily.csv"
EVENTS_FILE = "holidays_events.csv"

if not os.path.exists(WEATHER_FILE) or not os.path.exists(EVENTS_FILE):
    missing = [f for f in [WEATHER_FILE, EVENTS_FILE] if not os.path.exists(f)]
    print(f"{missing} not found next to this script - skipping this step.")
else:
    weather = pd.read_csv(WEATHER_FILE)
    weather["DATE"] = pd.to_datetime(weather["DATE"])
    weather = weather.drop(columns=["STATION"])  # same station for every row, not needed per-row

    events = pd.read_csv(EVENTS_FILE)
    events["Date"] = pd.to_datetime(events["Date"])
    events["IS_HOLIDAY"] = (events["Event_Type"] == "Holiday").astype(int)
    events["IS_NYC_EVENT"] = (events["Event_Type"] == "NYC_Event").astype(int)
    # a date could have more than one entry (rare) - collapse to one flag row per date
    events_daily = events.groupby("Date", as_index=False).agg(
        IS_HOLIDAY=("IS_HOLIDAY", "max"), IS_NYC_EVENT=("IS_NYC_EVENT", "max"),
        EVENT_NAMES=("Event_Name", lambda x: "; ".join(x)))

    rows_before = len(df)
    enriched = df.merge(weather, left_on="DATE", right_on="DATE", how="left")
    enriched = enriched.merge(events_daily, left_on="DATE", right_on="Date", how="left")
    enriched = enriched.drop(columns=["Date"])
    enriched[["IS_HOLIDAY", "IS_NYC_EVENT"]] = enriched[["IS_HOLIDAY", "IS_NYC_EVENT"]].fillna(0).astype(int)

    print("Traffic rows before join:", rows_before, " after join:", len(enriched),
          "- these must match (confirms no row duplication from the join)")
    print("Rows with matching weather data:", enriched["TMAX"].notna().sum(), "out of", len(enriched))
    print("Rows flagged as a holiday:", enriched["IS_HOLIDAY"].sum())
    print("Rows flagged as a major NYC event day:", enriched["IS_NYC_EVENT"].sum())

    # Compare average TOTAL on holiday vs non-holiday days - a quick first look, not the final analysis
    print("\nMean TOTAL on holidays vs regular days:")
    print(enriched.groupby("IS_HOLIDAY")["TOTAL"].mean())

    try:
        enriched.to_parquet("output/traffic_enriched.parquet", index=False)
        print("\nSaved output/traffic_enriched.parquet (full enriched data, for your own use)")
    except ImportError:
        print("\nCould not save parquet (run: pip install pyarrow) - saving a CSV sample instead below.")

    if len(enriched) > 500000:
        # full file is too large for a plain CSV / Canvas upload - save a 1% sample instead, same as Step 5
        enriched.sample(frac=0.01, random_state=42).to_csv("output/traffic_enriched_sample.csv", index=False)
        print("Saved output/traffic_enriched_sample.csv (1% sample - the full data is in the parquet file above)")
    else:
        enriched.to_csv("output/traffic_enriched.csv", index=False)
        print("Saved output/traffic_enriched.csv")

title("DONE")