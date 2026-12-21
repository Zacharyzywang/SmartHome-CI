import runpy
import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

from smart_home import __main__ as cli
from smart_home.controller import Command, State, control


class TestChecks(unittest.TestCase):
    def test_normal_run(self):
        with (
            patch.object(sys, "argv", ["smart_home"]),
            redirect_stdout(StringIO()) as out,
        ):
            with self.assertRaises(SystemExit) as exit_status, patch.dict(sys.modules):
                sys.modules.pop("smart_home.__main__", None)
                runpy.run_module("smart_home", run_name="__main__")
            self.assertEqual(exit_status.exception.code, 0)
        self.assertIn("0/288", out.getvalue())
        self.assertIn("5.550 kWh", out.getvalue())

    def test_excess_energy_fails(self):
        with (
            patch.object(sys, "argv", ["smart_home", "energy"]),
            patch.object(cli, "energy_wh", return_value={"ac": 6000}),
            redirect_stdout(StringIO()) as out,
        ):
            self.assertEqual(cli.main(), 1)
        self.assertIn("FAIL", out.getvalue())

    def test_conflict_fails(self):
        state = State(30, True, True, False, False, "home")
        opposing = [Command("ac", True, "hot"), Command("ac", False, "open window")]
        with (
            patch.object(sys, "argv", ["smart_home", "conflicts"]),
            patch.object(cli, "scenarios", return_value=[state]),
            patch.object(cli, "rules", return_value=opposing),
            patch("smart_home.controller.rules", return_value=opposing),
            redirect_stdout(StringIO()) as out,
        ):
            self.assertEqual(cli.main(), 1)
            with self.assertRaisesRegex(ValueError, "Conflicting commands"):
                control(state)
        self.assertIn("open window", out.getvalue())
