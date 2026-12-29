"""Each Monday: what our tools cost by their makers' own prices, and an error above the budget."""

from __future__ import annotations

from datetime import datetime

try:
    from airflow.sdk import dag, task
except ImportError:  # Airflow 2
    from airflow.decorators import dag, task

from skip_the_rest_provider.operators import SoftwareCostOperator


@dag(schedule="0 6 * * 1", start_date=datetime(2026, 1, 1), catchup=False, tags=["example"])
def example_skip_the_rest():
    costs = SoftwareCostOperator(
        task_id="costs",
        software=[
            {"tool": "calendly", "people": 7},
            {"tool": "acuity-scheduling", "people": 7},
        ],
    )

    @task
    def within_budget(rows, budget=200):
        total = {}
        for row in rows:
            if row["a_month"] is not None:
                total[row["currency"]] = total.get(row["currency"], 0) + row["a_month"]
        if any(amount > budget for amount in total.values()):
            raise ValueError(f"Over {budget} a month: {total}")
        return total

    within_budget(costs.output)


example_skip_the_rest()
