import argparse
import json
from pathlib import Path

from .controller import conflicts, rules, scenarios
from .energy import energy_wh, within_budget

DATA = Path(__file__).resolve().parents[1] / "data"


def check_energy():
    config = json.loads((DATA / "energy_baseline.json").read_text())
    totals = energy_wh(json.loads((DATA / "daily_scenarios.json").read_text()))
    actual = sum(totals.values())
    baseline = config["baseline_wh"]
    percent = config["allowed_increase_percent"]
    passed = within_budget(actual, baseline, percent)
    print("Daily energy | 96 intervals of 15 minutes")
    for device, wh in totals.items():
        print(f"  {device:10} {wh / 1000:.3f} kWh")
    print(f"Total: {actual / 1000:.3f} kWh | Baseline: {baseline / 1000:.3f} kWh")
    print(f"Change: {(actual / baseline - 1):+.2%} | Allowed increase: {percent}%")
    print("Energy regression:", "PASS" if passed else "FAIL")
    return passed


def check_conflicts():
    checked = failed = 0
    for state in scenarios():
        checked += 1
        errors = conflicts(rules(state))
        if errors:
            failed += 1
            print(state, errors)
    print(f"Conflicts: {failed}/{checked} scenarios", "FAIL" if failed else "PASS")
    return checked > 0 and failed == 0


def main():
    parser = argparse.ArgumentParser(description="Smart home simulation checks")
    parser.add_argument(
        "check", choices=["energy", "conflicts", "all"], default="all", nargs="?"
    )
    args = parser.parse_args()
    checks = {"conflicts": check_conflicts, "energy": check_energy}
    results = [run() for name, run in checks.items() if args.check in (name, "all")]
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
