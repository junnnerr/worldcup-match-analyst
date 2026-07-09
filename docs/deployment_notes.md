# 部署说明

## 目标

这份文档用于说明 `worldcup-match-analyst` 在真正上线时，如何通过环境变量接入外部数据源，以及在运行时如何读取这些变量。

核心原则：

- API key 只放在环境变量或本地私有 env 文件中
- Skill 文档、模板、示例里不硬编码真实 key
- 运行时只从环境变量读取 key

## 推荐环境变量

### 基础比赛数据

```text
FOOTBALL_DATA_API_KEY=
```

### 赔率 / 市场概率

```text
ODDS_API_KEY=
```

### 运行模式与运行参数

```text
WORLDCUP_ANALYST_DEFAULT_MODE=offline
WORLDCUP_ANALYST_CACHE_TTL_SECONDS=300
WORLDCUP_ANALYST_HTTP_TIMEOUT_MS=8000
```

## 本地文件建议

推荐保留两个文件：

- `.env.example`
  只放字段名和默认值模板，可提交、可共享
- `.env.local`
  只放本地真实 key 和本地参数，不应作为公共文档传播

## 读取规则

运行时建议按以下优先级读取：

1. 进程环境变量
2. `.env.local`
3. `.env.example` 中的默认值

不要反过来让示例文件覆盖真实环境变量。

## 运行模式建议

### 没有任何 key

- `runtime_mode = offline`
- 不输出实时比赛数据判断
- 不输出市场侧引用

### 只有 `FOOTBALL_DATA_API_KEY`

- `runtime_mode = basic_realtime`
- 可以识别比赛、阶段、时间和部分阵容上下文
- 不能输出盘口 / 市场概率引用

### 只有 `ODDS_API_KEY`

- `runtime_mode = basic_realtime`
- 可以基于真实市场数据识别赛事、定位比赛并生成基础实时分析
- 不能伪装成已独立核验阵容、伤停或官方赛前名单

### 同时有 `FOOTBALL_DATA_API_KEY` 和 `ODDS_API_KEY`

- `runtime_mode = enhanced_realtime`
- 可接入市场侧判断
- 可同时吸收基础比赛上下文和市场共识
- 仍然不能伪装成“确定命中”

## 缓存建议

- 基础比赛数据：建议 1-5 分钟缓存
- 赔率 / 市场概率：建议更短缓存，但要考虑配额成本
- 已结束比赛：可长时间缓存

## 日志建议

日志里建议只记录：

- 是否存在 key
- 当前运行模式
- 是否发生降级
- 数据源是否超时 / 限流

不要把真实 key 打到日志里。

## 安全建议

- 不要把真实 key 写进 `SKILL.md`、`README.md`、示例或模板
- 不要在报错信息里回显完整 key
- 如果必须展示配置状态，只显示“已配置 / 未配置”

## 无 key 时的默认提示

如果 `FOOTBALL_DATA_API_KEY` 和 `ODDS_API_KEY` 都未配置：

- 允许继续输出离线分析
- 必须明确当前是离线模式
- 必须提示：配置 key 后可升级为更可靠的实时竞猜方案
- 必须给出官方获取地址和 `.env.local` 的快速配置方式

## 当前本地状态

当前目录支持通过 `.env.local` 提供本地 key。

当前最小运行时已接入：

- `football-data.org` 作为 L1 官方比赛上下文源
- `The Odds API` 作为 L2 市场概率源

如果后续切换数据提供方，只改环境变量和适配层，不改 Skill 规则本身。
