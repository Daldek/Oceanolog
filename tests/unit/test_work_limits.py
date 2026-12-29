"""A few values of a call must not keep a server busy for hours or fill its memory.

Each limit is at least five times the largest use known. The tests pin both sides, what
a client of the server is refused and what still runs, and that the command line and
Python have no such limit: there the computer is the caller's own.
"""

import datetime as dt

import pytest

pytest.importorskip("starlette")

from starlette.testclient import TestClient  # noqa: E402
from szkarpawa.server import create_app  # noqa: E402

from oceanolog.tool import TOOL  # noqa: E402


def hours(count):
    start = dt.datetime(1990, 1, 1)
    return [
        (start + dt.timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M:%SZ")
        for i in range(count)
    ]


COUNT = 30 * 8766
WAVES = {
    "times": hours(COUNT),
    "heights_m": [0.1 + (i * 7919 % 999_983) / 1e5 for i in range(COUNT)],
}
DAY = {"times": hours(24), "heights_m": [1.0 + i / 10 for i in range(24)]}
PERIODS = [5.0 + i / 10 for i in range(24)]
ROUND = [15.0 * i for i in range(24)]
FAR = ["0001-01-01T00:00:00Z", "9999-12-30T00:00:00Z"]
STEPS = [0.001 * i for i in range(1, 401)]

UNLIMITED = (
    "wave rose",
    {**DAY, "directions_deg": ROUND, "sectors": 360, "class_bounds_m": STEPS},
    "class_bounds_m",
)
REFUSED = [
    (
        "wave storms",
        {"times": FAR, "heights_m": [1.0, 2.0], "threshold_m": 1.0},
        "times",
    ),
    ("sealevel surge", {"times": FAR, "levels_m": [0.1, 0.2]}, "times"),
    ("heatwave events", {"times": FAR, "temperatures_degc": [1.0, 2.0]}, "times"),
    UNLIMITED,
    (
        "current rose",
        {
            "times": DAY["times"],
            "speeds_m_per_s": DAY["heights_m"],
            "directions_deg": ROUND,
            "sectors": 360,
            "class_bounds_m_per_s": STEPS,
        },
        "class_bounds_m_per_s",
    ),
    (
        "wave joint-frequency",
        {
            **DAY,
            "peak_periods_s": PERIODS,
            "height_bounds_m": STEPS,
            "period_bounds_s": STEPS,
        },
        "height_bounds_m",
    ),
    (
        "wave return-values",
        {**WAVES, "return_periods_years": [2.0 + i for i in range(1_001)]},
        "return_periods_years",
    ),
]
LARGE = [
    # thirty years of hours
    ("wave storms", {**WAVES, "threshold_m": 5.0}),
    ("wave return-values", WAVES),
]


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    """A client of the tool's server, whose runs its worker process computes."""
    app = create_app(TOOL, workers=1, request_limit=10_000)
    with TestClient(app, base_url="http://localhost") as made:
        yield made


def post(client, command, options):
    """Return the answer of the server to a call."""
    return client.post(f"/api/v1/{command.replace(' ', '/')}", json=options)


@pytest.mark.parametrize(("command", "options", "option"), REFUSED)
def test_a_client_that_asks_for_too_much_work_is_refused(
    client, command, options, option
):
    answer = post(client, command, options)

    details = answer.json()["details"]
    assert answer.status_code == 400
    assert (details["option"], details["reason"]) == (option, "too_much_work")
    assert details["count"] > details["maximum"]


@pytest.mark.parametrize(("command", "options"), LARGE)
def test_the_largest_realistic_call_still_runs(client, command, options):
    answer = post(client, command, options)

    assert (answer.status_code, answer.json()["status"]) == (200, "ok")


def test_on_the_own_computer_there_is_no_limit():
    command, options, _ = UNLIMITED

    assert TOOL.run_command(command, options).to_dict()["status"] == "ok"
