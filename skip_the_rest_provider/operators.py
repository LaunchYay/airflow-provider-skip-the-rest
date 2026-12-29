"""Operator that writes down what your tools cost."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from skip_the_rest_provider._compat import AirflowException, BaseOperator
from skip_the_rest_provider.hook import SkipTheRestHook


class SoftwareCostOperator(BaseOperator):
    """
    Give one row per tool and team size: the price, its plan, how the sum is made, the maker's page.

    The rows go to XCom as plain dicts, ready for a table. The API takes 120 questions a minute,
    and one row is one question.

    :param software: ``[{"tool": "calendly", "people": 7}, ...]``. A tool is its name or the
        address of its site. Templated.
    :param pay: ``year`` for whatever costs least over a year, ``month`` for what can be stopped
        any month. Templated.
    :param skip_unknown: Leave out a tool that isn't there and log it, instead of failing.
    """

    template_fields: Sequence[str] = ("software", "pay")

    def __init__(
        self,
        *,
        software: list[dict[str, Any]],
        pay: str | None = None,
        skip_unknown: bool = False,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.software = software
        self.pay = pay
        self.skip_unknown = skip_unknown

    def execute(self, context: Any) -> list[dict[str, Any]]:
        if not isinstance(self.software, list) or not self.software:
            raise AirflowException(
                "software must be a list such as [{'tool': 'calendly', 'people': 7}]"
            )
        hook = SkipTheRestHook()
        rows: list[dict[str, Any]] = []
        for tool, people in dict.fromkeys(
            (str(one["tool"]).strip(), int(one["people"])) for one in self.software
        ):
            try:
                row = hook.cost(tool, people, pay=self.pay)
            except AirflowException as e:
                if not self.skip_unknown or "don't have" not in str(e):
                    raise
                self.log.warning("%s: %s", tool, e)
                continue
            self.log.info("%s for %s: %s", row["name"], people, row["says"])
            rows.append(row)
        return rows
