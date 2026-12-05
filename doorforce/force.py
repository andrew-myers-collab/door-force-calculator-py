"""Static door force at the handle (SI form of the published door opening force equation)."""


def _arm(d):
    """Moment arm of the handle: a = W - d."""
    return d.width_m - d.handle_offset_m


def closer_force(d):
    return d.closer_nm / _arm(d) if d.closer_nm is not None else d.closer_n


def pressure_force(d):
    """Uniform pressure on the leaf, resultant at W/2: Fp = W*A*dp / (2*(W-d))."""
    area = d.width_m * d.height_m
    return (d.width_m * area * d.dp_pa) / (2 * _arm(d))


def total_force(d):
    return closer_force(d) + pressure_force(d)


def max_pressure(d, limit_n):
    """Largest dp (Pa) before the total reaches limit_n. Zero when the closer alone reaches it."""
    fc = closer_force(d)
    if limit_n <= fc:
        return 0.0
    area = d.width_m * d.height_m
    return ((limit_n - fc) * 2 * _arm(d)) / (d.width_m * area)
