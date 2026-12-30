"""
cleaning.py - one cleaning function per table.

Every function takes the raw data (read from data/raw), applies the documented rules,
and returns the clean DataFrame. Each rule that changes data is recorded in the
DataQualityLog, which feeds the data quality summary report.
"""
import pandas as pd

import config


class DataQualityLog:
    """Collects table summaries and the list of issues fixed or flagged."""

    def __init__(self):
        self.tables = []
        self.issues = []

    def issue(self, table, issue, rows, action):
        self.issues.append({"Table": table, "Issue": issue, "Rows affected": int(rows), "Action": action})

    def table(self, name, raw, clean, flag_columns=(), renamed=None):
        raw = raw.rename(columns=renamed or {})
        raw_missing = int(raw.isna().sum().sum())
        shared = [c for c in clean.columns if c in raw.columns]
        self.tables.append({
            "Table": name,
            "Rows before": len(raw),
            "Rows after": len(clean),
            "Rows removed (negative = added)": len(raw) - len(clean),
            "Missing values before": raw_missing,
            "Missing values after (same columns)": int(clean[shared].isna().sum().sum()),
            "Columns before": raw.shape[1],
            "Columns after": clean.shape[1],
            "Flag columns added": ", ".join(flag_columns),
        })


def read_raw(name):
    return pd.read_excel(config.RAW_DIR / config.RAW_FILES[name])


def trim_text(df):
    """Remove leading and trailing spaces in text columns (use only on tables without mixed-type columns)."""
    df = df.copy()
    for col in df.columns:
        if pd.api.types.is_string_dtype(df[col]):
            df[col] = df[col].str.strip()
    return df


def split_location(df, column, log, table):
    """'City, Country' -> City and Country columns, with consistent country names."""
    parts = df[column].str.split(", ", n=1, expand=True)
    df["City"] = parts[0]
    df["Country"] = parts[1]
    return df


# ---------------------------------------------------------------- lookup tables
def clean_ports(log):
    raw = read_raw("Port_Master")
    ports = raw.copy()
    ports["Port_Source"] = "Original"
    new = pd.DataFrame(config.NEW_PORTS, columns=["Port_ID", "Port_Name", "Country"])
    new["Port_Type"] = "Seaport"
    new["Port_Status"] = "Active"
    new["Port_Source"] = "Added from shipment data"
    ports = pd.concat([ports, new], ignore_index=True)
    log.issue("Port_Master", "Port codes used in shipments and vessels were missing from Port_Master",
              len(new), "Added as new ports (names to be verified against UN/LOCODE)")
    log.issue("Port_Master", "Alternative port codes for ports already in Port_Master (SADMM, VNHCM)",
              len(config.PORT_ALIAS), "Mapped to the existing codes (SARUH, VNSGN) in the other tables")
    assert ports["Port_ID"].is_unique
    log.table("Port_Master", raw, ports, ["Port_Source"])
    return ports


def clean_carriers(log):
    raw = read_raw("Carrier_Master")
    carriers = trim_text(raw)
    log.table("Carrier_Master", raw, carriers)
    return carriers


def clean_customers(log):
    raw = read_raw("Customer_Master")
    customers = trim_text(raw)
    customers = split_location(customers, "Customer_Location", log, "Customer_Master")
    customers["Country"] = customers["Country"].replace(config.COUNTRY_FIX)
    customers = customers.drop(columns="Customer_Location")
    log.issue("Customer_Master", "City and country combined in one column; country names differ from Port_Master",
              len(customers), "Split into City and Country, full country names used")
    log.table("Customer_Master", raw, customers, ["City", "Country"])
    return customers


def clean_containers(log):
    raw = read_raw("Container_Master")
    containers = trim_text(raw)
    log.table("Container_Master", raw, containers)
    return containers


def clean_warehouses(log):
    raw = read_raw("Warehouse_Master")
    wh = trim_text(raw)
    wh = split_location(wh, "Warehouse_Location", log, "Warehouse_Master")
    no_country = wh["Country"].isna()
    wh.loc[wh["City"] == "Singapore", "Country"] = "Singapore"
    wh.loc[wh["City"] == "Hong Kong", "Country"] = "Hong Kong SAR"
    wh["Country"] = wh["Country"].replace(config.COUNTRY_FIX)
    wh = wh.drop(columns="Warehouse_Location")
    log.issue("Warehouse_Master", "City and country combined in one column", len(wh), "Split into City and Country")
    log.issue("Warehouse_Master", "Location without a country (Singapore, Hong Kong)", no_country.sum(),
              "Country filled from the city")
    log.table("Warehouse_Master", raw, wh, ["City", "Country"])
    return wh


# ---------------------------------------------------------------- transaction tables
def clean_vessels(log, today=None):
    raw = read_raw("Vessel_Schedule")
    v = trim_text(raw)
    v.insert(0, "Voyage_ID", ["VYG{:05d}".format(i) for i in range(1, len(v) + 1)])
    v["Departure_Date"] = pd.to_datetime(v["Departure_Date"])
    v["Arrival_Date"] = pd.to_datetime(v["Arrival_Date"])
    v["Origin_Port_ID"] = v["Origin_Port_ID"].replace(config.PORT_ALIAS)
    v["Destination_Port_ID"] = v["Destination_Port_ID"].replace(config.PORT_ALIAS)
    v["Voyage_Days"] = (v["Arrival_Date"] - v["Departure_Date"]).dt.days

    today = today or pd.Timestamp.today().normalize()
    stale_sched = (v["Vessel_Status"] == "Scheduled") & (v["Departure_Date"] < today)
    stale_dep = (v["Vessel_Status"] == "Departed") & (v["Arrival_Date"] < today)
    v["Status_Stale"] = stale_sched | stale_dep
    key = ["Vessel_ID", "Carrier_ID", "Origin_Port_ID", "Destination_Port_ID"]
    v["Ambiguous_Route"] = v.groupby(key)["Voyage_ID"].transform("size") > 1

    log.issue("Vessel_Schedule", "No unique voyage key (Vessel_ID repeats)", len(v), "Added Voyage_ID")
    log.issue("Vessel_Schedule", "Dates stored as text", len(v), "Converted to dates")
    log.issue("Vessel_Schedule", "Status out of date (Scheduled or Departed but dates already passed)",
              v["Status_Stale"].sum(), "Flagged in Status_Stale, status not changed")
    log.issue("Vessel_Schedule", "Same vessel, carrier and route has more than one voyage",
              v["Ambiguous_Route"].sum(), "Flagged in Ambiguous_Route; shipment link uses the closest departure")
    log.table("Vessel_Schedule", raw, v, ["Voyage_ID", "Voyage_Days", "Status_Stale", "Ambiguous_Route"])
    return v


def clean_tracking(log):
    raw = read_raw("Delivery_Tracking")
    t = trim_text(raw)
    t = t.sort_values("Tracking_ID")
    t = t.groupby("Shipment_ID").head(config.TRACKING_STEPS)
    log.issue("Delivery_Tracking", "Shipments with two sets of tracking rows (duplicates of repeated shipments)",
              len(raw) - len(t), "Kept the first (original) set of rows per shipment")

    t = t.rename(columns={"Delivery_Date": "Event_Date"})
    t["Current_Location"] = t["Current_Location"].replace(config.PORT_ALIAS)
    t["Location_Type"] = t["Current_Location"].isin(config.HUBS).map({True: "Hub", False: "Port"})

    t = t.sort_values(["Shipment_ID", "Tracking_ID"])
    t["Event_Date_Missing"] = t["Event_Date"].isna() & (t["Delivery_Status"] != "Cancelled")
    previous = t.groupby("Shipment_ID")["Event_Date"].shift()
    t["Date_Out_Of_Order"] = t["Event_Date"] < previous

    log.issue("Delivery_Tracking", "Missing event date on a step that is not Cancelled",
              t["Event_Date_Missing"].sum(), "Left blank, flagged in Event_Date_Missing")
    log.issue("Delivery_Tracking", "Event date earlier than the previous step",
              t["Date_Out_Of_Order"].sum(), "Flagged in Date_Out_Of_Order")
    log.issue("Delivery_Tracking", "Current_Location mixes ports and hubs", (t["Location_Type"] == "Hub").sum(),
              "Added Location_Type (Port or Hub)")
    log.table("Delivery_Tracking", raw, t,
              ["Location_Type", "Event_Date_Missing", "Date_Out_Of_Order"],
              renamed={"Delivery_Date": "Event_Date"})
    return t.reset_index(drop=True)


def clean_costs(log):
    raw = read_raw("Cost_Analysis")
    c = trim_text(raw).sort_values("Cost_ID")
    c = c.drop_duplicates("Shipment_ID", keep="first")
    log.issue("Cost_Analysis", "Shipments with two cost rows", len(raw) - len(c),
              "Kept the lower Cost_ID (assumption: data cannot show which row is right)")
    zero = c["Customs_Cost"] == 0
    c["Customs_Cost_Missing"] = zero
    c.loc[zero, "Customs_Cost"] = pd.NA
    c["Customs_Cost"] = c["Customs_Cost"].astype("float64")
    log.issue("Cost_Analysis", "Zero used where the customs cost is unknown; total understated",
              zero.sum(), "Customs_Cost set to blank, flagged in Customs_Cost_Missing")
    log.table("Cost_Analysis", raw, c, ["Customs_Cost_Missing"])
    return c.sort_values("Cost_ID").reset_index(drop=True)


def clean_customs(log):
    raw = read_raw("Customs_Clearance")
    cu = trim_text(raw)
    cost_ref = read_raw("Cost_Analysis")[["Shipment_ID", "Customs_Cost"]].drop_duplicates("Shipment_ID")
    cu = cu.merge(cost_ref, on="Shipment_ID", how="left")
    cu["Fee_Matches_Cost"] = (cu["Customs_Fee"] - cu["Customs_Cost"]).abs() < config.FEE_TOLERANCE
    cu = cu.sort_values(["Shipment_ID", "Fee_Matches_Cost", "Clearance_ID"], ascending=[True, False, True])
    cu = cu.drop_duplicates("Shipment_ID", keep="first")
    log.issue("Customs_Clearance", "Shipments with two clearance rows", len(raw) - len(cu),
              "Kept the row whose fee agrees with Cost_Analysis (lower Clearance_ID on ties)")
    cu["Fee_Missing"] = cu["Customs_Fee"].isna()
    cu["Clearance_Date_Missing"] = cu["Clearance_Date"].isna() & (cu["Clearance_Status"] != "Pending")
    log.issue("Customs_Clearance", "Missing customs fee", cu["Fee_Missing"].sum(),
              "Left blank, flagged in Fee_Missing (cost data holds a zero placeholder, so cannot be filled)")
    log.issue("Customs_Clearance", "Missing clearance date although not Pending", cu["Clearance_Date_Missing"].sum(),
              "Left blank, flagged in Clearance_Date_Missing")
    cu = cu.drop(columns=["Customs_Cost", "Fee_Matches_Cost"]).sort_values("Clearance_ID").reset_index(drop=True)
    log.table("Customs_Clearance", raw, cu, ["Fee_Missing", "Clearance_Date_Missing"])
    return cu


def clean_shipments(log, tracking, vessels):
    raw = read_raw("Shipment_Details")
    s = raw.copy()
    # Shipment_Date mixes real dates and text, so only the ID and status columns are trimmed
    for col in ["Shipment_ID", "Customer_ID", "Container_ID", "Carrier_ID", "Origin_Port_ID",
                "Destination_Port_ID", "Vessel_ID", "Shipment_Status"]:
        s[col] = s[col].str.strip()

    before = len(s)
    s = s.drop_duplicates()
    log.issue("Shipment_Details", "Duplicate rows", before - len(s), "Removed")

    mixed_case = (raw["Shipment_Status"].str.strip().dropna() != raw["Shipment_Status"].str.strip().dropna().str.title()).sum()
    s["Shipment_Status"] = s["Shipment_Status"].str.lower().map(config.STATUS_MAP)
    log.issue("Shipment_Details", "Inconsistent status spelling (BOOKED, delivered, In transit)",
              mixed_case, "Standardized to Delivered, In Transit, Booked, Delayed, Cancelled")
    s["Origin_Port_ID"] = s["Origin_Port_ID"].replace(config.PORT_ALIAS)
    s["Destination_Port_ID"] = s["Destination_Port_ID"].replace(config.PORT_ALIAS)

    s["Shipment_Date"] = pd.to_datetime(s["Shipment_Date"], errors="coerce", format="mixed")
    s["Shipment_Date_Invalid"] = s["Shipment_Date"].isna()
    log.issue("Shipment_Details", "Invalid shipment dates (text such as 32/01/2024); not recoverable from tracking",
              s["Shipment_Date_Invalid"].sum(), "Left blank, flagged in Shipment_Date_Invalid")

    delivered = tracking[tracking["Delivery_Status"] == "Delivered"].set_index("Shipment_ID")["Event_Date"]
    mapped = s["Shipment_ID"].map(delivered)
    need = (s["Shipment_Status"] == "Delivered") & s["Actual_Delivery_Date"].isna()
    fill = need & mapped.notna()
    s.loc[fill, "Actual_Delivery_Date"] = mapped[fill]
    s["Actual_Date_Filled"] = fill
    log.issue("Shipment_Details", "Delivered shipments without a delivery date", fill.sum(),
              "Filled from the Delivered tracking step, flagged in Actual_Date_Filled")

    states = tracking.groupby("Shipment_ID")["Delivery_Status"].agg(set)

    def derive(shipment_id):
        st = states.get(shipment_id, set())
        for name in ("Delivered", "Cancelled", "Delayed"):
            if name in st:
                return name
        return "In Transit"

    missing = s["Shipment_Status"].isna()
    s["Status_Imputed"] = missing
    s.loc[missing, "Shipment_Status"] = s.loc[missing, "Shipment_ID"].map(derive)
    log.issue("Shipment_Details", "Missing shipment status", missing.sum(),
              "Derived from tracking (Booked cannot be told apart from In Transit, so In Transit is assumed); flagged in Status_Imputed")

    s["Status_Date_Conflict"] = s["Shipment_Status"].isin(["Booked", "In Transit"]) & s["Actual_Delivery_Date"].notna()
    s["Weight_Missing"] = s["Shipment_Weight"].isna()
    log.issue("Shipment_Details", "Booked or In Transit shipment with a delivery date", s["Status_Date_Conflict"].sum(),
              "Not changed, flagged in Status_Date_Conflict")
    log.issue("Shipment_Details", "Missing shipment weight", s["Weight_Missing"].sum(),
              "Left blank, flagged in Weight_Missing")

    # link every shipment to its voyage (4-column key; closest departure when a route has 2 voyages)
    key = ["Vessel_ID", "Carrier_ID", "Origin_Port_ID", "Destination_Port_ID"]
    linked = s.merge(vessels[["Voyage_ID", "Departure_Date"] + key], on=key, how="left")
    linked["Gap_Days"] = (linked["Departure_Date"] - linked["Shipment_Date"]).abs().dt.days
    linked = linked.sort_values(["Shipment_ID", "Gap_Days", "Voyage_ID"]).drop_duplicates("Shipment_ID")
    s = linked.drop(columns=["Departure_Date", "Gap_Days"]).sort_values("Shipment_ID").reset_index(drop=True)
    log.issue("Shipment_Details", "Shipments not linked to a voyage", s["Voyage_ID"].isna().sum(), "Linked on vessel, carrier and route")

    completed = s["Shipment_Status"].isin(["Delivered", "Delayed"]) & s["Actual_Delivery_Date"].notna()
    s["Route"] = s["Origin_Port_ID"] + " to " + s["Destination_Port_ID"]
    s["Transit_Days"] = (s["Actual_Delivery_Date"] - s["Shipment_Date"]).dt.days.where(completed)
    s["Delay_Days"] = (s["Actual_Delivery_Date"] - s["Expected_Delivery_Date"]).dt.days.where(completed)
    s["On_Time"] = (s["Delay_Days"] <= 0).map({True: "On Time", False: "Late"}).where(completed)

    log.table("Shipment_Details", raw, s,
              ["Shipment_Date_Invalid", "Actual_Date_Filled", "Status_Imputed", "Status_Date_Conflict",
               "Weight_Missing", "Voyage_ID", "Route", "Transit_Days", "Delay_Days", "On_Time"])
    return s
