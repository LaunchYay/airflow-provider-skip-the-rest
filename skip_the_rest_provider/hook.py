"""Hook for the free API of Skip The Rest. It needs no key, so it needs no connection."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import requests

from skip_the_rest_provider import __version__
from skip_the_rest_provider._compat import AirflowException, BaseHook

API_URL = "https://skiptherest.com/api"
WORDS = ("says", "a_month", "a_year", "once", "currency", "plan", "paid", "how")


class SkipTheRestHook(BaseHook):
    """
    Ask what a tool costs for so many people.

    :param api_url: The address of the API. Only another one for tests.
    :param timeout: Seconds to wait for an answer.
    """

    def __init__(self, api_url: str = API_URL, timeout: float = 30, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.api_url = api_url.rstrip("/")
        self.timeout = timeout

    def get(self, path: str, **params: Any) -> dict[str, Any]:
        """One question. A refusal is raised in the API's own words."""
        try:
            answer = requests.get(
                f"{self.api_url}/{path}",
                params={k: v for k, v in params.items() if v is not None},
                headers={"User-Agent": f"airflow-provider-skip-the-rest/{__version__}"},
                timeout=self.timeout,
            )
        except requests.RequestException as e:
            raise AirflowException(f"Skip The Rest didn't answer: {type(e).__name__}") from e
        try:
            body = answer.json()
        except ValueError:
            body = {}
        if not answer.ok or not isinstance(body, dict) or not body:
            why = body.get("error") if isinstance(body, dict) else None
            raise AirflowException(why or f"Skip The Rest answered {answer.status_code}")
        return body

    def cost(self, tool: str, people: int, pay: str | None = None) -> dict[str, Any]:
        """
        What one tool costs for so many people, as one flat row that fits a table.

        ``a_month`` and ``a_year`` are None where the maker names no price; ``says`` tells why.
        """
        body = self.get("cost", tool=tool, people=people, pay=pay)
        costs = body.get("costs") or {}
        seen = (costs.get("seen_at") or [{}])[0]
        return {
            "tool": body["tool"],
            "name": body.get("name"),
            "people": int(people),
            "read_on": datetime.now(timezone.utc).date().isoformat(),
            **{k: costs.get(k) for k in WORDS},
            "source_url": seen.get("page"),
            "source_words": seen.get("words"),
            "source_seen": seen.get("seen"),
        }

    def changed(self, since: str, tool: str | None = None) -> list[dict[str, Any]]:
        """Prices, plans and limits that changed since a day (YYYY-MM-DD), of one tool or of all."""
        return self.get("changed", since=since, tool=tool).get("changes") or []
