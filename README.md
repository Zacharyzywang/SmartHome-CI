# SmartHome-CI

A Python 3.11+ simulator for a single room. All sensor inputs are synthetic.
The simulator has no network access requirements and controls no physical devices.

## Run from the project directory

    python3 -m smart_home
    python3 -m smart_home energy
    python3 -m smart_home conflicts
    python3 -m unittest discover -s tests -v

The first command runs both checks. An unsuccessful check exits with status 1.
For pytest and line coverage, use an isolated environment:

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python -m pytest --cov=smart_home --cov-report=term-missing tests/

## Controller

Each interval starts with every device off. Away mode or an empty room turns
everything off. With occupants present and windows closed, the purifier runs
and temperatures above 28 C trigger cooling. Above 24 C the fan runs when
cooling is unavailable or unnecessary. Sleep mode suppresses lights and TV.
In home mode, darkness triggers lighting and nighttime triggers TV viewing.

## Energy regression

The schedule in data/daily_scenarios.json repeats each state until the next
start time. The 96 intervals last 15 minutes each. Rated power is constant
while on. This estimate excludes standby power, weather and thermostat cycling.

| Device | Assumed watts | Hours on | Wh |
|---|---:|---:|---:|
| AC | 1200 | 3 | 3600 |
| Light | 40 | 5 | 200 |
| Fan | 60 | 10 | 600 |
| Purifier | 50 | 13 | 650 |
| TV | 100 | 5 | 500 |

The fixed reference in data/energy_baseline.json is 5550 Wh. A result above
5827.5 Wh fails. Compare revisions with the same schedule and power assumptions.
Review any baseline change separately. A reduction alone cannot prove comfort
or correct behavior, so run the functional tests as well.

## Rule conflicts

The checker compares simultaneous ON and OFF requests before applying commands.
It reports the offending state, device and rule names. Six temperatures
(15, 20, 25, 28, 29, 35 C), four independent binary sensors and three modes
give 288 scenarios, including inconsistent occupancy and mode signals.
This covers the listed combinations, not every temperature or time transition.
The tests inject opposing commands and an over-budget result to check failure paths.

## GitHub Actions

Each workflow runs on pushes to main, pull requests targeting main, or a manual
dispatch. Open Actions, select a run and read its Summary or download its artifact.

| Workflow | Failure condition | Artifact |
|---|---|---|
| Unit Tests and Coverage | A test fails | HTML coverage report |
| Energy Regression | Simulated energy exceeds the reference by more than 5% | Per-device energy and total |
| Automation Rule Conflicts | Opposing commands occur in a scenario | Scenario count and conflicting commands |

Coverage is reported without a minimum threshold. The energy baseline is fixed
in the repository and is never updated automatically by CI.
