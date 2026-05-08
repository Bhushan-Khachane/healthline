from datetime import date
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from app.models.patient import BloodGroup, Gender, Language


class PatientBase(BaseModel):
    phone: str = Field(..., min_length=10, max_length=20)
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    date_of_birth: Optional[date] = None
    gender: Optional[Gender] = None
    blood_group: Optional[BloodGroup] = None
    language: Language = Language.EN
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    allergies: List[str] = []
    chronic_conditions: List[str] = []
    current_medications: List[Dict[str, Any]] = []
    emergency_contacts: List[Dict[str, Any]] = []
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    health_wallet_data: Dict[str, Any] = {}
    is_pro: bool = False
    family_members: List[Dict[str, Any]] = []
    consent_granted: bool = False


class PatientCreate(PatientBase):
    provider_id: UUID


class PatientUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    date_of_birth: Optional[date] = None
    gender: Optional[Gender] = None
    blood_group: Optional[BloodGroup] = None
    language: Optional[Language] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    allergies: Optional[List[str]] = None
    chronic_conditions: Optional[List[str]] = None
    current_medications: Optional[List[Dict[str, Any]]] = None
    emergency_contacts: Optional[List[Dict[str, Any]]] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    health_wallet_data: Optional[Dict[str, Any]] = None
    is_pro: Optional[bool] = None
    family_members: Optional[List[Dict[str, Any]]] = None


class PatientResponse(PatientBase):
    id: UUID
    provider_id: UUID
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True


class HealthWalletUpdate(BaseModel):
    key: str
    value: Any
