import pandas as pd
import numpy as np



# ---------- BUS (already clean) ----------
bus = pd.read_csv("Bus_Biraj.csv")
bus["Start_Date"] = pd.to_datetime(bus["Start_Date"])
bus["End_Date"] = pd.to_datetime(bus["End_Date"])

