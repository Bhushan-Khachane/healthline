from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services.pharmacy_service import pharmacy_service

router = APIRouter()


@router.get("/medicines/search")
async def search_medicines(
    query: str,
    provider_id: Optional[UUID] = None,
    db: AsyncSession = Depends(get_db),
):
    medicines = await pharmacy_service.search_medicines(db, query=query, provider_id=provider_id)
    return {
        "medicines": [
            {
                "id": str(m.id),
                "name": m.name,
                "generic_name": m.generic_name,
                "brand_name": m.brand_name,
                "manufacturer": m.manufacturer,
                "category": m.category.value if m.category else None,
                "composition": m.composition,
                "form": m.form,
                "strength": m.strength,
                "mrp": m.mrp,
                "selling_price": m.selling_price,
                "stock_quantity": m.stock_quantity,
                "is_available": m.is_available,
            }
            for m in medicines
        ]
    }


@router.post("/orders")
async def create_order(
    patient_id: UUID,
    medicines: List[dict],
    pharmacy_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    order = await pharmacy_service.create_order(db, patient_id, medicines, pharmacy_id)
    return order


@router.post("/drug-interactions")
async def check_drug_interactions(
    drug_names: List[str],
):
    interactions = await pharmacy_service.check_drug_interactions(drug_names)
    return {"interactions": interactions}
