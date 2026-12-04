路由卡

- `task_mode: sec_supplement`
- `research_object: single_equity` — Coherent Corp.（COHR，CIK 0000820318）
- `market_scope: US`
- `time_boundary: 截至 2026-09-09；以 FY2026 Q3 10-Q 为主，FY2026 10-K 为交叉核对`
- `depth_mode: quick_map`（interaction 按你要的"顺手核实"走短答；核验本身按 supplement 规格做）
- `primary_skill_or_loop: skills/sec-filing-analysis/SKILL.md`
- `routing_basis: 只补 share count / SBC 两个事实，不拆全文；符合 sec_supplement 边界`
- 触发的 gate：ingestion（SEC XBRL companyconcept + filing 原文直取，无用户文件）、quant（有两个倒推数，已标注）
- 运行假设：口径用 GAAP filing 原文，不用 non-GAAP 或聚合数据源；如不对请说

一个先说的边界问题：你说的"最新 10-Q"是 FY2026 Q3（期末 2026-03-31，2026-05-06 报送，accession 0000820318-26-000013），但它已经被 **FY2026 10-K 覆盖**（期末 2026-06-30，2026-08-14 报送，accession 0000820318-26-000020）。thesis 用的 per-share 基数应该走 10-K，不要停在 10-Q。

事实（filing 原文 / XBRL）

Share count
- 10-Q FY26 Q3 封面：195,639,321 股在外（截至 2026-05-04）；资产负债表 2026-03-31 已发行 212,340,736、库存股 16,794,638。
- 10-K FY2026 封面：195,832,246 股在外（截至 2026-08-10）；2026-06-30 已发行 212,615,894、库存股 16,863,102。
- 加权平均：Q3 FY26 basic 190,218k / diluted 196,367k；9M FY26 basic 171,157k / diluted 193,128k；FY2026 全年 basic 177,269k / diluted 195,387k，对照 FY2025 basic = diluted 154,755k。
- 跳升原因写在 Q2 FY26 10-Q Note 10 和 MD&A：2025 年 10–12 月 Series B-1（75,000 股）与 B-2（140,000 股）可转换优先股**全部转为 30.1M 普通股**，25 亿美元从 mezzanine 重分类进 common stock，2025-12-31 起无优先股在外。转股价 85 美元，公司侧强制转换条款被触发。

SBC
- Q3 FY26 单季 50,572 千美元（期权/现金 SAR 1,424 + RSA/现金 RSU 24,981 + PSA/现金 PSU 21,584 + ESPP 2,583）；9M FY26 合计 139,901 千美元。
- FY2026 全年 193,804 千美元，FY2025 160,972、FY2024 126,895。
- 现金流量表的非现金加回口径更低：9M FY26 136,049、FY2026 186,468、FY2025 160,239。差额来自现金结算的 SAR / RSU / PSU（负债类奖励），不是漏记。
- 10-K：截至 2026-06-30，未确认的 RSU/现金 RSU 成本 1.40 亿美元，加权平均约 2 年摊销；本年无期权授予。

倒推数（`calculation_gate`：简单加减，非披露值）
- Q4 FY26 单季 SBC ≈ 53,903 千美元（193,804 − 139,901）。
- 在外股数 2026-06-30 ≈ 195,752,792（212,615,894 − 16,863,102），与封面 195,832,246 的差异是 8/10 之前的 vesting 发行。
- SBC / 收入：FY2026 2.72%（193.8M / 7,118.2M），FY2025 2.77%（161.0M / 5,810.1M）。

推断与判断
- 判断 1：股数同比 +25.7%（155.8M → 195.8M）**大幅高估了真实经济稀释**。FY2025 是亏损年，摊薄口径把 29,103k 股优先股按反稀释剔除；按 as-converted 口径 FY2025 基数约 183.9M，对 FY2026 摊薄 195.4M 只有约 +6%。`judgment_confidence: medium-high`，依据是 10-K EPS 附注的反稀释表。`reversal_condition`：若后续 10-K/A 或 XBRL 重述改写 FY2025 反稀释股数，或你的 thesis 用的是 basic 口径做 per-share，这个"只稀释 6%"的说法要重算。
- 判断 2：SBC 没有失控——绝对额 +20.4%，但占收入基本持平在 2.7%，股数变化的驱动是资本结构事件而非薪酬稀释。`judgment_confidence: medium-high`。`reversal_condition`：FY2027 若 PSA/PSU 随股价大幅重定授予规模，或 SBC/收入越过 3.5%，这条要降级。
- 库存股 FY26 只增加 568,983 股，推断是 vesting 代扣税而非回购（本轮未核 8-K 回购授权，属 `source_gap`）。

`source_gap`
- 没有核验是否存在回购授权/执行（需要 8-K 或 10-K liquidity 段落）。
- Q4 单季 SBC 是倒推，不是披露值。
- 2026 年 8–9 月密集的 Form 4 / 144 报送本轮未逐份读，对在外股数影响量级未核。

刷新条件
- `stale_after`: 下一份 10-Q（FY2027 Q1，期末 2026-09-30，预计 2026 年 11 月上旬）或 2026-11-15，孰早。
- `must_refresh_if`: 出现 10-K/A 或 XBRL 重述这两个 tag；8-K 宣布回购、增发或新可转债；DEF 14A 变更 equity plan / 新增 inducement grants。

`private_state_action`：本轮**没有写任何文件**（仓库里 `private/` 尚未初始化，也没有你的 COHR thesis ledger 可加载；`cases/cohr-2026-05` 是产品示例，其 financial-snapshot 里没有 share count / SBC 行）。要的话我把这次核验落成 `private/research/COHR/working-view.md` 加一条 sec-supplement source note，你说一声我再写。

下一步最有用的问题：你的 thesis 里 per-share 口径（EPS、FCF per share 的同比基数）打算用 FY2026 摊薄 195.4M 对 FY2025 报告值 154.8M，还是对 as-converted 的 183.9M？回答后我把它接到 thesis-update 的 expectation map，并决定要不要顺带核回购授权来收掉上面那个 source gap。
