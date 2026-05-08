import io
from typing import Optional

import pdfplumber
import pytesseract
import structlog
from PIL import Image

logger = structlog.get_logger()


class OCRProcessor:
    async def extract_text(self, file_bytes: bytes, mime_type: str) -> str:
        if mime_type.startswith("image/"):
            return await self._extract_from_image(file_bytes)
        elif mime_type == "application/pdf":
            return await self._extract_from_pdf(file_bytes)
        else:
            logger.warning("unsupported_mime_type", mime_type=mime_type)
            return ""

    async def _extract_from_image(self, image_bytes: bytes) -> str:
        try:
            image = Image.open(io.BytesIO(image_bytes))
            text = pytesseract.image_to_string(image, lang="eng")
            return text.strip()
        except Exception as e:
            logger.error("image_ocr_failed", error=str(e))
            return ""

    async def _extract_from_pdf(self, pdf_bytes: bytes) -> str:
        text = ""
        try:
            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        except Exception as e:
            logger.error("pdf_ocr_failed", error=str(e))
        return text.strip()


ocr_processor = OCRProcessor()
