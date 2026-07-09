from __future__ import annotations

import json
import time
from dataclasses import dataclass
from statistics import mean
from urllib.parse import urlencode
from urllib.request import urlopen


class OddsApiError(RuntimeError):
    pass


@dataclass
class OddsApiClient:
    api_key: str
    timeout_ms: int = 4000
    max_retries: int = 2
    base_url: str = "https://api.the-odds-api.com/v4"

    def list_sports(self) -> list[dict]:
        return self._get_json("/sports/", {"apiKey": self.api_key})

    def list_events(self, sport_key: str) -> list[dict]:
        return self._get_json(
            f"/sports/{sport_key}/events",
            {"apiKey": self.api_key, "dateFormat": "iso"},
        )

    def get_event_odds(
        self,
        sport_key: str,
        event_id: str,
        regions: str = "eu",
        markets: str = "h2h,totals",
        odds_format: str = "decimal",
    ) -> dict:
        return self._get_json(
            f"/sports/{sport_key}/events/{event_id}/odds",
            {
                "apiKey": self.api_key,
                "regions": regions,
                "markets": markets,
                "oddsFormat": odds_format,
                "dateFormat": "iso",
            },
        )

    def find_world_cup_sports(self) -> list[dict]:
        sports = self.list_sports()
        return [
            sport
            for sport in sports
            if "world cup" in (sport.get("title", "") + " " + sport.get("description", "")).lower()
        ]

    def summarize_market(self, event_odds: dict, favorite_team: str, underdog_team: str) -> dict:
        h2h_probs: list[dict[str, float]] = []
        totals_probs: list[float] = []

        for bookmaker in event_odds.get("bookmakers", []):
            for market in bookmaker.get("markets", []):
                if market.get("key") == "h2h":
                    outcomes = market.get("outcomes", [])
                    implied = _extract_h2h_probabilities(outcomes)
                    if implied:
                        h2h_probs.append(implied)
                if market.get("key") == "totals":
                    over_probability = _extract_totals_probability(market.get("outcomes", []))
                    if over_probability is not None:
                        totals_probs.append(over_probability)

        favorite_probability = round(mean(item[favorite_team] for item in h2h_probs)) if h2h_probs else 50
        underdog_probability = round(mean(item[underdog_team] for item in h2h_probs)) if h2h_probs else 25
        draw_probability = max(0, 100 - favorite_probability - underdog_probability)
        over_2_5_probability = round(mean(totals_probs)) if totals_probs else 50

        return {
            "favorite_team": favorite_team,
            "favorite_probability": favorite_probability,
            "underdog_probability": underdog_probability,
            "draw_probability": draw_probability,
            "over_2_5_probability": over_2_5_probability,
        }

    def _get_json(self, path: str, params: dict[str, str]) -> dict | list:
        url = f"{self.base_url}{path}?{urlencode(params)}"
        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                with urlopen(url, timeout=self.timeout_ms / 1000) as response:
                    return json.loads(response.read().decode("utf-8"))
            except Exception as exc:  # pragma: no cover - network wrapper
                last_error = exc
                if attempt >= self.max_retries:
                    break
                time.sleep(0.25 * (attempt + 1))
        raise OddsApiError(str(last_error)) from last_error


def _extract_h2h_probabilities(outcomes: list[dict]) -> dict[str, float] | None:
    if not outcomes:
        return None
    raw: dict[str, float] = {}
    total = 0.0
    for outcome in outcomes:
        price = outcome.get("price")
        name = outcome.get("name")
        if not name or not isinstance(price, (int, float)) or price <= 0:
            continue
        implied = 1 / float(price)
        raw[name] = implied
        total += implied
    if not raw or total <= 0:
        return None
    return {name: value / total * 100 for name, value in raw.items()}


def _extract_totals_probability(outcomes: list[dict]) -> float | None:
    over = None
    under = None
    for outcome in outcomes:
        if outcome.get("point") != 2.5:
            continue
        price = outcome.get("price")
        if not isinstance(price, (int, float)) or price <= 0:
            continue
        if outcome.get("name") == "Over":
            over = 1 / float(price)
        if outcome.get("name") == "Under":
            under = 1 / float(price)
    if over is None or under is None:
        return None
    total = over + under
    if total <= 0:
        return None
    return over / total * 100
