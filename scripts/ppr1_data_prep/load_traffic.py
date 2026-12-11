import pandas as pd

FILE_PATH = "All Recorded Traffic.txt"

df = pd.read_csv(
    FILE_PATH,
    sep="\t",
    encoding="utf-8-sig",   # strips the BOM so the first column reads as "DAY", not "\ufeffDAY"
    na_values=["NULL"],
)

# Clean up column names: "CLASS 1" -> "CLASS_1", strip stray whitespace
df.columns = df.columns.str.strip().str.replace(" ", "_")

# Reduce memory footprint — repeated text columns become much smaller as category dtype
category_cols = ["FAC", "LANE", "FAC_B", "FAC_G", "FAC_G2", "DAY_NAME", "LANEMODE"]
for col in category_cols:
    if col in df.columns:
        df[col] = df[col].astype("category")

# Parse DATE properly (format is consistently "YYYY-MM-DD 00:00:00.000")
df["DATE"] = pd.to_datetime(df["DATE"], format="%Y-%m-%d %H:%M:%S.%f", errors="coerce")

print("Shape (rows, columns):", df.shape)
print()
print("Column dtypes:")
print(df.dtypes)
print()
print("Missing values per column:")
print(df.isnull().sum())
print()
print("Memory usage:")
print(df.memory_usage(deep=True).sum() / (1024 ** 2), "MB")
print()
print("First 5 rows:")
print(df.head())
print()
print("Unique facilities (FAC_B):")
print(df["FAC_B"].unique())
