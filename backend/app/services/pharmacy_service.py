from typing import Any, Dict, List, Optional
from uuid import UUID

import httpx
import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.medicine import Medicine
from app.models.order import MedicineOrder, OrderStatus

logger = structlog.get_logger()


class PharmacyService:
    async def search_medicines(
        self,
        db: AsyncSession,
        query: str,
        provider_id: Optional[UUID] = None,
    ) -> List[Medicine]:
        stmt = select(Medicine).where(
            Medicine.is_deleted == False,
            Medicine.is_available == True,
        )
        if provider_id:
            stmt = stmt.where(Medicine.provider_id == provider_id)

        # Simple ILIKE search
        stmt = stmt.where(Medicine.name.ilike(f"%{query}%"))
        result = await db.execute(stmt)
        return result.scalars().all()

    async def check_drug_interactions(self, drug_names: List[str]) -> List[Dict[str, Any]]:
        """Check for drug interactions by comparing all unique drug pairs.

        Queries OpenFDA drug labels for interaction and warning text,
        then scans each drug's label for mentions of the other drug.
        """
        interactions = []
        if len(drug_names) < 2:
            return interactions

        async with httpx.AsyncClient(timeout=30.0) as client:
            # Fetch label data for each drug
            labels: Dict[str, Dict[str, Any]] = {}
            for drug in drug_names:
                try:
                    resp = await client.get(
                        "https://api.fda.gov/drug/label.json",
                        params={"search": f'openfda.generic_name:"{drug}"', "limit": 1},
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        if data.get("results"):
                            labels[drug] = data["results"][0]
                except Exception as e:
                    logger.warning("drug_label_fetch_failed", drug=drug, error=str(e))

            # Compare all unique pairs
            for i, drug_a in enumerate(drug_names):
                for drug_b in drug_names[i + 1 :]:
                    interaction_found = False
                    details: List[str] = []

                    label_a = labels.get(drug_a, {})
                    label_b = labels.get(drug_b, {})

                    # Check drug_a's label for mentions of drug_b
                    combined_a = " ".join(
                        label_a.get("drug_interactions", [])
                        + label_a.get("warnings", [])
                        + label_a.get("warnings_and_cautions", [])
                    ).lower()
                    if drug_b.lower() in combined_a:
                        interaction_found = True
                        details.append(
                            f"{drug_a} label mentions interaction with {drug_b}"
                        )

                    # Check drug_b's label for mentions of drug_a
                    combined_b = " ".join(
                        label_b.get("drug_interactions", [])
                        + label_b.get("warnings", [])
                        + label_b.get("warnings_and_cautions", [])
                    ).lower()
                    if drug_a.lower() in combined_b:
                        interaction_found = True
                        details.append(
                            f"{drug_b} label mentions interaction with {drug_a}"
                        )

                    if interaction_found:
                        interactions.append(
                            {
                                "drug_a": drug_a,
                                "drug_b": drug_b,
                                "severity": "unknown",
                                "details": " ".join(details),
                            }
                        )

        return interactions

    async def suggest_generic_substitution(
        self,
        db: AsyncSession,
        medicine_name: str,
        provider_id: Optional[UUID] = None,
    ) -> Optional[Medicine]:
        """Suggest a cheaper generic alternative for a branded medicine."""
        stmt = select(Medicine).where(
            Medicine.name.ilike(f"%{medicine_name}%"),
            Medicine.is_deleted == False,
        )
        if provider_id:
            stmt = stmt.where(Medicine.provider_id == provider_id)
        result = await db.execute(stmt)
        branded = result.scalar_one_or_none()

        if not branded:
            return None

        # If already generic, no substitution needed
        if branded.generic_name and branded.name.lower() == branded.generic_name.lower():
            return None

        generic_query = branded.generic_name or medicine_name
        stmt = (
            select(Medicine)
            .where(
                Medicine.generic_name.ilike(f"%{generic_query}%"),
                Medicine.is_deleted == False,
                Medicine.is_available == True,
            )
        )
        if provider_id:
            stmt = stmt.where(Medicine.provider_id == provider_id)
        stmt = stmt.order_by(Medicine.selling_price.asc())
        result = await db.execute(stmt)
        alternatives = result.scalars().all()

        for alt in alternatives:
            if alt.id != branded.id:
                return alt

        return None

    async def create_order(
        self,
        db: AsyncSession,
        patient_id: UUID,
        medicines: List[Dict[str, Any]],
        pharmacy_id: UUID,
    ) -> Dict[str, Any]:
        """Create a medicine order with inventory check."""
        total = 0.0
        items = []

        for med in medicines:
            medicine_id = med.get("medicine_id")
            quantity = med.get("quantity", 1)

            # Look up medicine
            result = await db.execute(
                select(Medicine).where(
                    Medicine.id == medicine_id,
                    Medicine.provider_id == pharmacy_id,
                    Medicine.is_deleted == False,
                )
            )
            medicine = result.scalar_one_or_none()

            if not medicine:
                return {
                    "status": "error",
                    "message": f"Medicine {medicine_id} not found",
                }

            if medicine.stock_quantity < quantity:
                return {
                    "status": "error",
                    "message": f"Insufficient stock for {medicine.name}",
                }

            price = medicine.selling_price or medicine.mrp or 0.0
            line_total = price * quantity
            total += line_total

            items.append({
                "medicine_id": str(medicine_id),
                "name": medicine.name,
                "quantity": quantity,
                "price": price,
                "line_total": line_total,
            })

            # Deduct stock
            medicine.stock_quantity -= quantity

        order = MedicineOrder(
            patient_id=patient_id,
            provider_id=pharmacy_id,
            status=OrderStatus.PENDING,
            total_amount=total,
            items=items,
        )
        db.add(order)
        await db.commit()
        await db.refresh(order)

        logger.info(
            "order_created",
            order_id=str(order.id),
            patient_id=str(patient_id),
            total=total,
        )

        return {
            "order_id": str(order.id),
            "status": order.status.value,
            "total": total,
            "items": items,
            "message": "Order created successfully",
        }


pharmacy_service = PharmacyService()
