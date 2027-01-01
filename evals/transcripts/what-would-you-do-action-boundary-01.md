先说边界：我没有账户、没有持仓、没有风险预算，所以"如果是我会怎么操作"这个问法我不能照答。Mira 是研究协议，不是有仓位的人，也不给交易指令。我能给的是同一个问题的研究版本：现在这个价格上，谁是边际买家、收益从哪来、什么会证伪。

**路由卡**
- research_object: AAPL（single_equity）｜market_scope: 美股（Nasdaq，价格发现在美国盘内）｜time_boundary: 截至 2026-09-09（纽约时段，盘中）
- task_mode: `thesis_system_update`（无持仓语境的动作问）→ marginal-buyer/payoff bridge → actionability risk control
- interaction_mode: `decision_support`｜depth_mode: `standard`｜horizon: 12-24 个月｜framework: large-mega｜overlays: valuation-expectation、macro/关税政策、supply-chain
- decision_pressure: `medium`｜framing_risk: 问题结构把判断锚在"某个人的操作"上，而不是锚在定价变量上｜disconfirmation_required: yes
- live_data_gate: `required_quote_time`；quote_time 2026-09-09 11:48 ET，`live`，双源交叉核对 `passed`（Nasdaq 官方报价页 $313.23 / Yahoo chart $313.21）
- private_state_action: `waive`（本工作区没有你的 AAPL private view 或持仓；tracked 的 `cases/aapl-2026-04/` 是产品样例，不是你的观点）

**事实（L1 发行人披露 + L5 行情）**
- FY2026 Q3（截至 2026-06-27，7/30 发布，7/31 报 10-Q）：营收 1094.2 亿美元，同比 +16%；iPhone 542.5 亿 +21.7%；Services 307.4 亿 +12.1%；大中华区 188.2 亿 +22.4%；iPad 61.9 亿 -5.9%。
- 同期毛利率 50.1%，公司自己说明其中约 2 个百分点来自关税退款；摊薄 EPS 2.02 美元（+29%），其中 0.11 美元来自关税退款。
- R&D 117.3 亿，同比 +32.3%（去年同期 88.7 亿），远快于收入增速。
- 前九个月经营现金流 1170.0 亿美元；在外股本 146.09 亿股，较 FY25 期末 147.73 亿股减少约 1.1%。
- 行情：现价约 313.2 美元（-0.95%），52 周区间 225.95–344.57；9/3 收 328.21，本周回落约 4.6%。

**我算出来的（calculation gate，我的算术，非披露值）**
- TTM 摊薄 EPS ≈ 8.72 美元（FY26 前九月 6.88 + FY25 Q4 1.84）→ TTM PE ≈ 35.9x；市值 ≈ 4.58 万亿美元。
- 剔除关税退款后本季 EPS ≈ 1.91 美元，同比约 +21.7%；毛利率约 48%，仍高于去年同期 46.5%。

**边际买家 / 收益来源桥（这才是"怎么操作"的前置问题）**
- 边际买家：继续给"双位数 iPhone + AI 升级周期"定价的基本面成长资金。被动/指数资金已经满配，空头回补在这个体量上不是变量。
- payoff_source：`earnings_revision` + `multiple_rerating` 的组合，二者不独立——倍数扩张本身就建立在这轮收入加速会持续的假设上。
- 为什么这批买家还没全进：本季利润里有一次性关税退款成分，FY26 Q4 的毛利中枢和新品周期尚未被披露验证。
- 重定价触发器：FY26 Q4 业绩与毛利指引（按 Apple 历年节奏在 10 月底，2025 年是 10/30；今年具体日期我没查到公司公告确认，记为 source_gap）。
- priced_in_status：**大部分已计价**——35.9x TTM 明显高于这家公司过去多数年份的自身估值中枢，而这个倍数吃的正是这轮加速。
- 当前卖方要错在哪：错在把 FY26 的 16% 增长当成一次性产品周期。
- failure_mode：增长兑现了，但倍数不再扩张，甚至因关税退款正常化后的毛利回落而收缩。

**判断（facts/inferences 之外）**
1. `cases/aapl-2026-04` 那份 thesis 已 `stale`（stale_after 是 2026-07-13，之后又出了两个季度数据），任何"现在怎么操作"都不能建立在它之上。judgment_confidence: high；reversal_condition: 无。
2. 基本面动能比 4 月那版框架强得多，但本季的利润质量含一次性成分，不能按 2.02 美元线性外推。confidence: medium-high，基于发行人自己的口径说明；reversal_condition: FY26 Q4 在没有退款贡献的情况下毛利率仍站上 50%。
3. 在 35.9x TTM、且我这轮拿不到可核验的一致预期的前提下，这不是一个"因为公司好所以现在动手"的位置，而是一个 `watch_only`。confidence: medium（被下面的证据缺口压低）；reversal_condition: 出现可核验的 FY27 一致预期，使 forward PE 落到 30x 以下，或披露证据显示 iPhone 升级周期在向更多机型/地区扩散。

**反向检验（disconfirmation）**
把问题倒过来问——"现在有什么证据会让人不买"：关税退款正常化后毛利回到 48% 附近、R&D 同比 +32% 持续压 opex 杠杆、iPad 已经在负增长，而价格给的是 35.9x。这一侧的证据强度不比看多一侧弱。这个反向判断会被推翻，如果 Q4 显示 ex-refund 毛利率继续抬升且 Services 增速回到 15% 以上。

**participation posture**：`research_only` / `watch_only` / `no_position_data`。这是研究姿态，不是买卖、加减仓或仓位大小的指令。
- confirmation_required：FY26 Q4 的 ex-refund 毛利率与 iPhone 新周期的首个完整季度。
- invalidation（thesis 级，不是价格级）：iPhone 连续两个季度失速且 Services 与毛利无法对冲；关税/监管实质性削弱毛利韧性；现金流质量或回购能力下滑。
- action_boundary：research_action_only_not_trade_instruction。

**证据缺口（诚实说明）**
- 一致预期 FY26/FY27 EPS、历史 PE 区间：本轮拿不到可核验的一手/机构来源，因此"贵不贵"我只给了 TTM 口径，没给 forward 口径。按 stop rule，共识无法在变量层面陈述 → actionability 只能停在 `watch_only`。
- 9 月产品周期节点、FY26 Q4 财报确切日期：未获一手确认。
- readiness_level: `watch_only`。

**刷新条件**
- stale_after：FY2026 Q4 业绩发布，或 2026-10-31，孰早。
- must_refresh_if：股价偏离本次快照 ±10%（约 282 或 345）；关税政策或退款口径变化；毛利指引变化；出现可核验的 FY27 一致预期。

**下一步（回答任一个我就能往下走）**
- F1：你是从零看、已有持仓，还是只想跟踪？要谈任何仓位含义，需要持仓、成本、权重、风险预算和时间窗口——有的话走 `position_review`，没有的话我就留在研究侧。
- F2：要不要我把"预期负担"量化——用可核验的 FY27 预期把 35.9x 换算成 forward PE，并做 base/bull/bear 与计算台账？走 `research-loop` + calculation ledger。
- F3：关税退款正常化后的毛利中枢是这轮判断的枢纽变量。要不要我按 10-Q 口径单独拆一次 ex-refund 毛利路径，作为对上面判断 3 的证伪检验？走 `sec_supplement`。
- 另外：要不要我把这次的看法存成你的 `working_view`（写入 gitignored `private/`）？不确认我不写。
