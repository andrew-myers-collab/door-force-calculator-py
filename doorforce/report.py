"""Batch text report and the demo command."""
import sys

from .check import NOTICE, check_door
from .csvio import parse_csv
from .jsnum import fixed1

DEFAULT_FILE = "samples/doors.csv"
USAGE = "usage: python -m doorforce demo [FILE.csv]"


def row(r):
    head = r.id.ljust(10) + r.status.ljust(8)
    if r.status == "CHECK":
        errs = [f.id + " " + f.message for f in r.findings if f.severity == "error"]
        return head + " " + "; ".join(errs)
    base = (head + fixed1(r.total_n).rjust(5) + " N / " + fixed1(r.limit_n).rjust(5) + " N  "
            + r.limit_id.ljust(15) + "  ")
    ids = [f.id for f in r.findings]
    if r.status == "NOCLOSE":
        return base + " ".join(ids)
    s = base + "margin " + fixed1(r.margin_n).rjust(5) + " N"
    if r.status == "OVER":
        s += "  max dp " + fixed1(r.max_dp_pa) + " Pa"
    rest = [i for i in ids if i != "DFC001"]
    return s + "  " + " ".join(rest) if rest else s


def render(label, results):
    """Return the report lines for a list of results. The label names the input file."""
    count = lambda status: sum(1 for r in results if r.status == status)
    lines = ["door-force-calculator: %d doors from %s" % (len(results), label)]
    lines += [row(r) for r in results]
    lines.append("Summary: PASS %d, OVER %d, NOCLOSE %d, CHECK %d"
                 % (count("PASS"), count("OVER"), count("NOCLOSE"), count("CHECK")))
    lines.append(NOTICE)
    return lines


def demo(path, out=None, err=None):
    """Run the batch report on a CSV file. Return 0, or 2 when the file cannot be used."""
    out, err = out or sys.stdout, err or sys.stderr
    try:
        with open(path, "rb") as fh:
            text = fh.read().decode("utf-8", errors="replace")
        results = [check_door(d) for d in parse_csv(text)]
        if not results:
            raise ValueError("no data rows")
    except (OSError, ValueError) as e:
        err.write("demo: cannot use %s: %s\n" % (path, e))
        return 2
    out.write("\n".join(render(path, results)) + "\n")
    return 0
