"""Normalize screenshot and highlight padding in top, right, bottom, left order."""

import math


def buffer_sides(value, label='buffer'):
    sides = value if isinstance(value, list) else [value] * 4
    if len(sides) != 4 or any(
        type(side) not in (int, float) or not math.isfinite(side) or side < 0
        for side in sides
    ):
        raise ValueError(
            f'{label} must be a nonnegative finite number or a list of four '
            'nonnegative finite numbers [top, right, bottom, left].'
        )
    return tuple(sides)
