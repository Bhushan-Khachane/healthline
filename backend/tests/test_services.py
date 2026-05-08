import pytest

from app.utils.geo import format_eta, haversine_distance
from app.utils.validators import IndianValidators


class TestGeoUtils:
    def test_haversine_distance(self):
        # Mumbai to Pune
        distance = haversine_distance(19.0760, 72.8777, 18.5204, 73.8567)
        assert 100 < distance < 200  # Should be around 120km

    def test_format_eta(self):
        assert format_eta(10, 40) == 15  # 10km at 40km/h = 15 min
        assert format_eta(0, 40) == 0
        assert format_eta(5, 60) == 5  # 5km at 60km/h = 5 min


class TestValidators:
    def test_validate_phone_valid(self):
        assert IndianValidators.validate_phone("9876543210") is True
        assert IndianValidators.validate_phone("+919876543210") is True

    def test_validate_phone_invalid(self):
        assert IndianValidators.validate_phone("1234567890") is False
        assert IndianValidators.validate_phone("98765432") is False

    def test_normalize_phone(self):
        assert IndianValidators.normalize_phone("9876543210") == "+919876543210"
        assert IndianValidators.normalize_phone("+919876543210") == "+919876543210"

    def test_validate_gstin(self):
        assert IndianValidators.validate_gstin("27AABCU9603R1ZM") is True
        assert IndianValidators.validate_gstin("INVALID") is False

    def test_validate_pincode(self):
        assert IndianValidators.validate_pincode("400001") is True
        assert IndianValidators.validate_pincode("40001") is False


class TestWABAManager:
    @pytest.mark.asyncio
    async def test_resolve_provider_by_phone_number_id(self):
        from app.services.waba_manager import waba_manager
        from unittest.mock import AsyncMock, MagicMock

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        result = await waba_manager.resolve_provider(mock_db, "invalid_id")
        assert result is None

    @pytest.mark.asyncio
    async def test_get_app_secret_fallback(self):
        from app.services.waba_manager import waba_manager
        from app.config import settings
        from unittest.mock import AsyncMock, patch

        mock_db = AsyncMock()
        with patch.object(waba_manager, "resolve_provider", return_value=None):
            secret = await waba_manager.get_app_secret(mock_db, "unknown_id")
            assert secret == settings.whatsapp_app_secret


class TestAuthUtils:
    def test_password_hashing(self):
        from app.api.v1.auth import get_password_hash, verify_password
        password = "test_password_123"
        hashed = get_password_hash(password)
        assert verify_password(password, hashed) is True
        assert verify_password("wrong_password", hashed) is False

    def test_jwt_creation(self):
        from app.api.v1.auth import create_access_token
        token = create_access_token({"sub": "test_user"})
        assert isinstance(token, str)
        assert len(token) > 0


class TestEncryption:
    def test_fernet_encryption(self):
        from cryptography.fernet import Fernet
        key = Fernet.generate_key()
        f = Fernet(key)
        message = b"test_secret_data"
        encrypted = f.encrypt(message)
        decrypted = f.decrypt(encrypted)
        assert decrypted == message
