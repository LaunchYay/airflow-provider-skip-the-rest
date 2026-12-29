# airflow-provider-skip-the-rest

An [Apache Airflow](https://airflow.apache.org) provider that reads what online software costs for your number of people. Each price comes with the maker's own page, the words that stand there and the day they were last seen.

The data is that of [Skip The Rest](https://skiptherest.com), by its [free API](https://skiptherest.com/api): no key, no account, so there is no connection to set up.

## What you can do with it

- Put what your tools cost by their makers' own prices beside what you really pay.
- See what the bill becomes when the team grows from 8 to 12: ask the same tool twice.
- Keep a history: a daily run gives one row per tool and team size.
- Stop a DAG, or start one, when a price moves.

It covers the kinds of software on [this page](https://skiptherest.com/kinds): booking, CRM, help desks, invoicing, newsletters, time tracking and others that small teams use.

## Install

```bash
pip install git+https://github.com/LaunchYay/airflow-provider-skip-the-rest.git
```

For Airflow 2.10 and later, and 3.x.

## What is in it

**`SoftwareCostOperator`** gives one row per tool and team size, to XCom.

```python
from skip_the_rest_provider.operators import SoftwareCostOperator

costs = SoftwareCostOperator(
    task_id="costs",
    software=[{"tool": "calendly", "people": 7}, {"tool": "acuity-scheduling", "people": 7}],
)
```

A row holds `tool`, `name`, `people`, `read_on`, `says` (the price in words), `a_month`, `a_year`, `once`, `currency`, `plan`, `paid`, `how` (how the sum is made), `source_url`, `source_words` and `source_seen`. With `pay="year"` it takes whatever costs least over a year, with `pay="month"` only what can be stopped any month. A tool that isn't there fails the task in the API's own words; with `skip_unknown=True` it is left out and logged.

**`SoftwarePriceSensor`** waits until a tool no longer costs what you expect.

```python
from skip_the_rest_provider.sensors import SoftwarePriceSensor

moved = SoftwarePriceSensor(
    task_id="calendly_moved",
    tool="calendly",
    people=7,
    a_month=84,
    mode="reschedule",
    poke_interval=24 * 60 * 60,
    timeout=30 * 24 * 60 * 60,
)
```

**`SkipTheRestHook`** is there for your own tasks: `cost(tool, people, pay=None)` and `changed(since, tool=None)`.

A whole DAG with a budget check: [example_skip_the_rest.py](https://github.com/LaunchYay/airflow-provider-skip-the-rest/blob/main/skip_the_rest_provider/example_dags/example_skip_the_rest.py).

## Good to know

- A price stands in the money that its maker asks. Nothing is converted.
- `a_month` is empty where a maker names no price, or where it couldn't be worked out. `says` and `how` tell which of the two.
- Prices are looked at again every 30 days, so read `source_seen` with the price, and ask once a day at most.
- The API takes 120 questions a minute. One row is one question.

## What it sends

The names of the tools you list and the numbers of people, to skiptherest.com, and nothing else. See its [privacy page](https://skiptherest.com/privacy).

## Work on it

```bash
pip install -e . pytest requests-mock
pytest -m "not live"   # without the network
pytest -m live         # asks the real server once
```

Made by the people of Skip The Rest, with the help of an AI agent. MIT licence.
