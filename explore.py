import pandas as pd

files = [
    "line-productivity.csv",
    "products.csv",
    "line-downtime.csv",
    "downtime-factors.csv",
]

for name in files:
    df = pd.read_csv("data/" + name)
    print("=" * 60)
    print("FILE:", name)
    print("Rows, Columns:", df.shape)
    print("Column names:", list(df.columns))
    print(df.head())