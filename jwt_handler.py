import pandas as pd
from pymongo import MongoClient
from datetime import datetime
import os
from dotenv import load_dotenv
from dateutil import parser

load_dotenv()

client = MongoClient(os.getenv("MONGODB_URL"))
db = client[os.getenv("DATABASE_NAME")]
collection = db["pharmacies"]

df = pd.read_csv("fake_drug_license_dataset_medical_stores_status_based.csv")

records = []
for _, row in df.iterrows():
    try:
        # Try parsing the dates, fallback to today if missing
        issue_date_str = str(row.get("License_Issue_Date"))
        expiry_date_str = str(row.get("License_Expiry_Date"))

        try:
            issue_date = parser.parse(issue_date_str)
        except Exception:
            issue_date = datetime.now()

        try:
            expiry_date = parser.parse(expiry_date_str)
        except Exception:
            expiry_date = datetime.now()

        record = {
            "name": row.get("Shop_Name"),
            "license_number": str(row.get("Drug_License_No")),
            "owner_name": row.get("Owner_Name"),
            "address": row.get("Address"),
            "city": row.get("District"),
            "state": row.get("State"),
            "pincode": str(row.get("Pincode")),
            "license_issue_date": issue_date,
            "license_expiry_date": expiry_date,
            "license_type": row.get("License_Type", "Retail"),
            "registration_authority": row.get("Licensing_Authority"),
            "license_status": row.get("Status", "Active"),
            "authorized_drugs": [x.strip() for x in str(row.get("Authorized_Drugs", "")).split(",") if x],
            "is_valid": True if row.get("Status") == "Active" else False,
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        }
        records.append(record)
    except Exception as e:
        print(f"⚠️ Skipping row due to error: {e}")

if records:
    collection.insert_many(records)
    print(f"✅ Inserted {len(records)} pharmacy records successfully!")
else:
    print("⚠️ No records found to insert.")
