from __future__ import annotations

from datetime import datetime

TEAM_ALIASES = {
    "argentina": {"argentina", "阿根廷"},
    "belgium": {"belgium", "比利时"},
    "brazil": {"brazil", "巴西"},
    "croatia": {"croatia", "克罗地亚"},
    "england": {"england", "英格兰"},
    "france": {"france", "法国"},
    "germany": {"germany", "德国"},
    "japan": {"japan", "日本"},
    "morocco": {"morocco", "摩洛哥"},
    "norway": {"norway", "挪威"},
    "spain": {"spain", "西班牙"},
    "switzerland": {"switzerland", "瑞士"},
}


def resolve_match(
    home_team: str,
    away_team: str,
    events: list[dict],
    match_date: str | None = None,
) -> dict:
    normalized_home = _normalize_team(home_team)
    normalized_away = _normalize_team(away_team)

    candidates = [
        event
        for event in events
        if _normalize_team(event.get("home_team", "")) == normalized_home
        and _normalize_team(event.get("away_team", "")) == normalized_away
    ]

    if match_date:
        candidates = [
            event
            for event in candidates
            if _event_date(event.get("commence_time")) == match_date
        ]

    if not candidates:
        raise LookupError("MATCH_NOT_FOUND")
    if len(candidates) > 1:
        raise LookupError("MATCH_AMBIGUOUS")

    return candidates[0]


def _normalize_team(value: str) -> str:
    normalized = " ".join(value.lower().replace("-", " ").split())
    for canonical, aliases in TEAM_ALIASES.items():
        if normalized in aliases:
            return canonical
    return normalized


def _event_date(value: str | None) -> str | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00")).date().isoformat()
