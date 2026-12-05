"""Shared test helpers."""
import json
import math
import os
import subprocess
import sys

from doorforce.check import Result
from doorforce.csvio import Door

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def door(**kw):
    """Build an SI door with valid defaults. Override fields by keyword."""
    base = dict(id="T", width_m=0.914, height_m=2.134, handle_offset_m=0.076, closer_nm=None, closer_n=None,
                dp_pa=0.0, limit="ADA2010-INT")
    base.update(kw)
    return Door(**base)


def read_text(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8", newline=None) as fh:
        return fh.read()


def read_json(*parts):
    return json.loads(read_text(*parts))


def jsonable(r):
    """Convert a Result to plain data with camelCase keys, like the JSON of the original."""
    f = lambda v: None if isinstance(v, float) and not math.isfinite(v) else v
    return {"id": r.id, "limitId": r.limit_id, "closerN": f(r.closer_n), "pressureN": f(r.pressure_n),
            "totalN": f(r.total_n), "limitN": f(r.limit_n), "marginN": f(r.margin_n), "ratio": f(r.ratio),
            "maxDpPa": f(r.max_dp_pa), "status": r.status,
            "findings": [{"id": x.id, "severity": x.severity, "message": x.message} for x in r.findings]}


def cli(*args):
    """Run the command line in the project folder. Return (code, stdout, stderr) with LF line ends."""
    p = subprocess.run([sys.executable, "-m", "doorforce", *args], cwd=ROOT, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr
