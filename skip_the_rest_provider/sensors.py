"""Sensor that waits for a price to move."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from skip_the_rest_provider._compat import BaseSensorOperator
from skip_the_rest_provider.hook import SkipTheRestHook


class SoftwarePriceSensor(BaseSensorOperator):
    """
    Wait until a tool no longer costs what you expect for so many people.

    A price that disappears (on request, or not known any more) counts as moved too. Prices are
    looked at again every 30 days at their source, so asking once a day is enough: set
    ``mode="reschedule"`` and a long ``poke_interval``.

    :param tool: Its name, or the address of its site. Templated.
    :param people: For how many people. Templated.
    :param a_month: What it costs a month now, in the money its maker asks; 0 for free. Templated.
    """

    template_fields: Sequence[str] = ("tool", "people", "a_month")

    def __init__(
        self, *, tool: str, people: int | str, a_month: float | str, **kwargs: Any
    ) -> None:
        super().__init__(**kwargs)
        self.tool = tool
        self.people = people
        self.a_month = a_month

    def poke(self, context: Any) -> bool:
        row = SkipTheRestHook().cost(self.tool, int(self.people))
        now = 0.0 if row["says"] == "free" else row["a_month"]
        self.log.info(
            "%s for %s: %s (%s)", row["name"], self.people, row["says"], row["source_url"]
        )
        return now is None or abs(float(now) - float(self.a_month)) >= 0.005
