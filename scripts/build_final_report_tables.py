"""
build_final_report_tables.py
----------------------------
Builds the aggregation tables that answer Goal 2 (toll violator counts) and
Goal 3 (busiest times) for the Final Project Report, plus the summary tables
behind Goals 1, 4 and 5.

Input :  output_full/traffic_daily_facility.csv   (27,157 rows)
         output_full/traffic_hourly_facility.csv  (643,802 rows)
Output:  dashboard_data/*.csv  -- one table per dashboard visual

Run:  python build_final_report_tables.py <input_dir> <output_dir>
"""

import sys
from pathlib import Path
import pandas as pd

IN_DIR = Path(sys.argv[1] if len(sys.argv) > 1 else "output_full")
OUT_DIR = Path(sys.argv[2] if len(sys.argv) > 2 else "dashboard_data")
OUT_DIR.mkdir(parents=True, exist_ok=True)

MONTH_NAMES = ["January", "February", "March", "April", "May", "June",
               "July", "August", "September", "October", "November", "December"]
DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday",
             "Friday", "Saturday", "Sunday"]

written = []


def save(df, name, note):
    path = OUT_DIR / name
    df.to_csv(path, index=False)
    written.append((name, len(df), note))


# ---------------------------------------------------------------- load
daily = pd.read_csv(IN_DIR / "traffic_daily_facility.csv", parse_dates=["DATE"])
hourly = pd.read_csv(IN_DIR / "traffic_hourly_facility.csv", parse_dates=["DATE"])

daily["MONTH_NAME"] = daily["MONTH"].map(lambda m: MONTH_NAMES[int(m) - 1])
iso = daily["DATE"].dt.isocalendar()
daily["ISO_YEAR"] = iso["year"].astype(int)
daily["ISO_WEEK"] = iso["week"].astype(int)


def rate(g):
    """Violation rate as a percentage of all vehicles."""
    return (g["VIOLATION"] / g["TOTAL"] * 100).round(3)


# =================================================================
# GOAL 2 -- How many toll violators? By interval and by facility.
# =================================================================

g = daily.groupby("YR", as_index=False)[["VIOLATION", "TOTAL"]].sum()
g["VIOLATION_RATE_PCT"] = rate(g)
g = g.rename(columns={"YR": "YEAR", "VIOLATION": "VIOLATORS",
                      "TOTAL": "TOTAL_VEHICLES"})
save(g, "g2_violators_by_year.csv", "Violators per year")

g = daily.groupby(["YR", "MONTH", "MONTH_NAME"], as_index=False)[["VIOLATION", "TOTAL"]].sum()
g["VIOLATION_RATE_PCT"] = rate(g)
g = g.rename(columns={"YR": "YEAR", "VIOLATION": "VIOLATORS",
                      "TOTAL": "TOTAL_VEHICLES"})
save(g, "g2_violators_by_month.csv", "Violators per calendar month")

g = daily.groupby(["ISO_YEAR", "ISO_WEEK"], as_index=False)[["VIOLATION", "TOTAL"]].sum()
g["VIOLATION_RATE_PCT"] = rate(g)
g["WEEK_LABEL"] = (g["ISO_YEAR"].astype(str) + "-W"
                   + g["ISO_WEEK"].astype(str).str.zfill(2))
g = g.rename(columns={"VIOLATION": "VIOLATORS", "TOTAL": "TOTAL_VEHICLES"})
save(g, "g2_violators_by_week.csv", "Violators per ISO week")

g = daily.groupby("FAC_G2", as_index=False)[["VIOLATION", "TOTAL"]].sum()
g["VIOLATION_RATE_PCT"] = rate(g)
g = g.sort_values("VIOLATION", ascending=False)
g = g.rename(columns={"FAC_G2": "FACILITY", "VIOLATION": "VIOLATORS",
                      "TOTAL": "TOTAL_VEHICLES"})
save(g, "g2_violators_by_facility.csv", "Violators per facility, all years")

g = daily.groupby(["FAC_G2", "YR"], as_index=False)[["VIOLATION", "TOTAL"]].sum()
g["VIOLATION_RATE_PCT"] = rate(g)
g = g.rename(columns={"FAC_G2": "FACILITY", "YR": "YEAR",
                      "VIOLATION": "VIOLATORS", "TOTAL": "TOTAL_VEHICLES"})
save(g, "g2_violators_by_facility_year.csv", "Violators per facility per year")

g = daily.groupby(["FAC_G2", "DAY_NAME"], as_index=False)[["VIOLATION", "TOTAL"]].sum()
g["VIOLATION_RATE_PCT"] = rate(g)
g["DAY_NAME"] = pd.Categorical(g["DAY_NAME"], DAY_ORDER, ordered=True)
g = g.sort_values(["FAC_G2", "DAY_NAME"])
g = g.rename(columns={"FAC_G2": "FACILITY", "DAY_NAME": "DAY_OF_WEEK",
                      "VIOLATION": "VIOLATORS", "TOTAL": "TOTAL_VEHICLES"})
save(g, "g2_violators_by_dayofweek.csv", "Violators per weekday per facility")

# Payment mix -- how violators sit against cash and E-ZPass
g = daily.groupby("YR", as_index=False)[["CASH", "EZPASS", "VIOLATION", "TOTAL"]].sum()
for col in ["CASH", "EZPASS", "VIOLATION"]:
    g[f"{col}_PCT"] = (g[col] / g["TOTAL"] * 100).round(2)
g = g.rename(columns={"YR": "YEAR"})
save(g, "g2_payment_mix_by_year.csv", "Cash / E-ZPass / violation split per year")


# =================================================================
# GOAL 3 -- Busiest times, and what affects traffic.
# =================================================================

g = daily.groupby("YR", as_index=False).agg(
    TOTAL_VEHICLES=("TOTAL", "sum"),
    AVG_DAILY_VEHICLES=("TOTAL", "mean"),
    DAYS=("TOTAL", "size"))
g["AVG_DAILY_VEHICLES"] = g["AVG_DAILY_VEHICLES"].round(0)
g = g.rename(columns={"YR": "YEAR"})
save(g, "g3_traffic_by_year.csv", "Traffic per year")

# Seasonality: average day in each calendar month, across all years
g = daily.groupby(["MONTH", "MONTH_NAME"], as_index=False).agg(
    AVG_DAILY_VEHICLES=("TOTAL", "mean"),
    TOTAL_VEHICLES=("TOTAL", "sum"))
g["AVG_DAILY_VEHICLES"] = g["AVG_DAILY_VEHICLES"].round(0)
overall = daily["TOTAL"].mean()
g["VS_AVERAGE_PCT"] = ((g["AVG_DAILY_VEHICLES"] / overall - 1) * 100).round(1)
g = g.sort_values("MONTH")
save(g, "g3_traffic_by_month_seasonality.csv", "Seasonality by calendar month")

g = daily.groupby(["YR", "MONTH", "MONTH_NAME"], as_index=False)["TOTAL"].sum()
g = g.rename(columns={"YR": "YEAR", "TOTAL": "TOTAL_VEHICLES"})
save(g, "g3_traffic_by_year_month.csv", "Traffic per month over time")

g = daily.groupby("DAY_NAME", as_index=False).agg(
    AVG_DAILY_VEHICLES=("TOTAL", "mean"),
    TOTAL_VEHICLES=("TOTAL", "sum"))
g["AVG_DAILY_VEHICLES"] = g["AVG_DAILY_VEHICLES"].round(0)
g["VS_AVERAGE_PCT"] = ((g["AVG_DAILY_VEHICLES"] / overall - 1) * 100).round(1)
g["DAY_NAME"] = pd.Categorical(g["DAY_NAME"], DAY_ORDER, ordered=True)
g = g.sort_values("DAY_NAME").rename(columns={"DAY_NAME": "DAY_OF_WEEK"})
save(g, "g3_traffic_by_dayofweek.csv", "Traffic by day of week")

g = daily.groupby(["FAC_G2", "DAY_NAME"], as_index=False)["TOTAL"].mean()
g["TOTAL"] = g["TOTAL"].round(0)
g["DAY_NAME"] = pd.Categorical(g["DAY_NAME"], DAY_ORDER, ordered=True)
g = g.sort_values(["FAC_G2", "DAY_NAME"])
g = g.rename(columns={"FAC_G2": "FACILITY", "DAY_NAME": "DAY_OF_WEEK",
                      "TOTAL": "AVG_DAILY_VEHICLES"})
save(g, "g3_traffic_by_facility_dayofweek.csv", "Weekday pattern per facility")

# ---- hour of day, the finest interval in the data
g = hourly.groupby("HOUR", as_index=False).agg(
    AVG_VEHICLES_PER_HOUR=("TOTAL", "mean"),
    TOTAL_VEHICLES=("TOTAL", "sum"))
g["AVG_VEHICLES_PER_HOUR"] = g["AVG_VEHICLES_PER_HOUR"].round(0)
save(g, "g3_traffic_by_hour.csv", "Traffic by hour of day")

g = hourly.groupby(["FAC_G2", "HOUR"], as_index=False)["TOTAL"].mean()
g["TOTAL"] = g["TOTAL"].round(0)
g = g.rename(columns={"FAC_G2": "FACILITY", "TOTAL": "AVG_VEHICLES_PER_HOUR"})
save(g, "g3_traffic_by_facility_hour.csv", "Hourly profile per facility")

g = hourly.groupby(["DAY_NAME", "HOUR"], as_index=False)["TOTAL"].mean()
g["TOTAL"] = g["TOTAL"].round(0)
g["DAY_NAME"] = pd.Categorical(g["DAY_NAME"], DAY_ORDER, ordered=True)
g = g.sort_values(["DAY_NAME", "HOUR"])
g = g.rename(columns={"DAY_NAME": "DAY_OF_WEEK", "TOTAL": "AVG_VEHICLES_PER_HOUR"})
save(g, "g3_traffic_by_day_hour_heatmap.csv", "Day x hour heatmap source")

g = hourly.groupby("HOUR", as_index=False)[["VIOLATION", "TOTAL"]].sum()
g["VIOLATION_RATE_PCT"] = rate(g)
g = g.rename(columns={"VIOLATION": "VIOLATORS", "TOTAL": "TOTAL_VEHICLES"})
save(g, "g3_violation_rate_by_hour.csv", "Violation rate by hour (Goals 2+3)")

# ---- vehicle type, which Goal 3 asks about by name
VEH = ["AUTOS", "SMALL_T", "LARGE_T", "BUSES"]
g = daily.groupby("YR", as_index=False)[VEH + ["TOTAL"]].sum()
for col in VEH:
    g[f"{col}_PCT"] = (g[col] / g["TOTAL"] * 100).round(2)
g = g.rename(columns={"YR": "YEAR"})
save(g, "g3_vehicle_type_by_year.csv", "Vehicle mix per year")

g = daily.groupby("FAC_G2", as_index=False)[VEH + ["TOTAL"]].sum()
for col in VEH:
    g[f"{col}_PCT"] = (g[col] / g["TOTAL"] * 100).round(2)
g = g.rename(columns={"FAC_G2": "FACILITY"})
save(g, "g3_vehicle_type_by_facility.csv", "Vehicle mix per facility")

g = hourly.groupby("HOUR", as_index=False)[VEH + ["TOTAL"]].sum()
for col in VEH:
    g[f"{col}_PCT"] = (g[col] / g["TOTAL"] * 100).round(2)
save(g, "g3_vehicle_type_by_hour.csv", "Vehicle mix by hour -- shows the freight day")

CLASSES = [c for c in daily.columns if c.startswith("CLASS_")]
g = daily.groupby("FAC_G2", as_index=False)[CLASSES].sum()
g = g.rename(columns={"FAC_G2": "FACILITY"})
save(g, "g3_vehicle_class_by_facility.csv", "Toll class breakdown per facility")

# ---- holidays and NYC events
g = daily.groupby(["FAC_G2", "IS_HOLIDAY"], as_index=False)["TOTAL"].mean()
g["TOTAL"] = g["TOTAL"].round(0)
g["DAY_TYPE"] = g["IS_HOLIDAY"].map({0: "Ordinary day", 1: "Holiday"})
g = g.rename(columns={"FAC_G2": "FACILITY", "TOTAL": "AVG_DAILY_VEHICLES"})
save(g[["FACILITY", "DAY_TYPE", "AVG_DAILY_VEHICLES"]],
     "g3_holiday_effect.csv", "Holiday vs ordinary day")

g = daily.groupby(["FAC_G2", "IS_NYC_EVENT"], as_index=False)["TOTAL"].mean()
g["TOTAL"] = g["TOTAL"].round(0)
g["DAY_TYPE"] = g["IS_NYC_EVENT"].map({0: "No major event", 1: "NYC event day"})
g = g.rename(columns={"FAC_G2": "FACILITY", "TOTAL": "AVG_DAILY_VEHICLES"})
save(g[["FACILITY", "DAY_TYPE", "AVG_DAILY_VEHICLES"]],
     "g3_event_effect.csv", "NYC event day vs normal")

# ---- weather bands
d = daily.copy()
d["TEMP_BAND"] = pd.cut(d["TMAX"], [-100, 32, 50, 70, 85, 200],
                        labels=["Freezing (<32F)", "Cold (32-50)", "Mild (50-70)",
                                "Warm (70-85)", "Hot (85+)"])
g = d.groupby("TEMP_BAND", as_index=False, observed=True)["TOTAL"].mean()
g["TOTAL"] = g["TOTAL"].round(0)
g = g.rename(columns={"TOTAL": "AVG_DAILY_VEHICLES"})
save(g, "g3_traffic_by_temperature.csv", "Traffic by temperature band")

d["PRCP_BAND"] = pd.cut(d["PRCP"], [-0.01, 0.001, 0.25, 1.0, 100],
                        labels=["Dry", "Light rain", "Moderate rain", "Heavy rain"])
g = d.groupby("PRCP_BAND", as_index=False, observed=True)["TOTAL"].mean()
g["TOTAL"] = g["TOTAL"].round(0)
g = g.rename(columns={"TOTAL": "AVG_DAILY_VEHICLES"})
save(g, "g3_traffic_by_precipitation.csv", "Traffic by rainfall band")

d["SNOW_BAND"] = pd.cut(d["SNOW"], [-0.01, 0.001, 1.0, 100],
                        labels=["No snow", "Light snow", "Snow (1in+)"])
g = d.groupby("SNOW_BAND", as_index=False, observed=True)["TOTAL"].mean()
g["TOTAL"] = g["TOTAL"].round(0)
g = g.rename(columns={"TOTAL": "AVG_DAILY_VEHICLES"})
save(g, "g3_traffic_by_snow.csv", "Traffic by snowfall band")

# ---- the actual busiest and quietest days on record
g = (daily.groupby("DATE", as_index=False)["TOTAL"].sum()
     .sort_values("TOTAL", ascending=False).head(25))
g["DATE"] = g["DATE"].dt.date
g = g.rename(columns={"TOTAL": "SYSTEM_VEHICLES"})
save(g, "g3_busiest_days_top25.csv", "25 busiest days system-wide")

g = (daily.groupby("DATE", as_index=False)["TOTAL"].sum()
     .sort_values("TOTAL").head(25))
g["DATE"] = g["DATE"].dt.date
g = g.rename(columns={"TOTAL": "SYSTEM_VEHICLES"})
save(g, "g3_quietest_days_top25.csv", "25 quietest days system-wide")


# =================================================================
# GOALS 1, 4, 5 -- supporting tables for the dashboard
# =================================================================

g = daily.groupby(["FAC_G2", "YR"], as_index=False).agg(
    TOTAL_VEHICLES=("TOTAL", "sum"),
    AVG_DAILY_VEHICLES=("TOTAL", "mean"),
    AVG_LANES=("LANES_LOGGED", "mean"))
g["AVG_DAILY_VEHICLES"] = g["AVG_DAILY_VEHICLES"].round(0)
g["AVG_LANES"] = g["AVG_LANES"].round(1)
g = g.rename(columns={"FAC_G2": "FACILITY", "YR": "YEAR"})
save(g, "g1_facility_year_summary.csv", "Volume and lanes per facility per year")

# Goal 4: congestion pricing, Jan-May 2024 against Jan-May 2025
win = daily[(daily["MONTH"] <= 5) & (daily["YR"].isin([2024, 2025]))]
piv = win.pivot_table(index=["FAC_G2", "IN_CBD_ZONE"], columns="YR",
                      values="TOTAL", aggfunc="mean").reset_index()
piv.columns.name = None
piv = piv.rename(columns={"FAC_G2": "FACILITY", 2024: "AVG_DAILY_2024",
                          2025: "AVG_DAILY_2025"})
piv["CHANGE_PCT"] = ((piv["AVG_DAILY_2025"] / piv["AVG_DAILY_2024"] - 1) * 100).round(1)
piv["ZONE"] = piv["IN_CBD_ZONE"].map({1: "Inside congestion zone",
                                      0: "Outside congestion zone"})
piv["AVG_DAILY_2024"] = piv["AVG_DAILY_2024"].round(0)
piv["AVG_DAILY_2025"] = piv["AVG_DAILY_2025"].round(0)
piv = piv.sort_values("CHANGE_PCT")
save(piv[["FACILITY", "ZONE", "AVG_DAILY_2024", "AVG_DAILY_2025", "CHANGE_PCT"]],
     "g4_congestion_pricing_by_facility.csv", "Congestion pricing effect per facility")

zone = win.groupby(["IN_CBD_ZONE", "YR"], as_index=False)["TOTAL"].mean()
zone = zone.pivot(index="IN_CBD_ZONE", columns="YR", values="TOTAL").reset_index()
zone.columns.name = None
zone = zone.rename(columns={2024: "AVG_DAILY_2024", 2025: "AVG_DAILY_2025"})
zone["CHANGE_PCT"] = ((zone["AVG_DAILY_2025"] / zone["AVG_DAILY_2024"] - 1) * 100).round(1)
zone["ZONE"] = zone["IN_CBD_ZONE"].map({1: "Inside congestion zone",
                                        0: "Outside congestion zone"})
zone["AVG_DAILY_2024"] = zone["AVG_DAILY_2024"].round(0)
zone["AVG_DAILY_2025"] = zone["AVG_DAILY_2025"].round(0)
save(zone[["ZONE", "AVG_DAILY_2024", "AVG_DAILY_2025", "CHANGE_PCT"]],
     "g4_congestion_pricing_by_zone.csv", "Congestion pricing: in-zone vs outside")


# ---------------------------------------------------------------- report
print(f"\nWrote {len(written)} tables to {OUT_DIR.resolve()}\n")
for name, rows, note in written:
    print(f"  {name:48s} {rows:>7,} rows   {note}")
