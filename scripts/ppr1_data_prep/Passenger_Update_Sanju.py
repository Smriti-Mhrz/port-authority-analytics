import pandas as pd
import numpy as np


# ---------- PASSENGER ----------
pax = pd.read_csv("Passenger_Sanju.csv")
print("Passenger raw rows:", len(pax))
before = len(pax)
pax = pax.dropna(subset=["Start_Date", "End_Date", "Carrier"]).copy()
print("Dropped blank/corrupted rows:", before - len(pax))

pax["Carrier"] = pax["Carrier"].str.strip()
pax["Carrier"] = pax["Carrier"].replace({"NJ Transit": "NJTransit", "C & J Bus Lines": "C&J Bus Lines"})
print("Carriers after standardizing (should be 12):", len(pax["Carrier"].unique()))

pax["Start_Date"] = pd.to_datetime(pax["Start_Date"])
pax["End_Date"] = pd.to_datetime(pax["End_Date"])
dupes = pax.duplicated().sum()
pax = pax.drop_duplicates()
print("Exact duplicates removed:", dupes)
print("Passenger rows after cleaning:", len(pax), "(expected 2784)\n")
pax.to_csv("passenger_clean.csv", index=False)

