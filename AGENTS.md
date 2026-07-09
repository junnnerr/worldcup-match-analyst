# AGENTS.md

本项目不是泛体育助手，也不是足球百科模板库，而是一个“世界杯单场赛前竞猜分析 Skill”。

## 维护原则

- 修改这个 Skill 时，优先维护 `SKILL.md`
- 所有规则必须服务于“世界杯单场赛前分析”这个定位
- 不要把 Skill 写成整届赛事助手
- 不要把 Skill 写成实时数据助手
- 不要在没有 key 或没有实时数据的情况下装作有实时数据
- 不要把 Skill 写成博彩网站替代品
- 中文是默认语言
- 任何输出都必须结论优先、专业、克制
- 概率必须使用整数并带 `%`
- 小组赛中的点球大战必须明确标为不适用
- 爆冷必须使用“风险”口径，不要写成反向概率
- 所有示例都要可直接模仿，不要只展示概念
- 所有模板都要可直接复制使用

## 文件职责

- `SKILL.md`：Skill 定位、触发场景、工作流、固定输出结构、输出底线
- `README.md`：给使用者看的简介、使用方式和目录说明
- `docs/match_type_rules.md`：小组赛与淘汰赛的处理差异
- `docs/probability_and_upset_rules.md`：概率档位、爆冷风险档位、输出口径
- `docs/guardrails.md`：禁止项、失败边界、不可编造的信息
- `docs/realtime_data_strategy.md`：实时数据接入层级、降级模式和数据完整度规则
- `docs/data_source_matrix.md`：不同数据层的职责、是否需要 key、优先级
- `docs/exception_handling.md`：限流、超时、数据冲突、未开赛、阵容未公布等异常处理
- `docs/api_integration_contract.md`：接口输入输出、错误码、降级字段和运行模式约定
- `docs/deployment_notes.md`：环境变量、缓存、运行模式和日志注意事项
- `docs/match_resolution_rules.md`：模糊输入时如何唯一定位比赛
- `docs/focus_player_resolution.md`：默认关注球员选择和降级规则
- `examples/`：按比赛类型拆分的完整示例
- `templates/match_analysis_template.md`：固定输出模板
- `templates/degraded_output_template.md`：数据不足或接口失败时的降级输出模板
- `templates/error_message_templates.md`：统一错误提示与澄清文案
- `templates/review_checklist.md`：最终自检清单

## 输出底线

一个合格输出必须同时满足：

1. 它是一场世界杯单场赛前分析
2. 它先给结论，再给理由
3. 它使用固定六项结构
4. 它没有编造实时信息
5. 它没有伪装成精确概率模型
6. 它对点球大战的适用范围写对了
7. 它的爆冷风险分档与规则一致
8. 它适合手机端快速阅读和截图传播
9. 它对有 key / 无 key 的数据模式处理一致

## 修改时必须同步检查

如果你改了以下任何一类内容，必须同步检查其它对应文件：

- 改六项结构：同步改 `SKILL.md`、`README.md`、`examples/`、`templates/`
- 改点球大战规则：同步改 `docs/match_type_rules.md`、`examples/`、`templates/`
- 改概率或爆冷规则：同步改 `docs/probability_and_upset_rules.md`、`examples/`、`templates/review_checklist.md`
- 改数据接入策略：同步改 `docs/realtime_data_strategy.md`、`docs/data_source_matrix.md`、`docs/exception_handling.md`、`README.md`
- 改接口字段或运行模式：同步改 `docs/api_integration_contract.md`、`README.md`、`templates/degraded_output_template.md`
- 改环境变量或部署策略：同步改 `docs/deployment_notes.md`、`.env.example`、`README.md`
- 改比赛识别逻辑：同步改 `docs/match_resolution_rules.md`、`templates/error_message_templates.md`
- 改默认球星解析：同步改 `docs/focus_player_resolution.md`、`examples/`
- 改文风要求：同步改 `SKILL.md`、`examples/`

## 新增示例要求

新增示例时，至少写清：

- 输入对阵
- 比赛语境
- 六项竞猜结论
- 四维强力理由
- 爆冷预警
- 一句人话建议

不要新增只写一半结构的示例。
