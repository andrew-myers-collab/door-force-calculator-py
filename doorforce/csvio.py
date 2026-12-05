"""Door schedule in (CSV text to SI doors) and results out (CSV text)."""
import math
from dataclasses import dataclass
from typing import Optional, Union

from . import units
from .jsnum import num_str, parse_number

COLUMNS = ["id", "units", "width", "height", "handle_offset", "closer_moment", "closer_force", "dp", "limit"]
OUT_COLUMNS = ["id", "status", "closer_n", "pressure_n", "total_n", "limit_n", "margin_n", "ratio",
               "max_dp_pa", "findings"]


@dataclass
class Door:
    """A door in SI units. None means the value is empty."""
    id: str = ""
    width_m: Optional[float] = None
    height_m: Optional[float] = None
    handle_offset_m: Optional[float] = None
    closer_nm: Optional[float] = None
    closer_n: Optional[float] = None
    dp_pa: Optional[float] = 0.0
    limit: Union[str, float, None] = ""
    parse_error: Optional[str] = None


def split_rows(text):
    """Split text into rows of cells. Handles quotes, CRLF, a BOM, and blank lines."""
    text = text[1:] if text.startswith("﻿") else text
    rows, row, cell, quoted, i = [], [], [], False, 0
    keep = lambda r: any(c.strip() for c in r)
    while i < len(text):
        c = text[i]
        if quoted:
            if c == '"' and text[i + 1:i + 2] == '"':
                cell.append('"')
                i += 1
            elif c == '"':
                quoted = False
            else:
                cell.append(c)
        elif c == '"':
            quoted = True
        elif c == ",":
            row.append("".join(cell))
            cell = []
        elif c in "\r\n":
            if c == "\r" and text[i + 1:i + 2] == "\n":
                i += 1
            row.append("".join(cell))
            cell = []
            if keep(row):
                rows.append(row)
            row = []
        else:
            cell.append(c)
        i += 1
    row.append("".join(cell))
    if keep(row):
        rows.append(row)
    return rows


def _num_or_none(s):
    s = s.strip()
    return None if s == "" else parse_number(s)


def _scaled(value, kind, system):
    return None if value is None else value * units.factor(kind, system)


def parse_csv(text):
    """Parse CSV text into SI doors. Raise ValueError when the header is missing or incomplete."""
    rows = split_rows(text)
    if not rows:
        raise ValueError("CSV is empty")
    head = [h.strip().lower() for h in rows[0]]
    missing = [c for c in COLUMNS if c not in head]
    if missing:
        raise ValueError("CSV header missing columns: " + ", ".join(missing))
    index = {name: head.index(name) for name in COLUMNS}

    def at(r, name):
        i = index[name]
        return r[i] if i < len(r) else ""

    doors = []
    for r in rows[1:]:
        system = at(r, "units").strip().upper()
        lim_raw = at(r, "limit").strip()
        lim_num = parse_number(lim_raw) if lim_raw != "" else math.nan
        limit = lim_num if math.isfinite(lim_num) else lim_raw
        door_id = at(r, "id").strip()
        if system not in ("SI", "US"):
            doors.append(Door(id=door_id, width_m=math.nan, height_m=math.nan, handle_offset_m=math.nan,
                              limit=limit, parse_error="units must be SI or US"))
            continue
        dp = _num_or_none(at(r, "dp"))
        doors.append(Door(
            id=door_id,
            width_m=_scaled(_num_or_none(at(r, "width")), "length", system),
            height_m=_scaled(_num_or_none(at(r, "height")), "length", system),
            handle_offset_m=_scaled(_num_or_none(at(r, "handle_offset")), "length", system),
            closer_nm=_scaled(_num_or_none(at(r, "closer_moment")), "moment", system),
            closer_n=_scaled(_num_or_none(at(r, "closer_force")), "force", system),
            dp_pa=0.0 if dp is None else dp * units.factor("pressure", system),
            limit=limit * units.factor("force", system) if isinstance(limit, float) else limit,
        ))
    return doors


def _cell(v):
    if v is None:
        return ""
    return num_str(v) if isinstance(v, float) else str(v)


def _quote(s):
    if any(c in s for c in '",\n\r'):
        return '"' + s.replace('"', '""') + '"'
    return s


def results_to_csv(results):
    """Results to CSV text with full number precision."""
    lines = [",".join(OUT_COLUMNS)]
    for r in results:
        cells = [r.id, r.status, r.closer_n, r.pressure_n, r.total_n, r.limit_n, r.margin_n, r.ratio,
                 r.max_dp_pa, " ".join(f.id for f in r.findings)]
        lines.append(",".join(_quote(_cell(v)) for v in cells))
    return "\n".join(lines) + "\n"
