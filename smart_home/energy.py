from datetime import time
from decimal import Decimal

from .controller import WATTS, State, control


def day(rows):
    """Expand ordered start times into 96 quarter-hour states."""
    changes = {}
    for row in rows:
        fields = row.copy()
        start = fields.pop("start")
        clock = time.fromisoformat(start)
        slot = clock.hour * 4 + clock.minute // 15
        if (
            start != clock.strftime("%H:%M")
            or clock.minute % 15
            or slot <= max(changes, default=-1)
        ):
            raise ValueError("Use strictly increasing HH:MM quarter-hour start times")
        changes[slot] = State(**fields)
    if 0 not in changes:
        raise ValueError("Schedule must start at 00:00")
    result = []
    state = changes[0]
    for slot in range(96):
        state = changes.get(slot, state)
        result.append(state)
    return result


def energy_wh(rows):
    totals = dict.fromkeys(WATTS, Decimal(0))
    for state in day(rows):
        for device in control(state):
            totals[device] += Decimal(WATTS[device]) / 4
    return totals


def within_budget(actual, baseline, percent):
    if baseline <= 0 or percent < 0:
        raise ValueError("Expected a positive baseline and nonnegative tolerance")
    return actual * 100 <= baseline * (100 + percent)
