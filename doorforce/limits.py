"""Opening-force limit presets. Values come from lbf with the unit constant."""
import math

from .jsnum import num_str
from .units import LBF

_EDITION = "Check the edition your jurisdiction adopts."

# Each entry: lbf, label, source.
LIMITS = {
    "ADA2010-INT": (5, "Interior hinged doors",
        "2010 ADA Standards for Accessible Design, 404.2.9 Door and Gate Opening Force: 5 lbf (22.2 N) "
        "for interior hinged doors. Fire doors and exterior hinged doors are excluded. "
        "Latch release force is excluded."),
    "CODE-SET-MOTION": (30, 'Set an "other" swinging door in motion',
        "International Building Code 2024, 1010.1.3, and NFPA 101 Life Safety Code 2024: 30 lbf to set an "
        "other swinging door in motion (fire-rated and exterior doors). Values confirmed from 2021-edition "
        "summaries only. " + _EDITION),
    "CODE-FULL-OPEN": (15, 'Move an "other" swinging door to full open',
        "International Building Code 2024, 1010.1.3, and NFPA 101 Life Safety Code 2024: 15 lbf to move the "
        "door to full open. Values confirmed from 2021-edition summaries only. "
        "The formula gives the force at the start of opening. " + _EDITION),
    "NFPA101-EXISTING": (50, "Existing doors in existing buildings",
        "NFPA 101 Life Safety Code 2024: 50 lbf for existing doors. Value confirmed from 2021-edition "
        "summaries only. " + _EDITION),
}


class Limit:
    def __init__(self, limit_id, limit_n, source):
        self.id = limit_id
        self.limit_n = limit_n
        self.source = source


def resolve_limit(value):
    """Return a Limit or None. A float is a custom limit in newtons. A string is a preset ID."""
    if isinstance(value, float):
        if not math.isfinite(value) or value <= 0:
            return None
        return Limit("CUSTOM", value, "Custom limit entered by the user.")
    key = ("" if value is None else str(value)).strip().upper()
    preset = LIMITS.get(key)
    if preset is None:
        return None
    return Limit(key, preset[0] * LBF, preset[2])


def limit_text(value):
    """Return the limit as text for messages, like JavaScript String(value)."""
    if isinstance(value, float):
        return num_str(value)
    return "" if value is None else str(value)
