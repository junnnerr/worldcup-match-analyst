from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    football_data_api_key: str | None
    odds_api_key: str | None
    default_mode: str
    cache_ttl_seconds: int
    http_timeout_ms: int
    runtime_mode: str
    skill_dir: Path


def load_settings(skill_dir: Path) -> Settings:
    example_values = _parse_env_file(skill_dir / ".env.example")
    local_values = _parse_env_file(skill_dir / ".env.local")

    football_data_api_key = _first_non_empty(
        os.environ.get("FOOTBALL_DATA_API_KEY"),
        local_values.get("FOOTBALL_DATA_API_KEY"),
        example_values.get("FOOTBALL_DATA_API_KEY"),
    )
    odds_api_key = _first_non_empty(
        os.environ.get("ODDS_API_KEY"),
        local_values.get("ODDS_API_KEY"),
        example_values.get("ODDS_API_KEY"),
    )
    default_mode = _first_non_empty(
        os.environ.get("WORLDCUP_ANALYST_DEFAULT_MODE"),
        local_values.get("WORLDCUP_ANALYST_DEFAULT_MODE"),
        example_values.get("WORLDCUP_ANALYST_DEFAULT_MODE"),
        "offline",
    )
    cache_ttl_seconds = _to_int(
        _first_non_empty(
            os.environ.get("WORLDCUP_ANALYST_CACHE_TTL_SECONDS"),
            local_values.get("WORLDCUP_ANALYST_CACHE_TTL_SECONDS"),
            example_values.get("WORLDCUP_ANALYST_CACHE_TTL_SECONDS"),
            "300",
        ),
        fallback=300,
    )
    http_timeout_ms = _to_int(
        _first_non_empty(
            os.environ.get("WORLDCUP_ANALYST_HTTP_TIMEOUT_MS"),
            local_values.get("WORLDCUP_ANALYST_HTTP_TIMEOUT_MS"),
            example_values.get("WORLDCUP_ANALYST_HTTP_TIMEOUT_MS"),
            "8000",
        ),
        fallback=8000,
    )

    runtime_mode = _resolve_runtime_mode(
        football_data_api_key=football_data_api_key,
        odds_api_key=odds_api_key,
        default_mode=default_mode,
    )

    return Settings(
        football_data_api_key=football_data_api_key,
        odds_api_key=odds_api_key,
        default_mode=default_mode,
        cache_ttl_seconds=cache_ttl_seconds,
        http_timeout_ms=http_timeout_ms,
        runtime_mode=runtime_mode,
        skill_dir=skill_dir,
    )


def _parse_env_file(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}

    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def _first_non_empty(*values: str | None) -> str | None:
    for value in values:
        if value is not None and value != "":
            return value
    return None


def _to_int(value: str | None, fallback: int) -> int:
    if value is None:
        return fallback
    try:
        return int(value)
    except ValueError:
        return fallback


def _resolve_runtime_mode(
    football_data_api_key: str | None,
    odds_api_key: str | None,
    default_mode: str,
) -> str:
    if football_data_api_key and odds_api_key:
        return "enhanced_realtime"
    if football_data_api_key or odds_api_key:
        return "basic_realtime"
    return default_mode or "offline"
