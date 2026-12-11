"""
Holiday + NYC Events Calendar (2013-2025)

This needs no internet access - the 'holidays' Python package already contains
the exact federal and NY state holiday rules, and the recurring NYC events
below follow fixed calendar rules (e.g. "first Sunday in November").

Install once: pip install holidays
"""

import pandas as pd
import holidays

YEARS = range(2013, 2026)

# ---------------------------------------------------------------
# PART 1: Federal + NY State holidays
# ---------------------------------------------------------------
ny_holidays = holidays.US(years=YEARS, subdiv="NY")

rows = []
for date, name in ny_holidays.items():
    rows.append({"Date": date, "Event_Name": name, "Event_Type": "Holiday", "Note": ""})

# ---------------------------------------------------------------
# PART 2: Recurring major NYC events known to affect traffic
# Each follows a fixed calendar rule, so exact dates can be computed per year.
# ---------------------------------------------------------------
for year in YEARS:
    # NYC Marathon - first Sunday in November
    nov1 = pd.Timestamp(year, 11, 1)
    marathon = nov1 + pd.Timedelta(days=(6 - nov1.dayofweek) % 7)
    marathon_note = "Cancelled - no in-person race in 2020 due to COVID-19" if year == 2020 else ""
    rows.append({"Date": marathon.date(), "Event_Name": "NYC Marathon", "Event_Type": "NYC_Event", "Note": marathon_note})

    # Macy's Thanksgiving Day Parade - same day as Thanksgiving (4th Thursday in November)
    thanksgiving = [d for d, n in ny_holidays.items() if n == "Thanksgiving Day" and d.year == year]
    if thanksgiving:
        rows.append({"Date": thanksgiving[0], "Event_Name": "Thanksgiving Day Parade", "Event_Type": "NYC_Event", "Note": ""})

    # Times Square New Year's Eve
    rows.append({"Date": pd.Timestamp(year, 12, 31).date(), "Event_Name": "Times Square NYE", "Event_Type": "NYC_Event", "Note": ""})

    # NYC Pride March - last Sunday in June
    june30 = pd.Timestamp(year, 6, 30)
    pride = june30 - pd.Timedelta(days=june30.dayofweek + 1 if june30.dayofweek != 6 else 0)
    pride_note = "Virtual event only - no physical march in 2020 due to COVID-19" if year == 2020 else ""
    rows.append({"Date": pride.date(), "Event_Name": "NYC Pride March", "Event_Type": "NYC_Event", "Note": pride_note})

# ---------------------------------------------------------------
# COMBINE + SAVE
# ---------------------------------------------------------------
df = pd.DataFrame(rows).sort_values("Date").reset_index(drop=True)
df["Date"] = pd.to_datetime(df["Date"])

print("Total calendar entries:", len(df))
print("\nBy type:\n", df["Event_Type"].value_counts())
print("\nFirst 10 rows:\n", df.head(10).to_string(index=False))

print("\n2020 exceptions flagged:")
print(df.loc[df["Note"] != "", ["Date", "Event_Name", "Note"]].to_string(index=False))

df.to_csv("holidays_events.csv", index=False)
print("\nSaved holidays_events.csv")