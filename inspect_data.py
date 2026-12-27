
import pandas as pd
from pathlib import Path

data_folder = Path("data/raw")

for file in data_folder.glob("*.csv"):
    print("\n" + "=" * 60)
    print("FILE:", file.name)

    df = pd.read_csv(file)

    print("Rows and Columns:", df.shape)

    print("\nColumn Names:")
    print(df.columns.tolist())

    print("\nData Types:")
    print(df.dtypes)

    print("\nFirst 3 Rows:")
    print(df.head(3).to_string(index=False))
