import json
import unittest
from decimal import Decimal
from pathlib import Path

from smart_home.controller import Command, State, conflicts, control, scenarios
from smart_home.energy import day, energy_wh, within_budget

DATA = Path(__file__).resolve().parents[1] / "data"


class TestHome(unittest.TestCase):
    def test_cooling_threshold(self):
        self.assertEqual(
            control(State(28, True, False, False, False, "home")), {"purifier", "fan"}
        )
        self.assertEqual(
            control(State(29, True, False, False, False, "home")), {"purifier", "ac"}
        )

    def test_open_window(self):
        self.assertEqual(
            control(State(32, True, True, True, False, "home")), {"fan", "light"}
        )

    def test_sleep(self):
        self.assertEqual(
            control(State(24, True, False, True, True, "sleep")), {"purifier"}
        )

    def test_away_or_empty(self):
        for occupied, mode in [(True, "away"), (False, "home")]:
            self.assertEqual(
                control(State(35, occupied, False, True, True, mode)), set()
            )

    def test_opposite_commands(self):
        commands = [Command("ac", True, "cool"), Command("ac", False, "away")]
        self.assertEqual(conflicts(commands), {"ac": {"on": ["cool"], "off": ["away"]}})

    def test_matrix(self):
        states = set(scenarios())
        self.assertEqual(len(states), 288)
        for state in states:
            self.assertFalse({"ac", "fan"} <= control(state), state)

    def test_bad_sensor_data(self):
        with self.assertRaises(ValueError):
            State(25, "false", False, True, True, "home")
        with self.assertRaises(ValueError):
            State(25, True, False, True, True, "unknown")

    def test_schedule(self):
        rows = json.loads((DATA / "daily_scenarios.json").read_text())
        states = day(rows)
        self.assertEqual(len(states), 96)
        self.assertEqual(states[35].mode, "home")
        self.assertEqual(states[36].mode, "away")
        self.assertEqual(
            energy_wh(rows),
            {"ac": 3600, "fan": 600, "purifier": 650, "light": 200, "tv": 500},
        )

    def test_invalid_schedule(self):
        rows = json.loads((DATA / "daily_scenarios.json").read_text())
        for invalid in [[], rows[1:], rows + rows, [dict(rows[0], start="00:01")]]:
            with self.assertRaises(ValueError):
                day(invalid)

    def test_budget_limit(self):
        self.assertTrue(within_budget(Decimal("5827.5"), 5550, 5))
        self.assertFalse(within_budget(5828, 5550, 5))
        with self.assertRaises(ValueError):
            within_budget(1, 0, 5)
