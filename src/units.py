"""Unit conversions and display formatting.

Interface units are mA / kOhm / V (docs/design.md section 5.1).
The physics modules work in SI: A, Ohm, V.
"""


def ma_to_a(value_ma: float) -> float:
    """Convert a current in mA to A."""
    return value_ma / 1000.0


def kohm_to_ohm(value_kohm: float) -> float:
    """Convert a resistance in kOhm to Ohm."""
    return value_kohm * 1000.0


def fmt(value: float, unit: str, digits: int = 3) -> str:
    """Format a number with a fixed number of decimals followed by its unit."""
    return f"{value:.{digits}f} {unit}"
