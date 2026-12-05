"""Unit constants and conversion. All math elsewhere is in SI."""

IN = 0.0254  # m per inch
LBF = 4.4482216152605  # N per lbf
LBF_IN = 0.112984829027617  # N*m per lbf*in
INH2O = 249.08891  # Pa per inch of water at 4 C

# US factor per kind. The SI factor is 1.
_US = {"length": IN, "force": LBF, "moment": LBF_IN, "pressure": INH2O}


def factor(kind, system):
    if system == "SI":
        return 1.0
    if system == "US" and kind in _US:
        return _US[kind]
    raise ValueError("Unknown system or kind: %s/%s" % (system, kind))


def from_si(value, kind, system):
    return value / factor(kind, system)
