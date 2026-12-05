"""Check one door: forces, margin, findings, and status."""
import math
from dataclasses import dataclass, field
from typing import List, Optional

from . import force
from .jsnum import fixed1
from .limits import limit_text, resolve_limit
from .units import LBF

NOTICE = "Planning aid only. A qualified person must measure the door and decide."


@dataclass
class Finding:
    id: str
    severity: str
    message: str


@dataclass
class Result:
    id: str
    limit_id: Optional[str]
    closer_n: Optional[float]
    pressure_n: Optional[float]
    total_n: Optional[float]
    limit_n: Optional[float]
    margin_n: Optional[float]
    ratio: Optional[float]
    max_dp_pa: Optional[float]
    status: str
    findings: List[Finding] = field(default_factory=list)


def _is_num(v):
    return isinstance(v, float) and math.isfinite(v)


def _input_findings(door, lim):
    out = []
    w, h, d = door.width_m, door.height_m, door.handle_offset_m
    if door.parse_error:
        out.append(Finding("INP002", "error", door.parse_error))
    if not _is_num(w) or not _is_num(h) or w <= 0 or h <= 0:
        out.append(Finding("INP002", "error", "width and height must be numbers above 0"))
    if not _is_num(d) or d <= 0 or (_is_num(w) and d >= w / 2):
        out.append(Finding("INP001", "error", "handle offset must be between 0 and half the width"))
    if not _is_num(door.dp_pa):
        out.append(Finding("INP002", "error", "pressure difference must be a number"))
    m, n = door.closer_nm, door.closer_n
    bad = (m is not None and not m >= 0) or (n is not None and not n >= 0)
    if (m is None) == (n is None) or bad:
        out.append(Finding("INP003", "error", "give exactly one closer value (moment or force), not negative"))
    if lim is None:
        out.append(Finding("INP004", "error", "unknown or missing limit: " + limit_text(door.limit)))
    return out


def check_door(door):
    lim = resolve_limit(door.limit)
    findings = _input_findings(door, lim)
    res = Result(door.id, lim.id if lim else None, None, None, None, lim.limit_n if lim else None,
                 None, None, None, "CHECK", findings)
    if findings:
        return res

    w, h = door.width_m, door.height_m
    if w < 0.6 or w > 1.5 or h < 1.8 or h > 3.0:
        findings.append(Finding("INP005", "warning",
                                "unusual size (width 0.6 to 1.5 m, height 1.8 to 3.0 m); still calculated"))
    limit = lim.limit_n
    fc = force.closer_force(door)
    total = fc + force.pressure_force(door)
    res.closer_n, res.pressure_n, res.total_n = fc, total - fc, total
    res.margin_n, res.ratio = limit - total, total / limit
    res.max_dp_pa = force.max_pressure(door, limit)

    if total > limit:
        findings.append(Finding("DFC001", "error", "force at handle is above the limit"))
    if 0.9 * limit <= total <= limit:
        findings.append(Finding("DFC002", "warning", "within 10 percent of the limit; measure the real door"))
    if total <= 0:
        findings.append(Finding("DFC003", "warning",
                                "pressure assists more than the closer; the door may not close and latch"))
    if limit <= fc:
        findings.append(Finding("DFC004", "warning", "the closer alone reaches the limit; no pressure margin"))
    if door.dp_pa < 0:
        findings.append(Finding("DFC005", "info", "pressure assists opening"))
    if lim.id == "CODE-FULL-OPEN":
        findings.append(Finding("DFC006", "info",
                                "the formula gives the force at the start of opening, not at full open"))
    res.status = "OVER" if total > limit else "NOCLOSE" if total <= 0 else "PASS"
    return res


def describe(r):
    """Plain sentence for one door (lbf shown next to N)."""
    if r.status == "CHECK":
        errs = "; ".join(f.id + " " + f.message for f in r.findings if f.severity == "error")
        return "Input error: " + errs + "."
    side = "Below" if r.margin_n >= 0 else "Above"
    return ("Force at handle %s N (%s lbf). Limit %s N (%s). %s the limit by %s N."
            % (fixed1(r.total_n), fixed1(r.total_n / LBF), fixed1(r.limit_n), r.limit_id, side,
               fixed1(abs(r.margin_n))))
