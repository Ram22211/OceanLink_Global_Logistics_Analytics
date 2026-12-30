"""
run_pipeline.py - cleans all 10 tables, saves them (CSV + Excel), runs the integrity checks
and writes docs/data_quality_summary.xlsx.

Run from the project folder:   python scripts/run_pipeline.py
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import config
import cleaning
import data_quality


def main():
    started = time.time()
    for folder in (config.CLEAN_DIR, config.CLEAN_EXCEL_DIR, config.DOCS_DIR):
        folder.mkdir(parents=True, exist_ok=True)

    log = cleaning.DataQualityLog()
    t = {}
    # order matters: tables that other tables depend on are cleaned first
    t["Port_Master"] = cleaning.clean_ports(log)
    t["Carrier_Master"] = cleaning.clean_carriers(log)
    t["Customer_Master"] = cleaning.clean_customers(log)
    t["Container_Master"] = cleaning.clean_containers(log)
    t["Warehouse_Master"] = cleaning.clean_warehouses(log)
    t["Vessel_Schedule"] = cleaning.clean_vessels(log)
    t["Delivery_Tracking"] = cleaning.clean_tracking(log)
    t["Customs_Clearance"] = cleaning.clean_customs(log)
    t["Cost_Analysis"] = cleaning.clean_costs(log)
    t["Shipment_Details"] = cleaning.clean_shipments(log, t["Delivery_Tracking"], t["Vessel_Schedule"])

    for name, df in t.items():
        df.to_csv(config.CLEAN_DIR / f"{name}_clean.csv", index=False)
        df.to_excel(config.CLEAN_EXCEL_DIR / f"{name}_clean.xlsx", index=False)
        print(f"saved {name:<20} {len(df):>6} rows")

    checks = data_quality.integrity_checks(t)
    kpis = data_quality.kpi_snapshot(t)
    path = data_quality.write_report(log, checks, kpis)

    print("\nIntegrity problems found:", int(checks["Problem rows"].sum()))
    print(kpis.to_string(index=False))
    print(f"\nReport: {path}")
    print(f"Finished in {time.time() - started:.0f} seconds")


if __name__ == "__main__":
    main()
