from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

import structlog
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ambulance import Ambulance, AmbulanceStatus
from app.models.patient import Patient

logger = structlog.get_logger()


class AmbulanceService:
    async def find_nearest_ambulances(
        self,
        db: AsyncSession,
        latitude: float,
        longitude: float,
        limit: int = 3,
    ) -> List[Ambulance]:
        # Use PostGIS if available, fallback to simple query
        try:
            query = text("""
                SELECT * FROM ambulances
                WHERE status = 'available' AND is_deleted = false
                ORDER BY ST_Distance(
                    ST_SetSRID(ST_MakePoint(longitude, latitude), 4326)::geography,
                    ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography
                )
                LIMIT :limit
            """)
            result = await db.execute(query, {"lon": longitude, "lat": latitude, "limit": limit})
            return result.mappings().all()
        except Exception as e:
            logger.warning("postgis_query_failed", error=str(e))
            # Fallback: simple query without distance sorting
            stmt = (
                select(Ambulance)
                .where(Ambulance.status == AmbulanceStatus.AVAILABLE, Ambulance.is_deleted == False)
                .limit(limit)
            )
            result = await db.execute(stmt)
            return result.scalars().all()

    async def dispatch_ambulance(
        self,
        db: AsyncSession,
        ambulance_id: UUID,
        patient_id: UUID,
        latitude: float,
        longitude: float,
    ) -> Optional[Ambulance]:
        ambulance = await db.get(Ambulance, ambulance_id)
        if not ambulance or ambulance.status != AmbulanceStatus.AVAILABLE:
            return None

        ambulance.status = AmbulanceStatus.DISPATCHED
        ambulance.current_patient_id = patient_id
        ambulance.dispatch_time = datetime.utcnow()
        await db.commit()
        await db.refresh(ambulance)

        logger.info(
            "ambulance_dispatched",
            ambulance_id=str(ambulance_id),
            patient_id=str(patient_id),
        )
        return ambulance

    async def get_patient_emergency_data(
        self, db: AsyncSession, patient_id: UUID
    ) -> Dict[str, Any]:
        patient = await db.get(Patient, patient_id)
        if not patient:
            return {}

        return {
            "blood_group": patient.blood_group.value if patient.blood_group else None,
            "allergies": patient.allergies or [],
            "conditions": patient.chronic_conditions or [],
            "medications": patient.current_medications or [],
            "emergency_contacts": patient.emergency_contacts or [],
        }


ambulance_service = AmbulanceService()
