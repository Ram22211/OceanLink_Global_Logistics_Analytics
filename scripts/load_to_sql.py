"""
load_to_sql.py - loads the clean CSV files into SQL Server (OceanLinkDB), parent tables first.

Run after run_pipeline.py and after sql/01_create_tables.sql has been executed:
    python scripts/load_to_sql.py
"""
import sys
import warnings
from pathlib import Path
from urllib.parse import quote_plus

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SAWarning

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config

warnings.filterwarnings("ignore", category=SAWarning)

# (table, date columns, whole-number columns that can contain gaps)
LOADS = [
    ("Port_Master", [], []),
    ("Carrier_Master", [], []),
    ("Customer_Master", [], []),
    ("Container_Master", [], []),
    ("Warehouse_Master", [], []),
    ("Vessel_Schedule", ["Departure_Date", "Arrival_Date"], ["Voyage_Days"]),
    ("Shipment_Details", ["Shipment_Date", "Expected_Delivery_Date", "Actual_Delivery_Date"],
     ["Transit_Days", "Delay_Days"]),
    ("Delivery_Tracking", ["Event_Date"], []),
    ("Customs_Clearance", ["Clearance_Date"], []),
    ("Cost_Analysis", [], []),
]


def make_engine():
    conn_str = (f"DRIVER={{{config.ODBC_DRIVER}}};SERVER={config.SQL_SERVER};DATABASE={config.SQL_DATABASE};"
                "Trusted_Connection=yes;TrustServerCertificate=yes;")
    return create_engine("mssql+pyodbc:///?odbc_connect=" + quote_plus(conn_str), fast_executemany=True)


def main():
    engine = make_engine()
    with engine.begin() as conn:                      # empty children first
        for table, _, _ in reversed(LOADS):
            conn.execute(text(f"DELETE FROM dbo.{table}"))
    for table, dates, ints in LOADS:
        df = pd.read_csv(config.CLEAN_DIR / f"{table}_clean.csv", parse_dates=dates)
        for col in ints:
            df[col] = df[col].astype("Int64")
        df.to_sql(table, engine, schema="dbo", if_exists="append", index=False, chunksize=2000)
        print(f"{table:<20} loaded {len(df):>6} rows")


if __name__ == "__main__":
    main()
