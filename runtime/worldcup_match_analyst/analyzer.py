from __future__ import annotations


def build_analysis(
    match: dict,
    market_context: dict,
    runtime_mode: str,
    data_completeness: str,
    focus_player: str,
    data_sources: dict | None = None,
    limitations: list[str] | None = None,
    recent_form: dict | None = None,
    setup_guidance: dict | None = None,
) -> dict:
    home_team = match["home_team"]
    away_team = match["away_team"]
    home_display_name = match.get("home_display_name", home_team)
    away_display_name = match.get("away_display_name", away_team)
    favorite_team = market_context["favorite_team"]
    underdog_team = away_team if favorite_team == home_team else home_team
    favorite_display_name = home_display_name if favorite_team == home_team else away_display_name
    underdog_display_name = away_display_name if favorite_team == home_team else home_display_name
    favorite_probability = int(market_context["favorite_probability"])
    over_2_5_probability = int(market_context.get("over_2_5_probability", 50))
    upset_probability = int(market_context["underdog_probability"])
    match_stage = match.get("match_stage", "unknown")

    winner_label = (
        f"更看好{favorite_display_name}取胜"
        if favorite_probability >= 60
        else f"更看好{favorite_display_name}不败"
    )
    total_goals_label = "2到3球" if over_2_5_probability >= 45 else "1到2球"
    star_goal_probability = _estimate_star_goal_probability(favorite_probability, match_stage)
    first_scorer_probability = max(51, min(78, favorite_probability - 4))
    penalty_prediction = _build_penalty_prediction(match_stage, favorite_probability)
    upset_label = _format_upset_label(upset_probability)
    recent_form_reason = (
        recent_form["comparison"]
        if recent_form and recent_form.get("comparison")
        else "实时实现首版主要依赖市场共识，近期状态暂以赔率变化吸收后的结果间接表达。"
    )

    resolved_data_sources = data_sources or {
        "l1_match_data": runtime_mode == "enhanced_realtime",
        "l2_market_data": runtime_mode in {"basic_realtime", "enhanced_realtime"},
        "l3_enrichment": False,
    }
    resolved_limitations = limitations or _build_limitations(runtime_mode)
    overall_strength_reason = (
        f"{favorite_display_name}在赔率侧占优，说明整体强度、容错率和阵容厚度更被市场认可。"
        if resolved_data_sources.get("l2_market_data")
        else f"{favorite_display_name}在纸面实力、阵容厚度和大赛经验上更占优，主线判断仍然更稳。"
    )

    result = {
        "match": match,
        "runtime_mode": runtime_mode,
        "data_completeness": data_completeness,
        "data_sources": resolved_data_sources,
        "limitations": resolved_limitations,
        "analysis": {
            "summary": (
                f"这场更看好{favorite_display_name}走主线，整体节奏更像先试探再提速，"
                f"{underdog_display_name}有抵抗力，但主动权仍偏向{favorite_display_name}。"
            ),
            "predictions": {
                "winner_tendency": {
                    "label": winner_label,
                    "probability": favorite_probability,
                    "reason": f"市场初步共识更偏向{favorite_display_name}，主线方向更清晰。",
                },
                "total_goals": {
                    "label": total_goals_label,
                    "probability": max(over_2_5_probability, 52),
                    "reason": "主流大小球倾向集中在常见区间，极端大开大合预期不高。",
                },
                "star_first_half_goal": {
                    "label": f"{focus_player}上半场不进球" if star_goal_probability < 50 else f"{focus_player}上半场进球",
                    "probability": star_goal_probability if star_goal_probability >= 50 else 100 - star_goal_probability,
                    "reason": "上半场通常更看比赛试探深度，强势方也未必一开场就把节奏打满。",
                },
                "first_scorer_side": {
                    "label": f"{favorite_display_name}先破门",
                    "probability": first_scorer_probability,
                    "reason": f"{favorite_display_name}更可能先把压制力换成禁区内高质量机会。",
                },
                "penalty_shootout": penalty_prediction,
                "upset_risk": {
                    "label": upset_label,
                    "probability": upset_probability,
                    "reason": f"{underdog_display_name}并非没有反击窗口，但当前更像需要效率拉满才有机会翻盘。",
                },
            },
            "reasons": {
                "overall_strength": overall_strength_reason,
                "recent_form": recent_form_reason,
                "key_players": f"{focus_player}所在一侧更容易拿到主动进攻回合，但个人项仍需防止被过度放大。",
                "tactical_matchup": f"{underdog_display_name}如果想制造冷门，更可能依赖回收后的快速反击，而不是长时间正面对攻。",
            },
            "upset_warning": (
                f"如果{favorite_display_name}迟迟无法把控球优势转成有效射门，"
                f"{underdog_display_name}就有机会把比赛拖进它更舒服的低波动区间。"
            ),
            "human_advice": f"这场优先顺着{favorite_display_name}方向看，不建议一上来就硬找大冷。"
        },
    }
    if setup_guidance:
        result["setup_guidance"] = setup_guidance
    return result
def _estimate_star_goal_probability(favorite_probability: int, match_stage: str) -> int:
    baseline = 32 if match_stage == "knockout" else 36
    swing = max(0, min(18, favorite_probability - 50))
    return baseline + swing // 2


def _build_penalty_prediction(match_stage: str, favorite_probability: int) -> dict:
    if match_stage == "group":
        return {
            "label": "不适用",
            "probability": None,
            "reason": "小组赛没有点球大战决胜机制。",
            "applicability": "not_applicable",
        }

    probability = max(18, min(42, 38 - (favorite_probability - 50) // 2))
    label = "倾向进入点球大战" if probability >= 50 else "倾向不进入点球大战"
    return {
        "label": label,
        "probability": probability,
        "reason": "淘汰赛天然更谨慎，但强弱差并不极端时才更容易把比赛拖到最后。",
        "applicability": "applicable",
    }


def _format_upset_label(probability: int) -> str:
    if probability <= 20:
        return "低爆冷风险"
    if probability <= 40:
        return "中爆冷风险"
    return "高爆冷风险"


def _build_limitations(runtime_mode: str) -> list[str]:
    if runtime_mode == "enhanced_realtime":
        return []
    if runtime_mode == "basic_realtime":
        return ["当前为基础实时模式，阵容与伤停信息未做独立核验。"]
    return ["当前为离线模式，未接入外部实时数据源。"]
