import io
from typing import Any, Dict, List, Optional
from uuid import UUID

import pdfplumber
import pytesseract
import structlog
from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession

from app.llm.client import llm_client
from app.models.lab_report import LabReport

logger = structlog.get_logger()


class ReportService:
    async def extract_text_from_pdf(self, file_bytes: bytes) -> str:
        text = ""
        try:
            with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        except Exception as e:
            logger.error("pdf_extraction_failed", error=str(e))
        return text

    async def extract_text_from_image(self, image_bytes: bytes) -> str:
        try:
            image = Image.open(io.BytesIO(image_bytes))
            text = pytesseract.image_to_string(image, lang="eng")
            return text
        except Exception as e:
            logger.error("ocr_extraction_failed", error=str(e))
            return ""

    async def analyze_report_with_llm(self, text: str) -> Dict[str, Any]:
        prompt = f"""Extract all lab values from this report. Return JSON:
{{
  "report_type": "CBC/LFT/RFT/etc",
  "lab_name": "",
  "date": "",
  "patient_name": "",
  "values": [
    {{
      "test_name": "",
      "value": "",
      "unit": "",
      "reference_range": "",
      "status": "normal|high|low|critical"
    }}
  ]
}}

Report text:
{text[:4000]}"""

        try:
            response = await llm_client.reason(
                prompt=prompt,
                system_prompt="You are a medical report parser. Extract structured data from lab reports.",
                temperature=0.1,
            )
            import json
            # Clean markdown fences
            cleaned = response.strip()
            if cleaned.startswith("```json"):
                cleaned = cleaned[7:]
            if cleaned.startswith("```"):
                cleaned = cleaned[3:]
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]
            return json.loads(cleaned.strip())
        except Exception as e:
            logger.error("llm_report_analysis_failed", error=str(e))
            return {"error": str(e), "values": []}

    async def generate_summary(
        self, report_data: Dict[str, Any], previous_reports: Optional[List[Dict]] = None
    ) -> str:
        values = report_data.get("values", [])
        lines = [f"📊 Your {report_data.get('report_type', 'Lab')} Report Summary"]
        lines.append(f"Date: {report_data.get('date', 'N/A')}\n")

        for v in values:
            icon = "✅" if v.get("status") == "normal" else "⚠️"
            lines.append(
                f"{icon} {v['test_name']}: {v['value']} {v.get('unit', '')} ({v.get('status', 'unknown')})"
            )

        lines.append("\n⚠️ Disclaimer: AI summary only. Please consult your doctor.")
        return "\n".join(lines)


report_service = ReportService()
