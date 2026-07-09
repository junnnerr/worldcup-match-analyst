#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path

CURRENT_FILE = Path(__file__).resolve()
SKILL_DIR = CURRENT_FILE.parent.parent
RUNTIME_DIR = SKILL_DIR / "runtime"

if str(RUNTIME_DIR) not in sys.path:
    sys.path.insert(0, str(RUNTIME_DIR))

from worldcup_match_analyst.analyzer import build_analysis
from worldcup_match_analyst.config import load_settings
from worldcup_match_analyst.match_resolver import resolve_match
from worldcup_match_analyst.providers.football_data import FootballDataClient, FootballDataError
from worldcup_match_analyst.providers.odds_api import OddsApiClient, OddsApiError
from worldcup_match_analyst.renderer import render_xiaohongshu_brief


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze a single World Cup match.")
    parser.add_argument("home_team", nargs="?")
    parser.add_argument("away_team", nargs="?")
    parser.add_argument("--date", dest="match_date")
    parser.add_argument("--focus-player", dest="focus_player", default="明星球员")
    parser.add_argument("--stage", dest="match_stage", choices=["group", "knockout"])
    parser.add_argument("--sport-key", dest="sport_key")
    parser.add_argument("--list-sports", action="store_true")
    parser.add_argument("--list-events", action="store_true")
    parser.add_argument("--list-football-matches", action="store_true")
    parser.add_argument("--output-format", choices=["json", "xhs"], default="json")
    args = parser.parse_args()

    settings = load_settings(SKILL_DIR)
    if not args.home_team or not args.away_team:
        print(
            json.dumps(
                {
                    "error": {
                        "code": "INVALID_REQUEST",
                        "message": "home_team 和 away_team 为必填字段。",
                        "retryable": False,
                    }
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1

    odds_client = (
        OddsApiClient(
            api_key=settings.odds_api_key,
            timeout_ms=settings.http_timeout_ms,
        )
        if settings.odds_api_key
        else None
    )
    football_client = (
        FootballDataClient(
            api_key=settings.football_data_api_key,
            timeout_ms=settings.http_timeout_ms,
        )
        if settings.football_data_api_key
        else None
    )

    try:
        if args.list_sports:
            if not odds_client:
                raise OddsApiError("未配置 ODDS_API_KEY，无法列出 Odds sport key。")
            print(
                json.dumps(
                    odds_client.find_world_cup_sports(),
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0

        if args.list_football_matches:
            if not football_client:
                raise FootballDataError("未配置 FOOTBALL_DATA_API_KEY，无法列出官方比赛列表。")
            raw_matches = football_client.list_world_cup_matches(
                date_from=args.match_date,
                date_to=args.match_date,
            )
            print(json.dumps(raw_matches, ensure_ascii=False, indent=2))
            return 0

        sport_key = args.sport_key or (_select_sport_key(odds_client) if odds_client else None)
        if args.list_events:
            if not odds_client or not sport_key:
                raise OddsApiError("未配置 ODDS_API_KEY，无法列出 Odds 赛事。")
            print(
                json.dumps(
                    odds_client.list_events(sport_key),
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0

        football_match = _load_football_match(football_client, args.home_team, args.away_team, args.match_date)
        odds_match = None
        event_odds = None

        if odds_client and sport_key:
            odds_match, event_odds = _load_odds_match(
                odds_client=odds_client,
                sport_key=sport_key,
                home_team=args.home_team,
                away_team=args.away_team,
                match_date=(football_match or {}).get("match_date") or args.match_date,
            )
    except LookupError as exc:
        print(
            json.dumps(
                {
                    "error": {
                        "code": str(exc),
                        "message": "未找到唯一匹配比赛，请补充日期或明确赛事。",
                        "retryable": False,
                    }
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 2
    except FootballDataError as exc:
        print(
            json.dumps(
                {
                    "error": {
                        "code": "DATA_SOURCE_UNAVAILABLE",
                        "message": f"官方比赛数据源不可用：{exc}",
                        "retryable": True,
                    }
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 3
    except OddsApiError as exc:
        print(
            json.dumps(
                {
                    "error": {
                        "code": "DATA_SOURCE_UNAVAILABLE",
                        "message": f"赔率数据源不可用：{exc}",
                        "retryable": True,
                    }
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 4

    normalized_match = _build_match_payload(
        football_match=football_match,
        odds_match=odds_match,
        home_display_name=args.home_team,
        away_display_name=args.away_team,
        explicit_stage=args.match_stage,
        sport_key=sport_key,
        fallback_match_date=args.match_date,
    )
    market_context = _build_market_context(
        normalized_match=normalized_match,
        odds_client=odds_client,
        event_odds=event_odds,
        odds_match=odds_match,
    )
    recent_form = _load_recent_form(
        football_client=football_client,
        football_match=football_match,
        normalized_match=normalized_match,
    )
    data_sources = {
        "l1_match_data": football_match is not None,
        "l2_market_data": event_odds is not None,
        "l3_enrichment": False,
    }
    limitations = _build_limitations(football_match is not None, event_odds is not None)
    data_completeness = _infer_data_completeness(data_sources)
    setup_guidance = _build_setup_guidance() if not settings.football_data_api_key and not settings.odds_api_key else None

    result = build_analysis(
        match=normalized_match,
        market_context=market_context,
        runtime_mode=settings.runtime_mode,
        data_completeness=data_completeness,
        focus_player=args.focus_player,
        data_sources=data_sources,
        limitations=limitations,
        recent_form=recent_form,
        setup_guidance=setup_guidance,
    )
    if args.output_format == "xhs":
        print(render_xiaohongshu_brief(result))
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def _select_sport_key(client: OddsApiClient | None) -> str:
    if client is None:
        raise OddsApiError("未配置 ODDS_API_KEY")
    sports = client.find_world_cup_sports()
    if not sports:
        raise OddsApiError("未发现可用的 World Cup sport key")
    return sports[0]["key"]


def _load_football_match(
    football_client: FootballDataClient | None,
    home_team: str,
    away_team: str,
    match_date: str | None,
) -> dict | None:
    if football_client is None:
        return None
    date_from, date_to = _expand_date_window(match_date)
    raw_matches = football_client.list_world_cup_matches(date_from=date_from, date_to=date_to)
    normalized_matches = [football_client.normalize_match(item) for item in raw_matches]
    return resolve_match(
        home_team=home_team,
        away_team=away_team,
        match_date=None,
        events=normalized_matches,
    )


def _load_odds_match(
    odds_client: OddsApiClient,
    sport_key: str,
    home_team: str,
    away_team: str,
    match_date: str | None,
) -> tuple[dict, dict]:
    events = odds_client.list_events(sport_key)
    match = resolve_match(
        home_team=home_team,
        away_team=away_team,
        match_date=match_date,
        events=events,
    )
    event_odds = odds_client.get_event_odds(
        sport_key=sport_key,
        event_id=match["id"],
    )
    return match, event_odds


def _build_match_payload(
    football_match: dict | None,
    odds_match: dict | None,
    home_display_name: str,
    away_display_name: str,
    explicit_stage: str | None,
    sport_key: str | None,
    fallback_match_date: str | None,
) -> dict:
    primary = football_match or odds_match or {}
    return {
        "home_team": primary.get("home_team") or primary.get("homeTeam", {}).get("name") or home_display_name,
        "home_display_name": home_display_name,
        "away_team": primary.get("away_team") or primary.get("awayTeam", {}).get("name") or away_display_name,
        "away_display_name": away_display_name,
        "competition": primary.get("competition", "World Cup"),
        "match_stage": explicit_stage or primary.get("match_stage") or _infer_stage_from_sport(sport_key or ""),
        "match_date": primary.get("match_date") or primary.get("commence_time", "")[:10] or fallback_match_date,
    }


def _build_market_context(
    normalized_match: dict,
    odds_client: OddsApiClient | None,
    event_odds: dict | None,
    odds_match: dict | None,
) -> dict:
    if odds_client and event_odds and odds_match:
        favorite_team = _pick_favorite_team(odds_match, event_odds)
        underdog_team = (
            odds_match["away_team"] if favorite_team == odds_match["home_team"] else odds_match["home_team"]
        )
        return odds_client.summarize_market(event_odds, favorite_team, underdog_team)

    # No market data: keep the stance conservative and explicit in limitations.
    return {
        "favorite_team": normalized_match["home_team"],
        "favorite_probability": 52,
        "underdog_probability": 22,
        "draw_probability": 26,
        "over_2_5_probability": 46,
    }


def _build_limitations(has_l1: bool, has_l2: bool) -> list[str]:
    limitations: list[str] = []
    if not has_l1 and not has_l2:
        limitations.append("当前为离线模式，未接入官方比赛数据和市场概率数据。")
    if has_l1 and not has_l2:
        limitations.append("当前只有官方比赛上下文，未接入市场概率，结论会更保守。")
    if has_l2 and not has_l1:
        limitations.append("当前为基础实时模式，阵容与伤停信息未做独立核验。")
    return limitations


def _build_setup_guidance() -> dict:
    return {
        "message": "当前是离线分析。配置 FOOTBALL_DATA_API_KEY 和 ODDS_API_KEY 后，能补上官方比赛上下文、市场概率和更可靠的竞猜方案。",
        "providers": [
            {
                "name": "football-data.org",
                "signup_url": "https://www.football-data.org/client/register",
                "docs_url": "https://www.football-data.org/documentation/quickstart",
            },
            {
                "name": "The Odds API",
                "signup_url": "https://the-odds-api.com/",
                "docs_url": "https://the-odds-api.com/liveapi/guides/v4/",
            },
        ],
        "quick_setup": [
            "1. 打开上面的官方地址注册并获取 API key。",
            "2. 直接把两个 key 发我，我可以帮你写进环境配置，不用你自己改文件。",
            "3. 配好以后我再帮你重跑同一场分析，结论会比离线版更稳，也会多出官方比赛信息和市场参考。",
        ],
    }


def _load_recent_form(
    football_client: FootballDataClient | None,
    football_match: dict | None,
    normalized_match: dict,
) -> dict | None:
    if football_client is None or football_match is None:
        return None

    raw = football_match.get("raw", {})
    home_team_meta = raw.get("homeTeam", {})
    away_team_meta = raw.get("awayTeam", {})
    home_team_id = home_team_meta.get("id")
    away_team_id = away_team_meta.get("id")
    if not home_team_id or not away_team_id:
        return None

    match_date = normalized_match.get("match_date")
    date_from, date_to = _recent_form_window(match_date)
    home_matches = football_client.list_team_matches(
        team_id=home_team_id,
        date_from=date_from,
        date_to=date_to,
        limit=5,
    )
    away_matches = football_client.list_team_matches(
        team_id=away_team_id,
        date_from=date_from,
        date_to=date_to,
        limit=5,
    )
    home_summary = football_client.summarize_recent_form(normalized_match["home_team"], home_matches)
    away_summary = football_client.summarize_recent_form(normalized_match["away_team"], away_matches)

    return {
        "home": home_summary["summary"],
        "away": away_summary["summary"],
        "comparison": _compare_recent_form(
            home_display_name=normalized_match["home_display_name"],
            away_display_name=normalized_match["away_display_name"],
            home_summary=home_summary,
            away_summary=away_summary,
        ),
    }


def _infer_data_completeness(data_sources: dict[str, bool]) -> str:
    if data_sources["l1_match_data"] and data_sources["l2_market_data"]:
        return "high"
    if data_sources["l1_match_data"] or data_sources["l2_market_data"]:
        return "medium"
    return "limited"


def _expand_date_window(match_date: str | None) -> tuple[str | None, str | None]:
    if not match_date:
        return None, None
    parsed = date.fromisoformat(match_date)
    return (
        (parsed - timedelta(days=1)).isoformat(),
        (parsed + timedelta(days=1)).isoformat(),
    )


def _recent_form_window(match_date: str | None) -> tuple[str | None, str | None]:
    if not match_date:
        return None, None
    parsed = date.fromisoformat(match_date)
    return (
        (parsed - timedelta(days=180)).isoformat(),
        (parsed - timedelta(days=1)).isoformat(),
    )


def _compare_recent_form(
    home_display_name: str,
    away_display_name: str,
    home_summary: dict,
    away_summary: dict,
) -> str:
    home_points = home_summary["wins"] * 3 + home_summary["draws"]
    away_points = away_summary["wins"] * 3 + away_summary["draws"]
    home_goal_diff = home_summary["goals_for"] - home_summary["goals_against"]
    away_goal_diff = away_summary["goals_for"] - away_summary["goals_against"]

    if home_points > away_points or home_goal_diff > away_goal_diff:
        edge_team = home_display_name
        other_team = away_display_name
    elif away_points > home_points or away_goal_diff > home_goal_diff:
        edge_team = away_display_name
        other_team = home_display_name
    else:
        return (
            f"{home_display_name}近况是{home_summary['summary']}"
            f"{away_display_name}近况是{away_summary['summary']}"
            "两边近期走势接近，比赛更可能回到执行细节。"
        )

    return (
        f"{home_display_name}近况是{home_summary['summary']}"
        f"{away_display_name}近况是{away_summary['summary']}"
        f"{edge_team}近期拿分效率和净胜球表现更稳，{other_team}则更依赖比赛内容兑现。"
    )


def _pick_favorite_team(match: dict, event_odds: dict) -> str:
    best_team = match["home_team"]
    best_probability = -1.0
    for bookmaker in event_odds.get("bookmakers", []):
        for market in bookmaker.get("markets", []):
            if market.get("key") != "h2h":
                continue
            total_inverse = 0.0
            normalized: list[tuple[str, float]] = []
            for outcome in market.get("outcomes", []):
                price = outcome.get("price")
                name = outcome.get("name")
                if not name or not isinstance(price, (int, float)) or price <= 0:
                    continue
                inverse = 1 / float(price)
                total_inverse += inverse
                normalized.append((name, inverse))
            if total_inverse <= 0:
                continue
            for name, inverse in normalized:
                probability = inverse / total_inverse
                if probability > best_probability:
                    best_probability = probability
                    best_team = name
    return best_team


def _infer_stage_from_sport(sport_key: str) -> str:
    key = sport_key.lower()
    if "women" in key:
        return "knockout"
    return "knockout"


if __name__ == "__main__":
    raise SystemExit(main())
