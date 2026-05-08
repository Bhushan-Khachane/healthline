import re
from typing import Optional


class IndianValidators:
    @staticmethod
    def validate_phone(phone: str) -> bool:
        """Validate Indian mobile number."""
        pattern = r"^(\+91)?[6-9]\d{9}$"
        return bool(re.match(pattern, phone))

    @staticmethod
    def normalize_phone(phone: str) -> str:
        """Normalize to +91 format."""
        digits = re.sub(r"\D", "", phone)
        if len(digits) == 10:
            return f"+91{digits}"
        if len(digits) == 12 and digits.startswith("91"):
            return f"+{digits}"
        return phone

    @staticmethod
    def validate_gstin(gstin: str) -> bool:
        """Validate GSTIN format."""
        pattern = r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$"
        return bool(re.match(pattern, gstin))

    @staticmethod
    def validate_mci(mci: str) -> bool:
        """Validate MCI registration number."""
        pattern = r"^[A-Z]{2}\d{4,6}$"
        return bool(re.match(pattern, mci))

    @staticmethod
    def validate_pincode(pincode: str) -> bool:
        """Validate Indian PIN code."""
        pattern = r"^\d{6}$"
        return bool(re.match(pattern, pincode))

    @staticmethod
    def validate_email(email: str) -> bool:
        pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
        return bool(re.match(pattern, email))


validators = IndianValidators()
