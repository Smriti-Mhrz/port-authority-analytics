"""
Facility Mobility Speeds dataset - Cleaning + EDA (simple version)

How to run:
  1. Put this file in the same folder as "Facility Mobility Speeds.txt"
  2. pip install pandas matplotlib
  3. python speed_analysis.py

Results (tables, charts, samples, clean data) are saved in a folder called "output".
"""

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # save charts as image files
import matplotlib.pyplot as plt

FILE = "Facility Mobility Speeds.txt"
os.makedirs("output", exist_ok=True)


def title(text):
    print("\n" + "=" * 60 + "\n" + text + "\n" + "=" * 60)


# ---------------------------------------------------------------
# STEP 1: LOAD THE DATA
# ---------------------------------------------------------------
title("STEP 1: LOAD")
df = pd.read_csv(FILE, sep="\t", encoding="utf-8-sig")
df.columns = df.columns.str.strip()
df["Month_Year"] = pd.to_datetime(df["Month_Year"])

print("Rows:", len(df), "| Columns:", df.shape[1])
print("Date range:", df["Month_Year"].min().date(), "to", df["Month_Year"].max().date())
print("Facilities:", sorted(df["Facility"].unique()))
print("\nData types:\n", df.dtypes)


# ---------------------------------------------------------------
# STEP 2: CHECK DATA QUALITY (we only look here, nothing is changed)
# ---------------------------------------------------------------
title("STEP 2: DATA QUALITY CHECKS")

print("Missing values:\n", df.isnull().sum())
print("\nExact duplicate rows:", df.duplicated().sum())
print("Duplicate Facility+Month_Year+Direction keys:",
      df.duplicated(subset=["Facility", "Month_Year", "Direction"]).sum())

off = df["Month_Year"].dt.day != 1
print("\nRows not dated on the 1st of the month:", off.sum())
if off.any():
    print(df.loc[off, ["Facility", "Month_Year", "Direction"]].to_string(index=False))

print("\nFreeflow should be one constant value per Facility+Direction (count of distinct values found):")
print(df.groupby(["Facility", "Direction"])["Freeflow"].nunique().to_string())

df["Delta_check"] = (df["Avg_Speed"] - df["Freeflow"]).round(1)
mismatch = (df["Delta_check"] - df["Delta"]).abs() > 0.15
print("\nRows where Delta does not match (Avg_Speed - Freeflow):", mismatch.sum())
if mismatch.any():
    print(df.loc[mismatch, ["Facility", "Month_Year", "Direction", "Freeflow", "Avg_Speed", "Delta"]].to_string(index=False))


# ---------------------------------------------------------------
# STEP 3: CLEAN THE DATA
# ---------------------------------------------------------------
title("STEP 3: CLEANING")

# 3a. remove exact duplicate rows
before = len(df)
df = df.drop_duplicates().copy()
print("Duplicate rows removed:", before - len(df))

# 3b. Fix: date should always be the 1st of the month (matches every other row)
fix1 = df["Month_Year"].dt.day != 1
print("Fix 1 - rows moved to the 1st of their month:", fix1.sum())
df.loc[fix1, "Month_Year"] = df.loc[fix1, "Month_Year"].dt.to_period("M").dt.to_timestamp()

# 3c. Fix: Freeflow must be one constant value per Facility+Direction - use the most common value
for (fac, dr), group in df.groupby(["Facility", "Direction"]):
    vals = group["Freeflow"].value_counts()
    if len(vals) > 1:
        correct_value = vals.idxmax()
        print(f"Fix 2 - {fac} {dr}: Freeflow values found {dict(vals)} -> using {correct_value} "
              f"(most common). ASSUMPTION: confirm with client which value is correct.")
        df.loc[(df["Facility"] == fac) & (df["Direction"] == dr), "Freeflow"] = correct_value

# 3d. Fix: rows where Avg_Speed exactly equals Freeflow look like a system default, not a real reading.
#     Delta still holds the real-looking number for these rows, so rebuild Avg_Speed from Freeflow + Delta.
suspect = np.isclose(df["Avg_Speed"], df["Freeflow"])
print("Fix 3 - rows where Avg_Speed equals Freeflow exactly (repaired using Delta):", suspect.sum())
df.loc[suspect, "Avg_Speed"] = (df.loc[suspect, "Freeflow"] + df.loc[suspect, "Delta"]).round(1)

# 3e. Recompute Delta fresh now that Freeflow/Avg_Speed are both fixed
df["Delta"] = (df["Avg_Speed"] - df["Freeflow"]).round(1)
df = df.drop(columns=["Delta_check"])

print("Rows after cleaning:", len(df))


# ---------------------------------------------------------------
# STEP 4: EDA (descriptive statistics, correlation, charts)
# ---------------------------------------------------------------
title("STEP 4: EDA")

num_cols = ["Freeflow", "Avg_Speed", "Delta"]
stats = df[num_cols].agg(["mean", "median", "var", "std", "min", "max"]).T
stats["mode"] = [df[c].mode()[0] for c in num_cols]
stats["range"] = stats["max"] - stats["min"]
stats = stats.rename(columns={"var": "variance", "std": "std_dev"}).round(2)
print(stats)
stats.to_csv("output/descriptive_stats_speed.csv")

corr = df[num_cols].corr().round(2)
print("\nCorrelation matrix:\n", corr)
corr.to_csv("output/correlation_matrix_speed.csv")

plt.figure(figsize=(6, 5))
plt.imshow(corr, cmap="coolwarm", vmin=-1, vmax=1)
plt.xticks(range(len(num_cols)), num_cols)
plt.yticks(range(len(num_cols)), num_cols)
plt.colorbar()
plt.title("Correlation matrix - Speed")
plt.tight_layout()
plt.savefig("output/chart_correlation_speed.png")
plt.close()

plt.figure(figsize=(8, 5))
df.groupby("Facility")["Avg_Speed"].mean().sort_values().plot(kind="bar")
plt.title("Average speed by facility (EB + WB combined)")
plt.ylabel("mph")
plt.tight_layout()
plt.savefig("output/chart_avg_speed_by_facility.png")
plt.close()

plt.figure(figsize=(9, 5))
df.groupby(["Month_Year", "Facility"])["Avg_Speed"].mean().unstack().plot(marker="o", ax=plt.gca())
plt.title("Average speed over time by facility")
plt.ylabel("mph")
plt.tight_layout()
plt.savefig("output/chart_speed_over_time.png")
plt.close()
print("\nCharts saved in the output folder.")


# ---------------------------------------------------------------
# STEP 5: SAMPLING
# ---------------------------------------------------------------
title("STEP 5: SAMPLING")

# NOTE: Speed only has 192 rows, unlike Traffic's 5.38 million.
# A 1% sample (like Traffic used) would only be ~2 rows - too small to be meaningful.
# A 20% sample is used instead so each facility is still represented. Document this
# reasoning in the report so the differing sample rates look intentional, not inconsistent.
SAMPLE_FRAC = 0.20

simple_sample = df.sample(frac=SAMPLE_FRAC, random_state=42)
stratified_sample = df.groupby("Facility", group_keys=False).sample(frac=SAMPLE_FRAC, random_state=42)

simple_sample.to_csv("output/sample_simple_random_speed.csv", index=False)
stratified_sample.to_csv("output/sample_stratified_speed.csv", index=False)

print(f"Simple random sample ({SAMPLE_FRAC:.0%}):", len(simple_sample), "rows")
print(f"Stratified sample by Facility ({SAMPLE_FRAC:.0%}):", len(stratified_sample), "rows")
print("Mean Avg_Speed -> full:", round(df["Avg_Speed"].mean(), 2),
      "| simple:", round(simple_sample["Avg_Speed"].mean(), 2),
      "| stratified:", round(stratified_sample["Avg_Speed"].mean(), 2))


# ---------------------------------------------------------------
# STEP 6: SAVE THE CLEAN SPEED DATA AS A CSV
# ---------------------------------------------------------------
title("STEP 6: SAVE")
df.to_csv("speed_clean.csv", index=False)
print("speed_clean.csv -", len(df), "rows")

title("DONE")