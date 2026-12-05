"""Helpers that make numbers parse and print like the original JavaScript tool."""
import math
import re
from decimal import Decimal, ROUND_HALF_UP

_DEC = re.compile(r"^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$")
_RADIX = re.compile(r"^0([xX][0-9a-fA-F]+|[oO][0-7]+|[bB][01]+)$")


def parse_number(text):
    """Return a float like JavaScript Number(text) for a non-empty trimmed text. NaN on failure."""
    t = text.strip()
    if _DEC.match(t):
        return float(t)
    if t in ("Infinity", "+Infinity"):
        return math.inf
    if t == "-Infinity":
        return -math.inf
    if _RADIX.match(t):
        return float(int(t, 0))
    return math.nan


def num_str(x):
    """Return the text that JavaScript String(x) gives for a float."""
    if math.isnan(x):
        return "NaN"
    if math.isinf(x):
        return "Infinity" if x > 0 else "-Infinity"
    if x == 0:
        return "0"
    sign = "-" if x < 0 else ""
    _, dig, exp = Decimal(repr(abs(x))).as_tuple()
    s = "".join(str(i) for i in dig).rstrip("0") or "0"
    n = exp + len(dig)  # position of the decimal point
    k = len(s)
    if k <= n <= 21:
        body = s + "0" * (n - k)
    elif 0 < n <= 21:
        body = s[:n] + "." + s[n:]
    elif -6 < n <= 0:
        body = "0." + "0" * (-n) + s
    else:
        e = n - 1
        mant = s if k == 1 else s[0] + "." + s[1:]
        body = mant + "e" + ("+" if e >= 0 else "-") + str(abs(e))
    return sign + body


def fixed1(x):
    """Return x with one decimal, rounded half away from zero. Never returns -0.0."""
    if math.isnan(x) or math.isinf(x) or abs(x) >= 1e21:
        return num_str(x)
    s = format(Decimal(x).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP), "f")
    return "0.0" if s == "-0.0" else s
