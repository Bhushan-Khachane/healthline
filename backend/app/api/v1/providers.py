from typing import Any, Dict, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.provider import Provider
from app.schemas.provider import ProviderCreate, ProviderResponse, ProviderUpdate
from app.services.provider_service import provider_service

router = APIRouter()


@router.get("/", response_model=List[ProviderResponse])
async def list_providers(db: AsyncSession = Depends(get_db)):
    from sqlalchemy import select
    result = await db.execute(
        select(Provider).where(Provider.is_deleted == False)
    )
    return result.scalars().all()


@router.post("/", response_model=ProviderResponse, status_code=status.HTTP_201_CREATED)
async def create_provider(provider: ProviderCreate, db: AsyncSession = Depends(get_db)):
    db_provider = await provider_service.create_provider(db, provider)
    return db_provider


@router.get("/{provider_id}", response_model=ProviderResponse)
async def get_provider(provider_id: UUID, db: AsyncSession = Depends(get_db)):
    db_provider = await provider_service.get_provider(db, provider_id)
    if not db_provider:
        raise HTTPException(status_code=404, detail="Provider not found")
    return db_provider


@router.put("/{provider_id}", response_model=ProviderResponse)
async def update_provider(
    provider_id: UUID, provider: ProviderUpdate, db: AsyncSession = Depends(get_db)
):
    db_provider = await provider_service.update_provider(db, provider_id, provider)
    if not db_provider:
        raise HTTPException(status_code=404, detail="Provider not found")
    return db_provider


@router.delete("/{provider_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_provider(provider_id: UUID, db: AsyncSession = Depends(get_db)):
    success = await provider_service.delete_provider(db, provider_id)
    if not success:
        raise HTTPException(status_code=404, detail="Provider not found")
    return None


@router.post("/{provider_id}/provision-waba")
async def provision_waba(provider_id: UUID, db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Provision a WhatsApp Business Account for a provider."""
    result = await provider_service.provision_waba(db, provider_id)
    if result.get("status") == "error":
        raise HTTPException(status_code=400, detail=result.get("message", "Provisioning failed"))
    return result
