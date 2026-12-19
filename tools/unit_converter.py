"""Offline unit conversion tool for common physical and digital units."""

from __future__ import annotations

from typing import Dict, Tuple

# Linear conversion factors to a base unit per category.
_LINEAR_UNITS: Dict[str, Tuple[str, Dict[str, float]]] = {
    "length": (
        "m",
        {
            "mm": 0.001,
            "cm": 0.01,
            "m": 1.0,
            "km": 1000.0,
            "in": 0.0254,
            "ft": 0.3048,
            "yd": 0.9144,
            "mi": 1609.344,
        },
    ),
    "mass": (
        "kg",
        {
            "mg": 1e-6,
            "g": 0.001,
            "kg": 1.0,
            "t": 1000.0,
            "oz": 0.028349523125,
            "lb": 0.45359237,
        },
    ),
    "volume": (
        "l",
        {
            "ml": 0.001,
            "l": 1.0,
            "cup": 0.2365882365,
            "pt": 0.473176473,
            "qt": 0.946352946,
            "gal": 3.785411784,
        },
    ),
    "speed": (
        "m/s",
        {
            "m/s": 1.0,
            "km/h": 1000.0 / 3600.0,
            "mph": 1609.344 / 3600.0,
            "knot": 1852.0 / 3600.0,
        },
    ),
    "time": (
        "s",
        {
            "ms": 0.001,
            "s": 1.0,
            "min": 60.0,
            "h": 3600.0,
            "d": 86400.0,
            "wk": 604800.0,
        },
    ),
    "data": (
        "b",
        {
            "b": 1.0,
            "kb": 1024.0,
            "mb": 1024.0 ** 2,
            "gb": 1024.0 ** 3,
            "tb": 1024.0 ** 4,
        },
    ),
}

_ALIASES: Dict[str, str] = {
    "meter": "m",
    "meters": "m",
    "kilometer": "km",
    "kilometers": "km",
    "centimeter": "cm",
    "millimeter": "mm",
    "inch": "in",
    "inches": "in",
    "foot": "ft",
    "feet": "ft",
    "yard": "yd",
    "yards": "yd",
    "mile": "mi",
    "miles": "mi",
    "gram": "g",
    "grams": "g",
    "kilogram": "kg",
    "kilograms": "kg",
    "pound": "lb",
    "pounds": "lb",
    "lbs": "lb",
    "ounce": "oz",
    "ounces": "oz",
    "liter": "l",
    "liters": "l",
    "litre": "l",
    "milliliter": "ml",
    "gallon": "gal",
    "gallons": "gal",
    "sec": "s",
    "second": "s",
    "seconds": "s",
    "minute": "min",
    "minutes": "min",
    "hr": "h",
    "hour": "h",
    "hours": "h",
    "day": "d",
    "days": "d",
    "week": "wk",
    "weeks": "wk",
    "byte": "b",
    "bytes": "b",
    "kph": "km/h",
    "kmh": "km/h",
    "mps": "m/s",
    "knots": "knot",
    "celsius": "c",
    "fahrenheit": "f",
    "kelvin": "k",
    "°c": "c",
    "°f": "f",
}

_TEMP_UNITS = {"c", "f", "k"}


def _normalize_unit(unit: str) -> str:
    cleaned = (unit or "").strip().lower()
    return _ALIASES.get(cleaned, cleaned)


def _convert_temperature(value: float, src: str, dst: str) -> float:
    if src == "c":
        kelvin = value + 273.15
    elif src == "f":
        kelvin = (value - 32.0) * 5.0 / 9.0 + 273.15
    else:
        kelvin = value

    if dst == "c":
        return kelvin - 273.15
    if dst == "f":
        return (kelvin - 273.15) * 9.0 / 5.0 + 32.0
    return kelvin


def _find_category(unit: str) -> str:
    if unit in _TEMP_UNITS:
        return "temperature"
    for category, (_, table) in _LINEAR_UNITS.items():
        if unit in table:
            return category
    return ""


def convert_units(value: float, from_unit: str, to_unit: str) -> str:
    """Convert a numeric value between supported units."""
    try:
        numeric_value = float(value)
    except (TypeError, ValueError):
        return f"Error: Invalid numeric value '{value}'."

    src = _normalize_unit(from_unit)
    dst = _normalize_unit(to_unit)

    src_cat = _find_category(src)
    dst_cat = _find_category(dst)

    if not src_cat:
        return f"Error: Unsupported source unit '{from_unit}'."
    if not dst_cat:
        return f"Error: Unsupported target unit '{to_unit}'."
    if src_cat != dst_cat:
        return (
            f"Error: Cannot convert between different categories "
            f"('{from_unit}' is {src_cat}, '{to_unit}' is {dst_cat})."
        )

    if src_cat == "temperature":
        result = _convert_temperature(numeric_value, src, dst)
    else:
        _, table = _LINEAR_UNITS[src_cat]
        base_value = numeric_value * table[src]
        result = base_value / table[dst]

    return f"{numeric_value:g} {from_unit} = {result:.6g} {to_unit}"
