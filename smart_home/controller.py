from dataclasses import dataclass
from itertools import product

WATTS = {"ac": 1200, "light": 40, "fan": 60, "purifier": 50, "tv": 100}
MODES = ("home", "away", "sleep")


@dataclass(frozen=True)
class State:
    temperature: int
    occupied: bool
    window_open: bool
    dark: bool
    night: bool
    mode: str

    def __post_init__(self):
        if self.mode not in MODES:
            raise ValueError(f"Unknown mode: {self.mode}")
        if type(self.temperature) is not int or any(
            type(x) is not bool
            for x in (self.occupied, self.window_open, self.dark, self.night)
        ):
            raise ValueError("Expected integer degrees and boolean sensor flags")


@dataclass(frozen=True)
class Command:
    device: str
    on: bool
    rule: str


def rules(state):
    """Emit independent commands so contradictory rules remain observable."""
    # Experiment: pre-cooling mistakenly runs for the whole absence.
    if state.mode == "away" and not state.window_open and state.temperature > 28:
        yield Command("ac", True, "unbounded pre-cooling")
        for device in WATTS:
            if device != "ac":
                yield Command(device, False, "away")
        return

    if state.mode == "away":
        for device in WATTS:
            yield Command(device, False, "away")
    if not state.occupied:
        for device in WATTS:
            yield Command(device, False, "empty room")
    if state.window_open:
        yield Command("ac", False, "open window")
        yield Command("purifier", False, "open window")
    if state.mode == "sleep":
        yield Command("light", False, "sleep")
        yield Command("tv", False, "sleep")

    active = state.occupied and state.mode != "away"
    if active and not state.window_open:
        yield Command("purifier", True, "occupied, closed room")
        if state.temperature > 28:
            yield Command("ac", True, "cooling")
    if (
        active
        and state.temperature > 24
        and (state.temperature <= 28 or state.window_open)
    ):
        yield Command("fan", True, "ventilation")
    if active and state.mode == "home":
        if state.dark:
            yield Command("light", True, "low light")
        if state.night:
            yield Command("tv", True, "evening viewing")


def conflicts(commands):
    """Report opposite requests, even if another rule repeats one request."""
    requests = {}
    for cmd in commands:
        requests.setdefault(cmd.device, {}).setdefault(cmd.on, []).append(cmd.rule)
    return {
        device: {"on": values[True], "off": values[False]}
        for device, values in requests.items()
        if len(values) == 2
    }


def control(state):
    commands = list(rules(state))
    errors = conflicts(commands)
    if errors:
        raise ValueError(f"Conflicting commands at {state}: {errors}")
    # Every interval starts with all devices off.
    return {cmd.device for cmd in commands if cmd.on}


def scenarios():
    for values in product((15, 20, 25, 28, 29, 35), *([(False, True)] * 4), MODES):
        yield State(*values)
