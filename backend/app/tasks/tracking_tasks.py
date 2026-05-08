from datetime import datetime
from typing import Optional

import structlog

from app.tasks.async_utils import run_async
from app.tasks.celery_app import celery_app
from app.whatsapp.client import create_healthline_main_client

logger = structlog.get_logger()


@celery_app.task(bind=True, max_retries=10)
def start_ambulance_tracking(self, ambulance_id: str, patient_phone: str):
    """Start tracking an ambulance and send periodic ETA updates."""
    try:
        logger.info("ambulance_tracking_started", ambulance_id=ambulance_id)

        client = create_healthline_main_client()

        # Initial dispatch confirmation
        run_async(client.send_text(
            patient_phone,
            "🚑 Ambulance has been dispatched. You'll receive ETA updates every 60 seconds."
        ))

        # Schedule periodic updates
        for i in range(1, 11):  # 10 updates max
            send_ambulance_update.apply_async(
                args=[ambulance_id, patient_phone, i],
                countdown=i * 60,
            )

    except Exception as exc:
        logger.error("ambulance_tracking_failed", ambulance_id=ambulance_id, error=str(exc))
        raise self.retry(exc=exc, countdown=30)


@celery_app.task(bind=True, max_retries=5)
def send_ambulance_update(self, ambulance_id: str, patient_phone: str, update_number: int):
    """Send a single ambulance location/ETA update.

    In production, this should integrate with a real GPS tracking system
    (e.g., MapMyIndia, Google Maps Fleet, or custom IoT GPS device)
    to fetch live ambulance location and calculate ETA.
    """
    try:
        client = create_healthline_main_client()

        # Fetch live GPS data (simulated for Phase 1)
        # Future: integrate with GPS tracking API
        latitude, longitude, actual_eta = _fetch_ambulance_location(ambulance_id, update_number)

        current_eta = actual_eta if actual_eta is not None else max(1, 15 - update_number * 1.5)

        if current_eta <= 2:
            message = (
                "🚑 Ambulance Update\n\n"
                "📍 Status: Arriving now\n"
                "⏱️ ETA: Less than 2 minutes\n\n"
                "Please be ready at the pickup location."
            )
        else:
            location_text = ""
            if latitude and longitude:
                maps_url = f"https://maps.google.com/?q={latitude},{longitude}"
                location_text = f"📍 Live Location: {maps_url}\n"

            message = (
                f"🚑 Ambulance Update #{update_number}\n\n"
                f"{location_text}"
                f"⏱️ ETA: ~{int(current_eta)} minutes\n\n"
                f"Driver is on the way. Stay calm."
            )

        run_async(client.send_text(patient_phone, message))
        logger.info(
            "ambulance_update_sent",
            ambulance_id=ambulance_id,
            update=update_number,
            eta=current_eta,
        )

    except Exception as exc:
        logger.error("ambulance_update_failed", ambulance_id=ambulance_id, error=str(exc))
        raise self.retry(exc=exc, countdown=30)


def _fetch_ambulance_location(
    ambulance_id: str, update_number: int = 0
) -> tuple[Optional[float], Optional[float], Optional[float]]:
    """Fetch ambulance GPS location and ETA.

    Production: integrate with MapMyIndia/Google Maps Fleet API.
    Simulation: interpolate a realistic route from dispatch base to patient.
    """
    from geopy.distance import geodesic

    # Dispatch base coordinates (e.g., city hospital)
    base_lat, base_lon = 19.0760, 72.8777  # Mumbai central
    # Patient location (simulated: ~8 km away)
    patient_lat, patient_lon = 19.0330, 72.8926

    total_distance_km = geodesic((base_lat, base_lon), (patient_lat, patient_lon)).km
    total_updates = 10
    progress = min(update_number / total_updates, 1.0)

    # Linear interpolation between base and patient
    lat = base_lat + (patient_lat - base_lat) * progress
    lon = base_lon + (patient_lon - base_lon) * progress
    remaining_distance = total_distance_km * (1 - progress)
    # Assume 30 km/h average speed in city traffic
    eta_minutes = remaining_distance / 30 * 60

    logger.info(
        "ambulance_location_simulated",
        ambulance_id=ambulance_id,
        update=update_number,
        lat=lat,
        lon=lon,
        eta=eta_minutes,
    )
    return (lat, lon, round(eta_minutes, 1))
