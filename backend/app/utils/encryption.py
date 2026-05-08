from typing import Any, Dict

from cryptography.fernet import Fernet

from app.config import settings


class EncryptionService:
    def __init__(self):
        key = settings.encryption_key.encode() if settings.encryption_key else Fernet.generate_key()
        self.cipher = Fernet(key)

    def encrypt(self, plaintext: str) -> str:
        return self.cipher.encrypt(plaintext.encode()).decode()

    def decrypt(self, ciphertext: str) -> str:
        return self.cipher.decrypt(ciphertext.encode()).decode()

    def encrypt_dict(self, data: Dict[str, Any]) -> str:
        import json
        return self.encrypt(json.dumps(data))

    def decrypt_dict(self, ciphertext: str) -> Dict[str, Any]:
        import json
        return json.loads(self.decrypt(ciphertext))


encryption_service = EncryptionService()
