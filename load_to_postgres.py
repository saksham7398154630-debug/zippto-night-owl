import pandas as pd
from pathlib import Path
from getpass import getpass
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

password = getpass("Enter PostgreSQL password: ")

url = URL.create(
    drivername="postgresql+psycopg2",
    username="postgres",
    password=password,
    host="127.0.0.1",
    port=5433,
    database="zippto_night_owl"
)

engine = create_engine(url)
data_folder = Path("data/raw")

for file in data_folder.glob("*.csv"):
    table_name = file.stem
    print(f"\nLoading {file.name}...")

    df = pd.read_csv(file)

    df.to_sql(
        table_name,
        engine,
        if_exists="replace",
        index=False,
        chunksize=10000
    )

    print(f"Loaded {len(df)} rows into {table_name}")

print("\nDATABASE VERIFICATION")

with engine.connect() as connection:
    for file in data_folder.glob("*.csv"):
        table_name = file.stem
        result = connection.exec_driver_sql(
            f'SELECT COUNT(*) FROM "{table_name}"'
        )
        print(f"{table_name}: {result.scalar()} rows")

engine.dispose()
print("\nAll datasets loaded successfully!")
