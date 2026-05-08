import math
from typing import Optional, Tuple

from geopy.distance import geodesic


def haversine_distance(
    lat1: float, lon1: float, lat2: float, lon2: float
) -> float:
    """Calculate the great-circle distance between two points in kilometers."""
    R = 6371.0  # Earth radius in km

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c


def get_distance_km(
    point1: Tuple[float, float], point2: Tuple[float, float]
) -> float:
    """Calculate distance between two (lat, lon) tuples using geopy."""
    return geodesic(point1, point2).kilometers


def format_eta(distance_km: float, speed_kmh: float = 40.0) -> int:
    """Estimate ETA in minutes given distance and average speed."""
    if distance_km <= 0:
        return 0
    minutes = (distance_km / speed_kmh) * 60
    return max(1, int(round(minutes)))
