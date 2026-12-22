"""
STEP 0: Download the official dataset and save each sheet as a clean CSV.
Source: Maven Analytics "Manufacturing Downtime" (public domain).
Run:  python get_data.py
"""
import io
import zipfile
import urllib.request
from pathlib import Path

import pandas as pd

URL = "https://maven-datasets.s3.amazonaws.com/Manufacturing+Downtime/Manufacturing+Downtime.zip"
RAW = Path("raw")
RAW.mkdir(exist_ok=True)

# 1. Download the zip file into memory
print("Downloading official data...")
data = urllib.request.urlopen(URL).read()

# 2. Open the zip and save the Excel file inside it, untouched, in raw/
with zipfile.ZipFile(io.BytesIO(data)) as z:
    z.extractall(RAW)
excel = RAW / "Manufacturing_Line_Productivity.xlsx"

# 3. Save each sheet as its own CSV (normal commas this time)
sheets = pd.read_excel(excel, sheet_name=None)
names = {
    "Line productivity": "line_productivity.csv",
    "Products": "products.csv",
    "Downtime factors": "downtime_factors.csv",
    "Line downtime": "line_downtime.csv",
}
for sheet, file in names.items():
    sheets[sheet].to_csv(RAW / file, index=False)
    print(f"  saved raw/{file}  ({len(sheets[sheet])} rows)")

print("Done. Batches:", len(sheets["Line productivity"]))
