"""Shared input parsing and result schema for the ten tools."""
from csv import reader
from io import StringIO
import math
import numpy as np


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(raw, low=0, high=1e9, whole=False):
    try:
        n = float(raw)
    except (ValueError, TypeError, OverflowError):
        raise ValueError("Enter a valid number.") from None
    require(low <= n <= high and (not whole or n.is_integer()),
            f"Enter {'a whole number' if whole else 'a number'} between {low} and {high}.")
    return int(n) if whole else n


def rows(raw, columns, limit=5000):
    require(isinstance(raw, str) and len(raw) <= 150000, "Use a CSV under 150,000 characters.")
    data = [r for r in reader(StringIO(raw.strip().lstrip('\ufeff'))) if r and any(r)]
    require(len(data) > 1 and data[0] == columns.split(','), f"Use this CSV header and at least one row: {columns}")
    require(len(data) <= limit + 1, f"Use at most {limit} rows.")
    for i, row in enumerate(data[1:], 2):
        require(len(row) == len(data[0]) and all(0 < len(s.strip()) <= 300 for s in row),
                f"Check missing or long fields on row {i}.")
        yield [s.strip() for s in row]


def report(title, note, metrics, **parts):
    return dict(title=title, note=note, metrics=metrics, **parts)


def table(title, columns, values):
    return dict(title=title, columns=columns.split('|'), rows=list(values))


def chart(labels, **series):
    return dict(labels=list(labels), series={k: np.round(v, 4).tolist() for k, v in series.items()})
