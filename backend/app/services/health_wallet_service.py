from typing import Any, Dict, Optional
from uuid import UUID

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.patient import Patient
from app.llm.embeddings import embedding_service

logger = structlog.get_logger()


class HealthWalletService:
    async def get_health_wallet(
        self, db: AsyncSession, patient_id: UUID
    ) -> Dict[str, Any]:
        result = await db.execute(
            select(Patient).where(Patient.id == patient_id, Patient.is_deleted == False)
        )
        patient = result.scalar_one_or_none()
        if not patient:
            return {}

        return patient.health_wallet_data or {}

    async def update_health_wallet(
        self,
        db: AsyncSession,
        patient_id: UUID,
        key: str,
        value: Any,
    ) -> Dict[str, Any]:
        result = await db.execute(
            select(Patient).where(Patient.id == patient_id, Patient.is_deleted == False)
        )
        patient = result.scalar_one_or_none()
        if not patient:
            raise ValueError("Patient not found")

        wallet = patient.health_wallet_data or {}
        wallet[key] = value
        patient.health_wallet_data = wallet

        # Update embedding for semantic search
        try:
            wallet_text = " ".join([f"{k}: {v}" for k, v in wallet.items()])
            embedding = await embedding_service.embed_text(wallet_text)
            patient.health_wallet_embedding = embedding
        except Exception as e:
            logger.warning("embedding_update_failed", patient_id=str(patient_id), error=str(e))

        await db.commit()
        await db.refresh(patient)
        logger.info("health_wallet_updated", patient_id=str(patient_id), key=key)
        return wallet

    async def search_similar_patients(
        self,
        db: AsyncSession,
        query_text: str,
        provider_id: UUID,
        limit: int = 10,
    ) -> list:
        """Search patients by health wallet similarity using pgvector.

        Embeds the query text and performs cosine similarity search
        against patient health_wallet_embedding vectors.
        """
        try:
            query_embedding = await embedding_service.embed_text(query_text)

            from sqlalchemy import text
            stmt = text("""
                SELECT
                    id,
                    name,
                    phone,
                    health_wallet_data,
                    1 - (health_wallet_embedding <=> :embedding) AS similarity
                FROM patients
                WHERE provider_id = :provider_id
                  AND is_deleted = false
                  AND health_wallet_embedding IS NOT NULL
                ORDER BY health_wallet_embedding <=> :embedding
                LIMIT :limit
            """)
            result = await db.execute(
                stmt,
                {
                    "embedding": str(query_embedding),
                    "provider_id": str(provider_id),
                    "limit": limit,
                },
            )
            rows = result.mappings().all()

            return [
                {
                    "id": str(row["id"]),
                    "name": row["name"],
                    "phone": row["phone"],
                    "health_wallet_data": row["health_wallet_data"] or {},
                    "similarity": round(float(row["similarity"]), 4),
                }
                for row in rows
            ]
        except Exception as e:
            logger.warning(
                "similar_patient_search_failed",
                provider_id=str(provider_id),
                query=query_text,
                error=str(e),
            )
            return []


health_wallet_service = HealthWalletService()
