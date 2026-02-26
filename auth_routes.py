import asyncio
from datetime import datetime, timedelta
import sys
from pathlib import Path

# Add backend folder to sys.path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from models.medicine_model import MedicineCreate
from repositories.medicine_repository import medicine_repository


async def test_create_medicine():
    medicine = MedicineCreate(
        name="Paracetamol",
        generic_name="Acetaminophen",
        manufacturer="ABC Pharma",
        batch_number="B12345",
        expiry_date=datetime.utcnow().date() + timedelta(days=180),
        quantity=100,
        price=50.0,
        prescription_required=False,
        category="Analgesics",
        drug_type="Tablet",
        composition="500mg",
        pharmacy_id="pharmacy123"
    )

    created = await medicine_repository.create_medicine(medicine)
    print("Medicine created:", created)

async def test_get_medicine():
    medicine_id = "YOUR_INSERTED_ID_HERE"
    medicine = await medicine_repository.get_medicine_by_id(medicine_id)
    print("Medicine fetched:", medicine)

async def main():
    await test_create_medicine()
    # await test_get_medicine()

if __name__ == "__main__":
    asyncio.run(main())
