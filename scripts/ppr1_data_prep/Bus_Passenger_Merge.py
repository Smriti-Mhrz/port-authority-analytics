"""
Merge the cleaned Bus and Passenger files into one ridership dataset.

Bus and Passenger have the exact same structure (same 4 columns, same
232 weekly reporting periods, same 12 carriers), so they are stacked
together (not joined side-by-side) with a new column showing which
file each row came from.
"""

import pandas as pd

bus = pd.read_csv("Bus_Biraj.csv")
pax = pd.read_csv("passenger_clean.csv")

# keep only the 4 shared columns, in the same order, for both files
bus = bus[["Start_Date", "End_Date", "Carrier", "Volume"]].copy()
pax = pax[["Start_Date", "End_Date", "Carrier", "Volume"]].copy()

# IMPORTANT: convert both to real dates before combining. Without this,
# Bus's dates ("1/1/2024") and Passenger's dates ("2020-12-07") are just
# different-looking text, so the same calendar week would count as two
# different weeks once combined.
bus["Start_Date"] = pd.to_datetime(bus["Start_Date"])
bus["End_Date"] = pd.to_datetime(bus["End_Date"])
pax["Start_Date"] = pd.to_datetime(pax["Start_Date"])
pax["End_Date"] = pd.to_datetime(pax["End_Date"])

bus["Source_Type"] = "Bus"
pax["Source_Type"] = "Passenger"

ridership = pd.concat([bus, pax], ignore_index=True)

# check: every week should have exactly 12 Bus rows and 12 Passenger rows
check = ridership.groupby(["Start_Date", "Source_Type"]).size()
bad = check[check != 12]
print("Weeks with != 12 carrier rows (should be none):")
print(bad if len(bad) else "  none - all good")

ridership.to_csv("ridership_clean.csv", index=False)
print("Saved ridership_clean.csv -", len(ridership), "rows")