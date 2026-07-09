from __future__ import annotations


def render_xiaohongshu_brief(result: dict) -> str:
    match = result["match"]
    analysis = result["analysis"]
    predictions = analysis["predictions"]
    reasons = analysis["reasons"]
    title = _build_title(match)

    lines = [
        title,
        "",
        "一句话总判断",
        analysis["summary"],
        "",
        "六项竞猜结论",
        _format_prediction("胜负倾向", predictions["winner_tendency"]),
        _format_prediction("总进球数", predictions["total_goals"]),
        _format_prediction("明星球员上半场是否进球", predictions["star_first_half_goal"]),
        _format_prediction("哪队先破门", predictions["first_scorer_side"]),
        _format_prediction("是否进入点球大战", predictions["penalty_shootout"]),
        _format_prediction("是否爆冷", predictions["upset_risk"]),
        "",
        "强力理由",
        f"整体实力：{reasons['overall_strength']}",
        f"近期状态：{reasons['recent_form']}",
        f"关键球员：{reasons['key_players']}",
        f"战术克制：{reasons['tactical_matchup']}",
        "",
        "爆冷预警",
        analysis["upset_warning"],
        "",
        "一句人话建议",
        analysis["human_advice"],
    ]
    if result.get("setup_guidance"):
        lines.extend(
            [
                "",
                "想让这份方案更稳",
                result["setup_guidance"]["message"],
            ]
        )
        for provider in result["setup_guidance"].get("providers", []):
            lines.append(
                f"{provider['name']}：{provider['signup_url']}"
            )
        if result["setup_guidance"].get("quick_setup"):
            lines.append("快速配置")
            lines.extend(result["setup_guidance"]["quick_setup"])
    return "\n".join(lines)


def _format_prediction(title: str, item: dict) -> str:
    probability = item["probability"]
    probability_text = "不适用" if probability is None else f"{probability}%"
    return f"{title}：{item['label']}｜概率：{probability_text}｜理由：{item['reason']}"


def _build_title(match: dict) -> str:
    home_team = match.get("home_display_name") or match.get("home_team", "主队")
    away_team = match.get("away_display_name") or match.get("away_team", "客队")
    match_date = match.get("match_date", "")
    stage = match.get("match_stage", "")
    stage_label = "淘汰赛" if stage == "knockout" else "小组赛" if stage == "group" else "赛前分析"
    if match_date:
        return f"{match_date} {home_team} vs {away_team}｜{stage_label}投稿版"
    return f"{home_team} vs {away_team}｜{stage_label}投稿版"
