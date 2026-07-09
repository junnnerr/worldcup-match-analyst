# API 接入契约

## 目标

这份文档定义 `worldcup-match-analyst` 在真正产品化时的最小接口契约。

它不是某个特定框架的代码实现，而是后端、Agent Runtime、工作流编排层都可以共用的输入输出规范。

核心目标：

- 输入字段固定
- 输出结构稳定
- 数据模式透明
- 降级状态显式
- key 缺失时不输出假实时结果

## 推荐调用模式

推荐做成一个“单场分析请求”接口，例如：

- HTTP API
- 内部 service method
- Agent tool wrapper

无论外部形式如何，内部请求对象建议统一。

## 请求对象

### 最小请求字段

```json
{
  "home_team": "Argentina",
  "away_team": "France"
}
```

### 推荐完整请求字段

```json
{
  "home_team": "Argentina",
  "away_team": "France",
  "competition": "FIFA World Cup",
  "match_date": "2026-07-18",
  "match_stage_hint": "knockout",
  "focus_player": "Kylian Mbappe",
  "response_mode": "full",
  "locale": "zh-CN"
}
```

## 请求字段说明

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `home_team` | 是 | 主队名称，或系统约定的球队标识 |
| `away_team` | 是 | 客队名称，或系统约定的球队标识 |
| `competition` | 否 | 赛事名，默认可推断为世界杯上下文 |
| `match_date` | 否 | 比赛日期，避免同名对阵冲突 |
| `match_stage_hint` | 否 | 允许调用方传入 `group` / `knockout` 作为提示 |
| `focus_player` | 否 | 指定关注球员，否则系统自动选择代表性球员 |
| `response_mode` | 否 | `full` / `compact` |
| `locale` | 否 | 默认 `zh-CN` |

## 运行模式字段

每次响应都建议带上：

```json
{
  "runtime_mode": "offline",
  "data_completeness": "limited"
}
```

### `runtime_mode`

可选值：

- `offline`
- `basic_realtime`
- `enhanced_realtime`

### `data_completeness`

可选值：

- `high`
- `medium`
- `limited`

## 成功响应结构

```json
{
  "match": {
    "home_team": "Argentina",
    "away_team": "France",
    "competition": "FIFA World Cup",
    "match_stage": "knockout",
    "match_date": "2026-07-18"
  },
  "runtime_mode": "enhanced_realtime",
  "data_completeness": "high",
  "data_sources": {
    "l1_match_data": true,
    "l2_market_data": true,
    "l3_enrichment": false
  },
  "limitations": [],
  "analysis": {
    "summary": "这是一场淘汰赛语境下的强强对话，更看好法国不败，整体倾向谨慎但不保守。",
    "predictions": {
      "winner_tendency": {
        "label": "法国不败",
        "probability": 75,
        "reason": "强度和转换速度更占优。"
      },
      "total_goals": {
        "label": "2到3球",
        "probability": 61,
        "reason": "两队都有终结能力，但大概率先进入细节博弈。"
      },
      "star_first_half_goal": {
        "label": "姆巴佩上半场不进球",
        "probability": 72,
        "reason": "前45分钟更偏试探。"
      },
      "first_scorer_side": {
        "label": "法国先破门",
        "probability": 54,
        "reason": "法国更容易先把攻势压到禁区前沿。"
      },
      "penalty_shootout": {
        "label": "倾向不进入点球大战",
        "probability": 78,
        "reason": "比赛更可能在常规时间或加时赛先被打破平衡。",
        "applicability": "applicable"
      },
      "upset_risk": {
        "label": "中爆冷风险",
        "probability": 27,
        "reason": "纸面实力差距不算悬殊，但热门方向仍更稳。"
      }
    },
    "reasons": {
      "overall_strength": "......",
      "recent_form": "......",
      "key_players": "......",
      "tactical_matchup": "......"
    },
    "upset_warning": "如果法国前场压得过高，身后空间可能被连续打到。",
    "human_advice": "主思路可以站法国不败，但别把它当成稳穿局。"
  }
}
```

## 不适用项规范

如果某项不适用，例如小组赛中的点球大战，建议返回：

```json
"penalty_shootout": {
  "label": "不适用",
  "probability": null,
  "reason": "小组赛没有点球大战决胜机制。",
  "applicability": "not_applicable"
}
```

不要返回一个正常概率值去假装它仍然适用。

## 降级响应规范

如果缺少 key 或实时数据不可用，不要报成功后伪装成增强实时模式。

应显式返回：

```json
{
  "runtime_mode": "offline",
  "data_completeness": "limited",
  "limitations": [
    "未接入实时比赛数据",
    "未接入赔率/市场概率数据"
  ]
}
```

### 常见降级场景

- 没有任何实时 key
- 只有单侧数据源 key，无法进入增强实时模式
- L1 接口超时
- L2 接口限流
- 比赛性质未确认
- 阵容未公布

## 错误响应

### 比赛未找到

```json
{
  "error": {
    "code": "MATCH_NOT_FOUND",
    "message": "未找到匹配的世界杯比赛，请确认球队名称或日期。",
    "retryable": false
  }
}
```

### 数据源暂不可用

```json
{
  "error": {
    "code": "DATA_SOURCE_UNAVAILABLE",
    "message": "实时数据源暂不可用，本次可降级为离线模式分析。",
    "retryable": true
  }
}
```

### 缺少关键参数

```json
{
  "error": {
    "code": "INVALID_REQUEST",
    "message": "home_team 和 away_team 为必填字段。",
    "retryable": false
  }
}
```

## key 缺失时的行为

### 缺少 L1 key

- 如果有 `ODDS_API_KEY`，可继续输出 `basic_realtime`
- 如果也没有 `ODDS_API_KEY`，则回退为离线模式
- 不得伪装成已独立核验官方比赛上下文

### 缺少 L2 key

- 如果有 `FOOTBALL_DATA_API_KEY`，继续输出 `basic_realtime`
- 但不写市场概率、盘口倾向或“市场更看好”
- 如果也没有 L1 key，则标记 `runtime_mode: offline`

## 调用方默认策略

推荐调用方默认这样做：

1. 先尝试 L1
2. 再尝试 L2
3. 任一增强源失败时优先降级，不中断整个请求
4. 将 `runtime_mode`、`data_completeness`、`limitations` 一起返回

## 契约稳定性要求

以下字段建议视为稳定字段，不随意重命名：

- `runtime_mode`
- `data_completeness`
- `limitations`
- `analysis.summary`
- `analysis.predictions`
- `analysis.reasons`
- `analysis.upset_warning`
- `analysis.human_advice`

如果后续要改这些字段，必须同步更新：

- `README.md`
- `docs/realtime_data_strategy.md`
- `docs/exception_handling.md`
- `templates/degraded_output_template.md`
