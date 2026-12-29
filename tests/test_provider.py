"""Against answers kept here, in the real Airflow, and once against the real server (-m live)."""

from __future__ import annotations

import pytest

from skip_the_rest_provider import get_provider_info
from skip_the_rest_provider._compat import AirflowException
from skip_the_rest_provider.hook import API_URL, SkipTheRestHook
from skip_the_rest_provider.operators import SoftwareCostOperator
from skip_the_rest_provider.sensors import SoftwarePriceSensor

COST = {
    "tool": "acme",
    "name": "Acme",
    "costs": {
        "says": "$84 a month",
        "a_month": 84,
        "a_year": 1008,
        "currency": "usd",
        "plan": "Standard",
        "paid": "by the month",
        "how": "Standard: 7 people at $12 a month.",
        "seen_at": [
            {"page": "https://acme.test/pricing", "words": "$12 /seat/mo", "seen": "2026-12-27"}
        ],
    },
}
UNKNOWN = {"error": "We don't have “nope”."}


def answer(costs):
    return {"tool": "acme", "name": "Acme", "costs": costs}


def test_one_row_per_tool_and_size(requests_mock):
    m = requests_mock.get(f"{API_URL}/cost", json=COST)
    rows = SoftwareCostOperator(
        task_id="t",
        pay="month",
        software=[
            {"tool": "acme", "people": 7},
            {"tool": " acme ", "people": "7"},
            {"tool": "acme", "people": 20},
        ],
    ).execute({})
    assert [r["people"] for r in rows] == [7, 20]
    assert rows[0]["a_month"] == 84
    assert rows[0]["source_url"] == "https://acme.test/pricing"
    assert m.request_history[0].qs == {"tool": ["acme"], "people": ["7"], "pay": ["month"]}


def test_unknown_tool_fails_in_the_words_of_the_api_or_is_left_out(requests_mock):
    requests_mock.get(f"{API_URL}/cost?tool=acme", json=COST)
    requests_mock.get(f"{API_URL}/cost?tool=nope", status_code=404, json=UNKNOWN)
    software = [{"tool": "nope", "people": 1}, {"tool": "acme", "people": 7}]
    with pytest.raises(AirflowException, match="We don't have"):
        SoftwareCostOperator(task_id="a", software=software).execute({})
    rows = SoftwareCostOperator(task_id="b", software=software, skip_unknown=True).execute({})
    assert [r["tool"] for r in rows] == ["acme"]


def test_a_server_error_is_never_left_out(requests_mock):
    requests_mock.get(f"{API_URL}/cost", status_code=503, text="busy")
    with pytest.raises(AirflowException, match="answered 503"):
        SoftwareCostOperator(
            task_id="t", software=[{"tool": "acme", "people": 7}], skip_unknown=True
        ).execute({})


@pytest.mark.parametrize("software", [[], "acme", None])
def test_software_must_be_a_list(software):
    with pytest.raises(AirflowException, match="must be a list"):
        SoftwareCostOperator(task_id="t", software=software).execute({})


@pytest.mark.parametrize(
    ("costs", "expected", "moved"),
    [
        ({"says": "$84 a month", "a_month": 84}, 84, False),
        ({"says": "$84 a month", "a_month": 84}, "84.00", False),
        ({"says": "$96 a month", "a_month": 96}, 84, True),
        ({"says": "free", "a_month": None}, 0, False),
        ({"says": "free", "a_month": 0}, 12, True),
        ({"says": "on request"}, 84, True),
    ],
)
def test_the_sensor_waits_for_another_price(requests_mock, costs, expected, moved):
    requests_mock.get(f"{API_URL}/cost", json=answer(costs))
    sensor = SoftwarePriceSensor(task_id="t", tool="acme", people="7", a_month=expected)
    assert sensor.poke({}) is moved


def test_changes(requests_mock):
    change = {"day": "2026-12-20", "tool": "acme", "says": "Standard went from $10 to $12"}
    requests_mock.get(f"{API_URL}/changed", json={"since": "2026-12-01", "changes": [change]})
    assert SkipTheRestHook().changed("2026-12-01") == [change]


def test_airflow_finds_the_provider():
    from airflow.providers_manager import ProvidersManager

    info = ProvidersManager().providers["airflow-provider-skip-the-rest"]
    assert info.version == get_provider_info()["versions"][0]


def test_the_example_is_a_dag():
    from skip_the_rest_provider.example_dags import example_skip_the_rest as m

    dag = m.example_skip_the_rest()
    assert set(dag.task_ids) == {"costs", "within_budget"}


@pytest.mark.live
def test_real_server():
    row = SkipTheRestHook().cost("calendly", 7)
    assert row["tool"] == "calendly"
    assert row["says"]
    assert row["source_url"].startswith("https://")
