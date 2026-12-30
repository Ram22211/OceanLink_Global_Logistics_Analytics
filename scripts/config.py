"""
config.py - settings shared by the OceanLink data preparation scripts.
Change values here, not inside the cleaning code.
"""
from pathlib import Path

# ---- folders (relative to the project, so the scripts work wherever the project sits)
PROJECT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_DIR / "data" / "raw"
CLEAN_DIR = PROJECT_DIR / "data" / "cleaned"            # CSV files (used by the SQL load)
CLEAN_EXCEL_DIR = PROJECT_DIR / "data" / "cleaned_excel"  # the same tables as Excel files
DOCS_DIR = PROJECT_DIR / "docs"

# ---- source files
RAW_FILES = {
    "Port_Master": "Port_Master.xlsx",
    "Carrier_Master": "Carrier_Master.xlsx",
    "Customer_Master": "Customer_Master.xlsx",
    "Container_Master": "Container_Master.xlsx",
    "Warehouse_Master": "Warehouse_Master.xlsx",
    "Vessel_Schedule": "Vessel_Schedule.xlsx",
    "Delivery_Tracking": "Delivery_Tracking.xlsx",
    "Customs_Clearance": "Customs_Clearance.xlsx",
    "Cost_Analysis": "Cost_Analysis.xlsx",
    "Shipment_Details": "Shipment_Details.xlsx",
}

# ---- business rules
# Port codes used in shipments that are alternative codes of ports already in Port_Master
PORT_ALIAS = {"SADMM": "SARUH", "VNHCM": "VNSGN"}

# Ports used in the data but missing from Port_Master (verify names against UN/LOCODE)
NEW_PORTS = [
    ("AUSYD", "Port of Sydney", "Australia"),
    ("CNQDG", "Port of Qingdao", "China"),
    ("CNXMN", "Port of Xiamen", "China"),
    ("COCTG", "Port of Cartagena", "Colombia"),
    ("EGALY", "Port of Alexandria", "Egypt"),
    ("ESVLC", "Port of Valencia", "Spain"),
    ("IDJKT", "Port of Jakarta", "Indonesia"),
    ("JPTYO", "Port of Tokyo", "Japan"),
    ("JPYOK", "Port of Yokohama", "Japan"),
    ("KRINC", "Port of Incheon", "South Korea"),
    ("MXVER", "Port of Veracruz", "Mexico"),
    ("MYTPP", "Port of Tanjung Pelepas", "Malaysia"),
    ("PHMNL", "Port of Manila", "Philippines"),
    ("QADOH", "Hamad Port (Doha)", "Qatar"),
    ("TWKHH", "Port of Kaohsiung", "Taiwan"),
    ("USHOU", "Port of Houston", "United States"),
    ("USSAV", "Port of Savannah", "United States"),
]

COUNTRY_FIX = {"USA": "United States", "UAE": "United Arab Emirates", "UK": "United Kingdom"}
HUBS = ["Transit Hub", "Regional Hub"]
STATUS_MAP = {"delivered": "Delivered", "in transit": "In Transit", "booked": "Booked",
              "delayed": "Delayed", "cancelled": "Cancelled"}

# customs fee agrees with cost data within this amount
FEE_TOLERANCE = 1.0
# first rows kept per shipment in Delivery_Tracking (each shipment has 3 tracking steps)
TRACKING_STEPS = 3

# ---- database (only needed by load_to_sql.py)
SQL_SERVER = r"RAMKRISHNA\SQLEXPRESS"
SQL_DATABASE = "OceanLinkDB"
ODBC_DRIVER = "ODBC Driver 18 for SQL Server"
