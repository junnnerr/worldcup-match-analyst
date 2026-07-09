from __future__ import annotations

import json
import time
from dataclasses import dataclass
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class FootballDataError(RuntimeError):
    pass


@dataclass
class FootballDataClient:
    api_key: str
    timeout_ms: int = 8000
    max_retries: int = 2
    base_url: str = "https://api.football-data.org/v4"

    def list_world_cup_matches(
        self,
        date_from: str | None = None,
        date_to: str | None = None,
    ) -> list[dict]:
        params: dict[str, str] = {}
        if date_from:
            params["dateFrom"] = date_from
        if date_to:
            params["dateTo"] = date_to
        payload = self._get_json("/competitions/WC/matches", params)
        return payload.get("matches", [])

    def normalize_match(self, raw_match: dict) -> dict:
        return {
            "id": str(raw_match["id"]),
            "home_team": raw_match.get("homeTeam", {}).get("name", ""),
            "away_team": raw_match.get("awayTeam", {}).get("name", ""),
            "competition": raw_match.get("competition", {}).get("name", "FIFA World Cup"),
            "match_stage": _map_stage(raw_match.get("stage")),
            "match_date": raw_match.get("utcDate", "")[:10],
            "utc_date": raw_match.get("utcDate"),
            "status": raw_match.get("status"),
            "source": "football_data",
            "raw": raw_match,
        }

    def list_team_matches(
        self,
        team_id: int,
        date_from: str | None = None,
        date_to: str | None = None,
        limit: int = 5,
    ) -> list[dict]:
        params: dict[str, str] = {"limit": str(limit), "status": "FINISHED"}
        if date_from:
            params["dateFrom"] = date_from
        if date_to:
            params["dateTo"] = date_to
        payload = self._get_json(f"/teams/{team_id}/matches", params)
        return payload.get("matches", [])

    def summarize_recent_form(self, team_name: str, recent_matches: list[dict]) -> dict:
        wins = 0
        draws = 0
        losses = 0
        goals_for = 0
        goals_against = 0

        for match in recent_matches:
            if match.get("status") != "FINISHED":
                continue
            home_team = match.get("homeTeam", {}).get("name")
            away_team = match.get("awayTeam", {}).get("name")
            full_time = match.get("score", {}).get("fullTime", {})
            home_goals = full_time.get("home")
            away_goals = full_time.get("away")
            if home_goals is None or away_goals is None:
                continue

            if home_team == team_name:
                goals_for += home_goals
                goals_against += away_goals
                if home_goals > away_goals:
                    wins += 1
                elif home_goals == away_goals:
                    draws += 1
                else:
                    losses += 1
            elif away_team == team_name:
                goals_for += away_goals
                goals_against += home_goals
                if away_goals > home_goals:
                    wins += 1
                elif away_goals == home_goals:
                    draws += 1
                else:
                    losses += 1

        total_matches = wins + draws + losses
        summary = (
            f"近{total_matches}场{wins}胜{draws}平{losses}负，"
            f"进{goals_for}球失{goals_against}球。"
            if total_matches
            else "近期官方赛果样本不足。"
        )
        return {
            "wins": wins,
            "draws": draws,
            "losses": losses,
            "goals_for": goals_for,
            "goals_against": goals_against,
            "summary": summary,
        }

    def _get_json(self, path: str, params: dict[str, str]) -> dict:
        query = urlencode(params)
        url = f"{self.base_url}{path}"
        if query:
            url = f"{url}?{query}"
        request = Request(
            url,
            headers={
                "X-Auth-Token": self.api_key,
                "Accept": "application/json",
            },
        )
        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                with urlopen(request, timeout=self.timeout_ms / 1000) as response:
                    return json.loads(response.read().decode("utf-8"))
            except Exception as exc:  # pragma: no cover - network wrapper
                last_error = exc
                if attempt >= self.max_retries:
                    break
                time.sleep(0.25 * (attempt + 1))
        raise FootballDataError(str(last_error)) from last_error


def _map_stage(stage: str | None) -> str:
    if not stage:
        return "unknown"
    normalized = stage.upper()
    if normalized in {"GROUP_STAGE"}:
        return "group"
    if normalized in {
        "LAST_16",
        "QUARTER_FINALS",
        "SEMI_FINALS",
        "THIRD_PLACE",
        "FINAL",
        "ROUND_OF_16",
    }:
        return "knockout"
    return "unknown"
