"""
data_quality.py - integrity checks across the clean tables and the data quality summary report.
"""
import pandas as pd

import config


def integrity_checks(t):
    """t = dict of clean tables. Every orphan count should be 0."""
    ship = t["Shipment_Details"]
    checks = [
        ("Shipment -> Customer", ship["Customer_ID"], t["Customer_Master"]["Customer_ID"]),
        ("Shipment -> Container", ship["Container_ID"], t["Container_Master"]["Container_ID"]),
        ("Shipment -> Carrier", ship["Carrier_ID"], t["Carrier_Master"]["Carrier_ID"]),
        ("Shipment -> Origin port", ship["Origin_Port_ID"], t["Port_Master"]["Port_ID"]),
        ("Shipment -> Destination port", ship["Destination_Port_ID"], t["Port_Master"]["Port_ID"]),
        ("Shipment -> Voyage", ship["Voyage_ID"], t["Vessel_Schedule"]["Voyage_ID"]),
        ("Voyage -> Carrier", t["Vessel_Schedule"]["Carrier_ID"], t["Carrier_Master"]["Carrier_ID"]),
        ("Voyage -> Origin port", t["Vessel_Schedule"]["Origin_Port_ID"], t["Port_Master"]["Port_ID"]),
        ("Voyage -> Destination port", t["Vessel_Schedule"]["Destination_Port_ID"], t["Port_Master"]["Port_ID"]),
        ("Tracking -> Shipment", t["Delivery_Tracking"]["Shipment_ID"], ship["Shipment_ID"]),
        ("Customs -> Shipment", t["Customs_Clearance"]["Shipment_ID"], ship["Shipment_ID"]),
        ("Cost -> Shipment", t["Cost_Analysis"]["Shipment_ID"], ship["Shipment_ID"]),
    ]
    rows = [{"Check": name, "Orphan rows": int((~child.isin(parent)).sum())} for name, child, parent in checks]
    port_rows = t["Delivery_Tracking"].loc[t["Delivery_Tracking"]["Location_Type"] == "Port", "Current_Location"]
    rows.append({"Check": "Tracking location (ports) -> Port",
                 "Orphan rows": int((~port_rows.isin(t["Port_Master"]["Port_ID"])).sum())})
    rows.append({"Check": "Shipments without customs record",
                 "Orphan rows": int((~ship["Shipment_ID"].isin(t["Customs_Clearance"]["Shipment_ID"])).sum())})
    rows.append({"Check": "Shipments without cost record",
                 "Orphan rows": int((~ship["Shipment_ID"].isin(t["Cost_Analysis"]["Shipment_ID"])).sum())})
    rows.append({"Check": "Shipments without exactly 3 tracking rows",
                 "Orphan rows": int((t["Delivery_Tracking"].groupby("Shipment_ID").size() != 3).sum())})
    keys = [("Port_Master", "Port_ID"), ("Carrier_Master", "Carrier_ID"), ("Customer_Master", "Customer_ID"),
            ("Container_Master", "Container_ID"), ("Warehouse_Master", "Warehouse_ID"),
            ("Vessel_Schedule", "Voyage_ID"), ("Shipment_Details", "Shipment_ID"),
            ("Delivery_Tracking", "Tracking_ID"), ("Customs_Clearance", "Clearance_ID"),
            ("Cost_Analysis", "Cost_ID")]
    for table, col in keys:
        rows.append({"Check": f"{table}: duplicate {col}", "Orphan rows": int(t[table][col].duplicated().sum())})
    return pd.DataFrame(rows).rename(columns={"Orphan rows": "Problem rows"})


def kpi_snapshot(t):
    """Headline numbers, so a re-run can be compared with the dashboards."""
    s = t["Shipment_Details"]
    done = s["On_Time"].notna()
    return pd.DataFrame([
        ("Total shipments", len(s)),
        ("Completed deliveries", int(done.sum())),
        ("On-time %", round(100 * (s["On_Time"] == "On Time").sum() / done.sum(), 1)),
        ("Delayed status % of completed", round(100 * (s["Shipment_Status"] == "Delayed").sum() / done.sum(), 1)),
        ("Average transit days", round(s["Transit_Days"].mean(), 1)),
        ("Shipments with unknown customs cost", int(t["Cost_Analysis"]["Customs_Cost_Missing"].sum())),
    ], columns=["Measure", "Value"])


def write_report(log, checks, kpis, path=None):
    path = path or config.DOCS_DIR / "data_quality_summary.xlsx"
    summary = pd.DataFrame(log.tables)
    issues = pd.DataFrame(log.issues)
    issues = issues[issues["Rows affected"] > 0] if len(issues) else issues
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        summary.to_excel(writer, sheet_name="Summary", index=False)
        issues.to_excel(writer, sheet_name="Issues handled", index=False)
        checks.to_excel(writer, sheet_name="Integrity checks", index=False)
        kpis.to_excel(writer, sheet_name="Headline numbers", index=False)
        for ws in writer.book.worksheets:
            for column in ws.columns:
                width = max(len(str(c.value)) if c.value is not None else 0 for c in column)
                ws.column_dimensions[column[0].column_letter].width = min(width + 2, 90)
            ws.freeze_panes = "A2"
    return path
