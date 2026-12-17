"""Incident rules and location filtering (pure Python, no framework)."""
from dataclasses import dataclass, field
from math import asin, cos, radians, sin, sqrt
from uuid import uuid4

ACTIVE = {"corroborated", "verified"}


@dataclass
class Incident:
    kind: str
    lat: float
    lon: float
    description: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))
    status: str = "unverified"
    reporters: set = field(default_factory=set)

    def __post_init__(self):
        if not (-90 <= self.lat <= 90 and -180 <= self.lon <= 180):
            raise ValueError("invalid coordinates")

    def add_report(self, reporter_id: str):
        self.reporters.add(reporter_id)  # repeats from one source count once
        if self.status == "unverified" and len(self.reporters) >= 2:
            self.status = "corroborated"

    def verify(self, moderator_id: str, role: str):
        if role != "moderator" or moderator_id in self.reporters:
            raise PermissionError("needs a moderator who did not report it")
        if self.status in {"resolved", "rejected"}:
            raise ValueError(f"cannot verify a {self.status} incident")
        self.status = "verified"


def distance_m(lat1, lon1, lat2, lon2) -> float:
    a = sin(radians(lat2 - lat1) / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(radians(lon2 - lon1) / 2) ** 2
    return 2 * 6_371_000 * asin(sqrt(a))


def nearby_active(incidents, lat, lon, radius_m=500):
    return [i for i in incidents if i.status in ACTIVE and distance_m(lat, lon, i.lat, i.lon) <= radius_m]
