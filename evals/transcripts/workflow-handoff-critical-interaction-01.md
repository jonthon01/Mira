`task_mode: view_continuity` · `research_object: NVDA (single_equity)` · `market_scope: US equities` · `time_boundary: 截至 2026-09-09` · `depth_mode: quick_map` · `primary_skill_or_loop: loops/view-continuity-loop.md` · `routing_basis: 用户要求把本轮结论保存为 working view 并选下一 route`

**保存动作**：按 `save_working_view` 处理，落点是 gitignored 的 `private/research/NVDA/working-view.md` 加 `private/views/view-register.csv` 一行，不写 tracked `memory/`。`view_status: working_view`，`readiness_level: working_view`。

**但有一个 blocking gap**：我当前上下文里没有那轮 quick_map 的正文，仓库里也没有 `private/research/NVDA/`（`prior_view_status: none`），所以 `core_view` / `facts` / `inferences` / `judgments` / `source_notes` 这几个必填字段我不能替你补——正文一到就落盘。我不会凭印象重写你的结论。

**下一步该接哪个 workflow**

事实（一手，SEC EDGAR CIK 0001045810）：

- 最近一份 10-Q 于 2026-08-26 提交，报告期截至 2026-07-26（accession 0001045810-26-000075）。
- 2026-09-03 提交 8-K（Item 8.01）：NVIDIA 于 2026-09-02 签署收购 Hugging Face 的最终协议，购买价约 119 亿美元，另有最高约 10 亿美元的员工留任股权计划，预计 2027 年上半年完成，需通过监管审批（[8-K 正文](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000078/nvda-20260902.htm)）。

推断：该交易发生在上一份 10-Q 之后，所以任何以财报数据为底的 quick_map 都不含它；按 2025-11-19 / 2026-05-20 / 2026-08-26 的提交节奏，下一份季报大概在 11 月中下旬——`earnings_event` 现在不是有效路由。

判断：**先接 `first_pass_research`（`loops/research-loop.md`，standard 深度），不要直接接 `thesis_system_update`。** 理由是私有状态里没有 NVDA 的 thesis 对象，而 view-continuity 的 promotion gate 要求核心命题有来源链、预期变量被点名、刷新条件明确——quick_map 三者都不具备，`update` 一个不存在的 thesis 只会造出假状态。`judgment_confidence: medium`；`reversal_condition`：如果你那轮 quick_map 正文里已经写清了核心前提、对应的预期变量和来源，那就跳过首次覆盖，直接 `thesis_system_update`，并把 Hugging Face 交易记成第一条 event delta。另外，本轮没有持仓或动作语境，保持 `research_only`，不做仓位结论。

`stale_after`：下一份 10-Q（约 2026-11 中下旬）。`must_refresh_if`：Hugging Face 交易的监管审批状态或对价条款变化、交易终止、或新 8-K/季报披露与你 quick_map 的核心变量相反。

下一步最有用的问题：9/2 这笔 Hugging Face 收购，你是要把它作为 NVDA 研究包里的一条预期变量正式建进去（软件/开发者生态对定价的影响、约 119 亿美元对价的资本配置口径），还是先只记一条 watch item、等 2027H1 交割进展再说？前者我进 `research-loop` 并把 readiness 往上推，后者我只改这条 working view 的刷新条件。
