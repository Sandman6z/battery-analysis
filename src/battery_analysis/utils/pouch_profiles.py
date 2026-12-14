"""General performance characterization bands: v2.3 plus supplier <500 supplement."""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class PouchBand:
    upper_mah: float
    currents_ma: tuple[int, ...]
    spiral_ratio: float
    laminate_ratio: float
    cc_ma: int
    cc_hours: int
    source: str


# Upper bounds are exclusive. Keep <500 separate despite identical pulse currents.
POUCH_BANDS = (
    PouchBand(
        500, (30, 26, 15, 6), 0.75, 0.75, 1, 5, "Manufacturer supplement (<500mAh, unreleased)"
    ),
    PouchBand(1200, (30, 26, 15, 6), 0.85, 0.75, 2, 10, "§7.1.1.3-.4"),
    PouchBand(2000, (60, 30, 15, 6), 0.85, 0.75, 5, 4, "§7.1.1.5-.6"),
    PouchBand(3000, (100, 60, 30, 15, 6), 0.85, 0.75, 5, 4, "§7.1.1.7-.8"),
    PouchBand(math.inf, (150, 100, 60, 30, 15, 6), 0.85, 0.75, 10, 2, "§7.1.1.9-.10"),
)

HERMES_CURRENTS = (500, 250, 100, 50, 25)
# (pulse mA, cutoff V, required mAh), v2.3 §7.1.1.11.4.
HERMES_REQUIREMENTS = ((500, 2.25, 3000), (100, 2.25, 3600), (500, 2.5, 2600), (100, 2.5, 3200))


def pouch_band(capacity_mah: float) -> PouchBand:
    if not math.isfinite(capacity_mah) or capacity_mah <= 0:
        raise ValueError("Pouch nominal capacity must be finite and positive")
    return next(band for band in POUCH_BANDS if capacity_mah < band.upper_mah)
