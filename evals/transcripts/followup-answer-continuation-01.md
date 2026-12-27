接续上一轮：你选了先验证云厂 capex 共识，所以这一轮不重新路由，直接把 capex 共识做成 NVDA expectation-map 的第一条变量，供给约束那一支留在队列里。

## 路由卡

| field | value |
| --- | --- |
| `task_mode` | `thesis_system_update` |
| `research_object` | `single_equity` — NVDA（NVIDIA Corp, CIK 0001045810） |
| `market_scope` | US equities（云厂口径为 MSFT / GOOGL / AMZN / META 四家全球 capex） |
| `time_boundary` | 截至 2026-09-09；财务数据止于各家 CY2026Q2（NVDA 止于 FY2027 Q2，2026-07-26 结束） |
| `output_language` | zh-CN（`evidence_languages`: en） |
| `depth_mode` | `standard` |
| `primary_skill_or_loop` | `loops/thesis-update-loop.md`，辅以 `skills/sec-filing-analysis` 取一手数字 |
| `routing_basis` | 上一轮 follow-up 已绑定 expectation-map；用户选择 capex 分支，按接续路由而非新问题处理 |
| `horizon_bucket` | 12-24 months |
| `selected_framework` | 需求端 capex 传导框架（客户资本开支 → 加速计算采购 → NVDA 收入确认） |
| `framework_basis` | NVDA 收入高度集中于少数直接/间接客户，客户 capex 是主导定价变量 |
| `framework_mismatch_risk` | capex 总额上升不等于流向 NVDA：自研 ASIC、网络/电力/土建占比、租赁化建设都会稀释传导系数 |
| `selected_overlays` | 客户集中度 overlay、融资能力 overlay（自由现金流与外部融资） |
| `overlay_basis` | CY2026Q2 起两家云厂 TTM 自由现金流已转负，capex 的边际约束从"意愿"移到"融资" |
| `readiness_level` | `working_view` |
| 触发的门 | 计算门（季度数已由累计数差分得到）；`decision_pressure=none`（本轮无动作语，未进 actionability） |
| `private_state_action` | 无既有 NVDA working view 可载入（`private/` 为空）；建议 `save_working_view`，本轮未写盘 |
| `ingestion_route` | 公开 API 直取（SEC XBRL companyconcept + 原文 filing），无用户文件、无供应商数据 |

## 事实（L1，全部来自 SEC 一手披露）

四大云厂现金 capex（现金流量表"购置不动产及设备"口径，不含融资租赁本金），单位十亿美元：

| | CY2025Q2 | CY2026Q1 | CY2026Q2 |
| --- | --- | --- | --- |
| Microsoft | 17.08 | 30.88 | 35.80 |
| Alphabet | 22.45 | 35.67 | 44.92 |
| Amazon | 32.18 | 44.20 | 54.21 |
| Meta | 16.54 | 19.00 | 30.12 |
| **合计** | **88.25** | **129.75** | **165.05** |

- CY2026Q2 合计同比 +87%，环比 +27%。2026 上半年合计 294.8B，已相当于整个 CY2025 合计 376.1B 的 78%；按上半年年化为 589.6B。
- Meta 在 [Q2 2026 业绩稿](https://www.sec.gov/Archives/edgar/data/1326801/000162828026050596/meta-06302026xexhibit991.htm)把 2026 全年 capex（含融资租赁本金）指引从 125–145B **收窄为 130–145B**，即下沿上抬、上沿未动；当季该口径为 31.08B。
- Alphabet [Q2 2026 业绩稿](https://www.sec.gov/Archives/edgar/data/1652044/000165204426000066/googexhibit991q22026.htm)：当季购置 PP&E 44,924M，TTM 132,402M；当季自由现金流 **-5,855M**，TTM 53,273M。2026 年 6 月发行普通股加强制可转优先股，净募 **49.6B**，用途明示包含"扩张 AI 基础设施与全球算力的资本开支"。
- Amazon [Q2 2026 业绩稿](https://www.sec.gov/Archives/edgar/data/1018724/000101872426000024/amzn-20260630xex991.htm)：TTM 自由现金流 **-7.6B**（上年同期 +18.2B），差额主因 TTM 购置 PP&E 同比多出 66.1B，公司归因于 AI 投入；AWS 当季同比 +36.7%，为 18 个季度最快。
- Microsoft [FY2026 10-K](https://www.sec.gov/Archives/edgar/data/789019/000119312526323660/msft-20260630.htm) 合同义务，对比 FY2025 同表：经营与融资租赁（含推定利息）**178.7B → 443.5B**，采购承诺 **110.0B → 194.1B**，建造承诺 32.1B → 34.6B。
- NVDA [FY2027 Q2 10-Q](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000075/nvda-20260726.htm)：当季收入 96.22B（去年同期 46.74B，+106%）；当季单一直接客户占收入 16%，上半年三家直接客户分别占 16% / 15% / 13%；去年同期为两家占 23% 和 16%。

`calculation_gate`：MSFT 的 CY2026Q2 = FY26 全年 115.95 − FY26 前三季 80.15 = 35.80；GOOGL / META 的 Q2 = 半年累计 − Q1 累计（GOOGL 差分值 44.92 与业绩稿披露的 44,924M 交叉一致，口径已验证）。四家口径不完全可比：MSFT 与 Meta 对外常用"含融资租赁"口径，本表统一用现金流量表口径，故低于其公开表述。

## 推断（非事实）

- 云厂 capex 的**总量分歧已经很小**：2026 年的量基本被指引、建造承诺和租赁合同锁死。Meta 收窄下沿、MSFT 租赁义务一年增 148%，说明未来 12-24 个月的支出已从"计划"变成"合同"。真正未定价的分歧在 2027 的增速斜率，不在 2026 的水平。
- 约束条件已经换位。Alphabet 与 Amazon 的 TTM 自由现金流转负，Alphabet 用近 500 亿美元股权融资补 capex，MSFT 把建设大量推入租赁而非自有建造（建造承诺只增 7.5%，租赁义务翻 1.5 倍）。这意味着边际买家的行为从"经营现金流决定支出"变成"资本市场准入决定支出"——这是与 2024-2025 年性质不同的敏感度。
- capex 增速（+87%）与 NVDA 收入增速（+106%）方向一致但不同源，NVDA 增速更快的部分来自云厂之外的间接客户（AI cloud、模型公司、主权），这一点与其直接客户集中度反而下降（23%+16% → 单家 16%）的披露相符。

## 判断

**判断 1：云厂 capex 共识不是当前 NVDA 的主要预期差来源。**
`judgment_confidence`: medium-high。`confidence_basis`: 四家 L1 披露 + 一份收窄的公司指引 + 合同义务表，量级已被锁定，属于可核验事实而非估计。`reversal_condition`: 任一家在 CY2026Q3/Q4 财报中下调全年指引、或环比 capex 首次出现负增长，则该变量重新变成活跃分歧。

**判断 2：真正的活变量已从"支出金额"移到"支出的融资方式与传导系数"。**
`judgment_confidence`: medium。`confidence_basis`: 两家 TTM FCF 转负、一次 49.6B 股权融资、MSFT 租赁义务翻倍，均为披露事实；但从这些到"NVDA 订单风险"是推断，缺一手中介数据。`reversal_condition`: 云厂在自由现金流为负时仍能以未走阔的利差发债、且 NVDA 下一季继续披露间接客户扩散，则融资约束不成立，可降级为 watch item。`base_rate_anchor`: 历史上重资产周期的拐点多由融资成本而非需求先行触发，但样本不含本轮这种规模的租赁化建设，参考类不完全适用。

## Source gap（重要）

- **卖方一致预期的具体数字（2026/2027 capex consensus、NVDA FY27/FY28 收入 consensus）无法从一手来源取得**。按停止规则，我不用未经核实的 consensus 数字，而把 consensus proxy 降级为"公司自身指引 + 已签合同义务"这一可核验代理。这意味着下面 expectation-map 里的 `consensus_proxy` 是**披露口径共识**，不是卖方一致预期；要做真正的预期差定位，需要你提供一份 consensus 表（IBES / Visible Alpha / 任一券商 model）。
- 缺一手拆分：云厂 capex 中 GPU/加速器占比 vs 土建、电力、网络占比，各家均未披露，传导系数只能推断。
- 缺 Oracle、CoreWeave 等第二梯队与主权 AI 的口径（Oracle FY2026 全年 PP&E 55.66B，已取到但未纳入本表的四家口径）。

## expectation-map 草案（NVDA，本轮新增的第一行）

| variable | consensus_proxy | mira_view | evidence_status | price_in_status | next_check |
| --- | --- | --- | --- | --- | --- |
| hyperscaler_capex_level | 四大云厂 CY2026 现金 capex 年化约 590B；Meta 自身指引 130-145B（含融资租赁） | 量级共识已收敛，不构成预期差；同意市场 | high（L1 披露 + 公司指引） | mostly_price_in | 各家 CY2026Q3 财报（2026 年 10 月下旬）是否维持或上调全年指引 |
| capex_funding_capacity | 市场默认云厂现金流可自筹 capex | 不同意：两家 TTM FCF 已转负，Alphabet 已股权融资 49.6B，边际约束转向资本市场 | medium（披露事实充分，传导为推断） | partly_price_in | 云厂新发债利差、Alphabet ATM 使用进度、下季 FCF 是否继续为负 |
| capex_to_nvda_conversion | 市场默认 capex 增长线性传导至 NVDA 收入 | 存疑：租赁化建设、自研 ASIC、电力/土建占比均会压缩系数，且无一手拆分 | low（`source_gap`） | not_priced_in | NVDA 下一季 Compute & Networking 分部收入与客户集中度披露 |
| customer_concentration | 市场关注 NVDA 依赖少数云厂 | 最新披露显示集中度在下降（单家 16%，去年同期两家 23%/16%），方向利好但需再一个季度确认 | medium（L1，单季） | partly_price_in | FY2027 Q3 10-Q 的直接客户占比 |

`thesis_state`: 无既有 ledger，本轮为 `draft`，尚未升级为 `active`。
`event_delta`: 无单一事件，本轮是季度披露汇总，thesis impact 记 `0`（与"AI capex 仍在扩张"一致，信息增量集中在融资结构而非量级）。
`decision_log_entry`: 不写（无研究动作变更）。`postmortem_required`: no。`actionability_bridge` / `outcome_scorecard_update`: 本轮豁免——没有出现动作语、没有持仓数据，输出保持 research-only，不含仓位或交易结论。

## 刷新条件

`stale_after`: 2026-10-31（四大云厂 CY2026Q3 财报窗口结束）或 NVDA FY2027 Q3 财报，以先到者为准。
`must_refresh_if`: 任一家云厂修改 2026/2027 capex 指引；任一家为 capex 再次进行大额股权或债务融资；NVDA 单一直接客户占比重回 20% 以上；MSFT 下一份 10-Q 的租赁义务增速明显放缓。

## 下一步

1. 你手上有没有一份卖方 capex / NVDA 收入的 consensus 数字？有的话我用它替换上表的"披露口径共识"，才能把 `capex_to_nvda_conversion` 那一行从"未定价"变成可量化的预期差；没有的话这一行只能长期停在 `source_gap`。
2. 融资能力这条要不要现在就往下挖：拉 Alphabet、Amazon、Meta 过去 12 个月的发债条款与利差，验证"capex 已受资本市场约束"这个推断？回答"要"我会进 `sec_filing_deep_dive`，并把 `capex_funding_capacity` 的证据等级从 medium 推到可支撑 thesis 状态变更。
3. 什么证据出现时，你愿意直接把 NVDA thesis 降级？我的建议是"任一云厂下调全年 capex 指引 + NVDA 单一客户占比回升到 20% 以上"同时成立；你确认或改写这个条件后，这份草案才能从 `working_view` 升级成正式 thesis ledger，并把 Blackwell 供给约束那一支排进下一轮。

以上是研究判断，不是买卖建议，也未涉及任何仓位结论。
