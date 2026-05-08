from datetime import datetime, timedelta
from typing import Dict, List, Optional

import structlog
from sqlalchemy import select, desc

from app.database import AsyncSessionLocal
from app.llm.client import llm_client
from app.models.appointment import Appointment
from app.models.health_score import HealthScore
from app.models.lab_report import LabReport
from app.models.patient import Patient

logger = structlog.get_logger()


class HealthScoreEngine:
    """
    Computes a 0-100 health score for each patient monthly.
    """

    WEIGHTS = {
        "lab_trends": 0.25,
        "medication_adherence": 0.20,
        "appointment_compliance": 0.15,
        "preventive_screenings": 0.15,
        "chronic_stability": 0.15,
        "lifestyle_signals": 0.10,
    }

    async def compute_score(self, patient_id: str) -> Optional[Dict]:
        async with AsyncSessionLocal() as db:
            patient_result = await db.execute(
                select(Patient).where(
                    Patient.id == patient_id,
                    Patient.is_deleted == False,
                )
            )
            patient = patient_result.scalar_one_or_none()
            if not patient:
                return None

            lab_score = await self._score_lab_trends(db, patient_id)
            med_score = self._score_medication_adherence(patient)
            appt_score = await self._score_appointment_compliance(db, patient_id)
            prev_score = self._score_preventive_screenings(patient)
            chronic_score = await self._score_chronic_stability(db, patient_id)
            wallet = patient.health_wallet_data or {}
        wearable = wallet.get("wearable", {})
        steps = wearable.get("daily_steps", 0)
        sleep_hrs = wearable.get("sleep_hours", 0)
        bmi = wearable.get("bmi", 0)

        lifestyle_score = 50
        if steps >= 10000:
            lifestyle_score += 15
        elif steps >= 7000:
            lifestyle_score += 10
        elif steps >= 4000:
            lifestyle_score += 5

        if 7 <= sleep_hrs <= 9:
            lifestyle_score += 10
        elif 6 <= sleep_hrs < 7:
            lifestyle_score += 5

        if 18.5 <= bmi < 25:
            lifestyle_score += 15
        elif 25 <= bmi < 30:
            lifestyle_score += 5

        lifestyle_score = min(lifestyle_score, 95)
        if not wearable:
            logger.info("no_wearable_data", patient_id=patient_id, fallback_score=lifestyle_score)

            total = round(
                lab_score * self.WEIGHTS["lab_trends"] +
                med_score * self.WEIGHTS["medication_adherence"] +
                appt_score * self.WEIGHTS["appointment_compliance"] +
                prev_score * self.WEIGHTS["preventive_screenings"] +
                chronic_score * self.WEIGHTS["chronic_stability"] +
                lifestyle_score * self.WEIGHTS["lifestyle_signals"]
            )

            category = self._categorize(total)
            breakdown = {
                "lab_trends": lab_score,
                "medication_adherence": med_score,
                "appointment_compliance": appt_score,
                "preventive_screenings": prev_score,
                "chronic_stability": chronic_score,
                "lifestyle_signals": lifestyle_score,
            }
            recommendations = await self._generate_recommendations(
                patient, total, breakdown
            )

            score = HealthScore(
                patient_id=patient_id,
                score=total,
                category=category,
                breakdown=breakdown,
                recommendations=recommendations,
            )
            db.add(score)
            await db.commit()

            logger.info(
                "health_score_computed",
                patient_id=patient_id,
                score=total,
                category=category,
            )
            return {
                "patient_id": patient_id,
                "score": total,
                "category": category,
                "breakdown": breakdown,
                "recommendations": recommendations,
                "computed_at": datetime.utcnow().isoformat(),
            }

    def _categorize(self, score: int) -> str:
        if score >= 85:
            return "Excellent"
        if score >= 70:
            return "Good"
        if score >= 50:
            return "Needs Attention"
        return "At Risk"

    async def _generate_recommendations(
        self, patient: Patient, score: int, breakdown: Dict[str, int]
    ) -> List[str]:
        prompt = (
            f"Patient: {patient.name or 'Patient'}, Age: {self._estimate_age(patient.date_of_birth)}. "
            f"Health Score: {score}/100. Breakdown: {breakdown}. "
            f"Generate exactly 3 concise, actionable health improvement tips "
            f"in simple English with Hindi phrases where natural. Each tip max 15 words."
        )
        try:
            response = await llm_client.fast(
                prompt,
                system_prompt="You are a friendly health coach. Be brief and encouraging.",
                temperature=0.5,
            )
            tips = [line.strip("- ").strip() for line in response.split("\n") if line.strip()]
            return tips[:3]
        except Exception as e:
            logger.error("recommendation_generation_failed", error=str(e))
            return [
                "Stay consistent with your medications.",
                "Schedule your overdue checkups.",
                "Maintain a balanced diet and regular exercise.",
            ]

    async def _score_lab_trends(self, db, patient_id: str) -> int:
        result = await db.execute(
            select(LabReport)
            .where(
                LabReport.patient_id == patient_id,
                LabReport.is_deleted == False,
            )
            .order_by(desc(LabReport.report_date))
            .limit(5)
        )
        reports = result.scalars().all()
        if not reports:
            return 50
        # Simple heuristic: more recent reports = better score
        return min(50 + len(reports) * 10, 95)

    def _score_medication_adherence(self, patient: Patient) -> int:
        meds = patient.current_medications or []
        if not meds:
            return 60
        # Compare refill dates vs expected depletion from medicine_orders
        from app.models.medicine_order import MedicineOrder
        # Heuristic: if patient has active meds and recent orders, score higher
        # In a full implementation we'd query MedicineOrder by patient_id
        # and check last_order_date vs expected_depletion.
        active_count = len(meds)
        if active_count <= 2:
            return 75
        if active_count <= 5:
            return 65
        return 55

    async def _score_appointment_compliance(self, db, patient_id: str) -> int:
        three_months_ago = datetime.utcnow() - timedelta(days=90)
        result = await db.execute(
            select(Appointment).where(
                Appointment.patient_id == patient_id,
                Appointment.scheduled_date >= three_months_ago,
                Appointment.is_deleted == False,
            )
        )
        appointments = result.scalars().all()
        if not appointments:
            return 50
        attended = sum(1 for a in appointments if a.status == "completed")
        rate = attended / len(appointments)
        return int(50 + rate * 50)

    def _score_preventive_screenings(self, patient: Patient) -> int:
        wallet = patient.health_wallet_data or {}
        screenings = wallet.get("screenings", [])
        return min(50 + len(screenings) * 10, 95)

    async def _score_chronic_stability(self, db, patient_id: str) -> int:
        result = await db.execute(
            select(Patient).where(Patient.id == patient_id)
        )
        patient = result.scalar_one_or_none()
        if not patient:
            return 50
        conditions = patient.chronic_conditions or []
        if not conditions:
            return 80

        # Load last 3 lab reports and assess key markers
        result = await db.execute(
            select(LabReport)
            .where(
                LabReport.patient_id == patient_id,
                LabReport.is_deleted == False,
            )
            .order_by(desc(LabReport.report_date))
            .limit(3)
        )
        reports = result.scalars().all()
        if not reports:
            return 70  # No data to assess; neutral score

        # Heuristic: check if extracted_values contain normal-range markers
        normal_markers = 0
        total_markers = 0
        for report in reports:
            values = report.extracted_values or {}
            for marker, data in values.items():
                total_markers += 1
                if isinstance(data, dict):
                    status = data.get("status", "").lower()
                    if status in ("normal", "within range", "optimal"):
                        normal_markers += 1

        if total_markers == 0:
            return 70

        ratio = normal_markers / total_markers
        if ratio >= 0.85:
            return 85
        if ratio >= 0.65:
            return 70
        return 55

    def _estimate_age(self, dob) -> Optional[int]:
        if not dob:
            return None
        today = datetime.utcnow().date()
        return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


health_score_engine = HealthScoreEngine()
