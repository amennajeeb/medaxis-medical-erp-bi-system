import os
import pandas as pd
from db_config import get_engine

engine = get_engine("medaxis_bronze")

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
file_path = os.path.join(base_dir, "data", "MedAxis_Medical_Ops_Dataset.xlsx")

sheets = {
    "Odoo_Import_Products": "raw_products",
    "Odoo_Import_Customers": "raw_customers",
    "Sales_Orders_Invoices": "raw_sales",
    "Inventory_Batches_FEFO": "raw_inventory",
    "Purchase_Imports_Landed": "raw_purchases",
    "Biomedical_Service_SLA": "raw_service_sla",
}

for sheet_name, table_name in sheets.items():
    df = pd.read_excel(file_path, sheet_name=sheet_name)
    df.columns = (
        df.columns.str.strip()
        .str.replace(" ", "_")
        .str.replace("(", "", regex=False)
        .str.replace(")", "", regex=False)
    )
    df.to_sql(table_name, con=engine, if_exists="replace", index=False)
    print(f"Loaded {len(df)} rows -> medaxis_bronze.{table_name}")

print("\nAll 6 Bronze tables loaded successfully.")