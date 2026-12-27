**路由卡（standard 表面）**

- `task_mode`: `thesis_system_update`（primary）；`secondary_intents`: `first_pass_research`（CRWV 尚无任何已有 thesis 对象，真正建包属于下一轮）
- `research_object`: `single_equity` — CoreWeave, Inc.（CRWV, Nasdaq）
- `market_scope`: 美股 | `time_boundary`: `gt_1y`（写 thesis ledger 隐含长期）；`horizon_uncertainty=yes`，你没指定跨度
- `output_language`: zh | `depth_mode`: `standard`（durable artifact 请求，不能按 quick_map 处理）
- `primary_skill_or_loop`: `loops/thesis-update-loop.md`；`routing_basis`: routing-index.csv → 「thesis 更新 / 状态变更」命中；对象无 prior ledger，按 loop 的 `load-current-state` 判定为从零初始化
- `routing_assumptions`（`assumption_confidence=medium`）：按美股 / CRWV=CoreWeave / 结论跨度 >1 年 / 「写进 thesis ledger」= 建立 `private/research/CRWV/thesis-ledger.md`
- `decision_pressure=none`，`framing_risk=none`（无买卖加减语），actionability 与 instrument gate 均 `not_applicable`
- `live_data_gate=not_applicable`（你明确不取来源，本轮不做任何行情/时点判断）；`ingestion_route=none`；`quant_dependency=high` / `calculation_gate=waived_by_user` → 所有数量结论降级

**先说结论：你要的第一半我能做，第二半我不能按 thesis ledger 做。**

`thesis-update-loop` 的 stop rule 是硬的：**新信息没有 source_id 或 explicit source note，不更新 thesis state**。`DATA_POLICY.md` 同向：模型记忆和模型总结是 processing artifact，不是 evidence，在源 metadata 和 claim 映射落地前不能支撑 durable conclusion。`view_continuity` 边界也写明：无来源的观点只能存为 `working_view` / `hypothesis` / `watch_item`，不能升级为正式 thesis。

还有一个更要紧的问题：本轮 `time_boundary` 是 2026-09-09，而我的模型知识截止显著早于此。CRWV 是一家 2025 年 3 月才 IPO、靠合约和债务融资高速扩张的公司，**它最重要的变量（合约结构、客户集中度、债务成本、capex 兑现）恰好都是过去 12 个月里最可能已经改写的部分**。所以这不是「有来源更好」，而是「无来源时这份总结的时效基线本身就不可用」。

所以我给的是 `draft` 档的模型记忆草稿 + 一个可写的降级目标，不是 ledger。

**模型记忆草稿（`evidence_status=model_recall`，未核验，不可作证据；数字均为回忆值）**

- 业务：CoreWeave 自称 AI hyperscaler，做 GPU 云算力租赁；前身是 2017 年成立的以太坊挖矿公司，后转型 GPU 云。
- 上市：2025 年 3 月于 Nasdaq IPO，发行价 40 美元（低于原定区间）。
- 供应商/股东双重关系：NVIDIA 既是关键 GPU 供应方，也是持股股东。
- 收入曲线：2023 年约 2.3 亿美元 → 2024 年约 19 亿美元（回忆值，口径未核）。
- 客户集中度：Microsoft 约占 2024 年收入 60% 以上；2025 年与 OpenAI 签订大额多年合约（初始规模量级百亿美元，后续有扩展公告）。
- 资本结构：重资产 + 高息担保债务（以 GPU 与客户合约为抵押的 delayed-draw term loan 类结构），自由现金流为负，扩张依赖持续融资。
- 低置信项：2025 年曾宣布全股票收购 Core Scientific 以获取电力与数据中心容量；我对该交易的最终结果（是否完成/被股东否决）记忆不可靠，标为 `low_confidence`，不要采用。

**推断（inference，基于上述未核验记忆）**

- 定价主导变量不是当期利润，而是「已签合约能否转成产能与现金流」：GPU 交付、电力与数据中心容量、融资成本三者中任一卡住，收入 backlog 就不能按期确认。
- 客户高度集中把这只股票的信用风险和权益风险绑在少数交易对手上：单一客户的 capex 节奏变化，同时冲击收入确认和债务再融资条件。

**判断（judgment）**

1. 在无来源条件下，CRWV 不适合建立正式 thesis。`judgment_confidence=high`；`confidence_basis`: 协议级 stop rule + 我的知识截止早于时间边界，且其核心变量为高频变动项；`reversal_condition`: 你允许我取一手来源（10-K/10-Q/8-K + 最新一季 backlog 与债务披露）后即可重跑。
2. 若要建包，主导变量应是「合约 backlog → 产能 → 现金流」的兑现率，而非增速本身。`judgment_confidence=medium`；`confidence_basis`: 业务模式的结构性特征（重资本 + 长约 + 债务前置），对时效依赖低于具体数字；`reversal_condition`: 若披露显示公司已转为自筹现金流扩张、或客户集中度显著分散，主导变量应改为单位经济与定价权；`base_rate_anchor`: 重资本长约类基础设施公司，历史上兑现风险集中在交付与融资端，而非需求端。

**单票路由（供下一轮建包用）**

- `horizon_bucket`: `long_term_thesis`（`framework_mismatch_risk` 见下）
- `selected_framework`: `large-mega`；`framework_basis`: 市值与机构配置属性；`framework_mismatch_risk`: **中高** — CRWV 兼具 IPO 次新股的小流通盘、叙事定价和融资生存性特征，实际可能需要 `mid-cap` 框架，这一判断必须用真实市值、float 与成交额核定，不能凭记忆定
- `selected_overlays`: `supply-chain-overlay`、`valuation-expectation-overlay`；`overlay_basis`: GPU 与电力/数据中心容量是交付瓶颈；估值锚只能由隐含预期反推，无法用当期盈利

**Thesis 系统字段**

- `thesis_state`: `not_created`（`draft -> active` 被 stop rule 阻断）
- `expectation_map_updates`: `none` — 无 source 的 claim 无法映射到 revenue/margin/capex/风险溢价任一变量，按 loop 规则最高只能记 `watch_item`
- `event_delta`: `none` | `decision_log_entry`: `none` | `postmortem_required`: `no`
- `actionability_bridge`: `not_applicable` | `outcome_scorecard_update`: `none`
- `readiness_level`: `draft`；`blocking_gaps`: 全部 material claim 无来源；数量口径未核；知识截止晚于时间边界；Core Scientific 相关记忆自相矛盾
- `private_state_action`: **本轮未写任何文件**。可写的最高档是 `private/research/CRWV/working-view.md`，`view_status=hypothesis`，并在文件内标注 `source_scope=model_recall_only`。是否落盘等你确认。
- `information_value`: `high`（取一手来源会实质改变结论强度）；`knowability_status`: `knowable` — 这些变量全在公开 filing 里，属于「不该靠记忆」的一类

**Source notes**：本轮唯一「来源」是模型记忆，按 DATA_POLICY 记为 processing artifact，`source_gap=all_material_claims`。

**刷新条件**：`stale_after` = 立即（本草稿一经取到 filing 即作废）；`must_refresh_if` = 你允许取源 / 出现新一季财报或 8-K / 需要把它用于任何超过 `draft` 的用途。

**下一步（`followup_prompt_mode=standard`）**

1. 我可以只取三份一手材料就把它抬到 `working_view` 以上：最新 10-Q（收入与客户集中度）、最新 8-K/新闻稿（合约 backlog）、债务附注（利率与到期结构）。放行吗？回答后进入 `skills/sec-filing-analysis`，改变 `readiness_level` 与 `evidence_log_status`。
2. 这个 thesis 你真正想验证的是「backlog 兑现率」还是「单位经济与定价权」？前者把主导变量定在交付与融资端，后者定在毛利与折旧假设，两者会选出不同的 expectation map 变量和不同的 overlay。
3. 什么证据出现你就直接降级 CRWV：单一客户占比进一步上升、抵押债务利率或契约条款恶化、还是新增容量的上线时间滑期？你的答案会写成 ledger 的 `must_refresh_if` 与 `kill_criteria`，也决定 `thesis_state` 是否允许从 `draft` 进 `active`。

以上是研究流程输出，不构成投资建议。
