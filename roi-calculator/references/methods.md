# Methods and limits / Méthodes et limites

Read this when a user questions a formula, when results look odd, or when a professional wants the conventions spelled out.

## Conventions

- Annual periods; year 0 is the day the money is spent; every later flow is counted at the end of its year. Real projects receive income during the year, so NPV is slightly understated.
- One discount rate for the whole horizon for the project (`discount_rate`), and a separate one for own funds when there is a loan (`equity_discount_rate`).
- `residual_value` and `one_off` items are added on top of the yearly flows, including explicit `cash_flows`. Revenue, cost and growth fields cannot be combined with `cash_flows`.
- Growth rates apply from year 2 (year 1 uses the stated value).
- Amounts are nominal or real, as the user supplies them. Do not mix: nominal flows go with a nominal rate, real flows with a real rate.

## Catalog

A catalog is only another way of entering the same model: investment lines add up to `initial_investment`, sales lines add up to `annual_revenue`, and their unit costs are added to `annual_costs`, read as fixed yearly costs. Quantities are per year and identical every year; growth is applied to total revenue and total costs, not line by line. The flat values appear in `normalized_inputs`, so a result stays reproducible without the catalog. Scenarios may override a flat field (`annual_revenue`) or replace the whole catalog.

## Interactive page

`scripts/roi_sim.py` generates a page whose calculation runs in the visitor's browser (`ENGINE_JS`). It is a second implementation, deliberately limited to conventional cases: NPV, IRR when the flows change sign once, payback, ROI, funding need, thresholds. The test suite runs it under Node and compares it with `roi.py` to the cent. Loans, one-off items, scenarios and sensitivity are left to the official engine, reached through the page's JSON export.

## Choosing between indicators

| Question asked | Indicator to lead with | Why |
|---|---|---|
| "When do I get my money back?" | Payback, then discounted payback | Intuitive, but ignores everything after the payback date |
| "Is it worth more than leaving the money elsewhere?" | NPV | Measures value created against the required return |
| "What return is it equivalent to?" | IRR | Comparable to a savings or loan rate |
| "Which of two projects?" | NPV over the same horizon | IRR and payback can rank projects wrongly when sizes or durations differ |
| "How much do I get per euro invested?" | Profitability index | Useful when the budget is limited |

## Known pitfalls

- **IRR with unconventional flows.** If flows change sign more than once (for example a large replacement cost mid-life), several IRRs can exist, though often only one does. The script treats three cases. Conventional flows (one sign change) have exactly one IRR. For irregular flows it searches the roots numerically, including roots that touch zero without crossing it and pairs of roots closer than the scan grid; several roots give an empty IRR with the candidates listed. A single root is reported as certain only when the cumulative undiscounted flows start negative, change sign once and end positive (Norstrom's criterion, which establishes a unique positive IRR); otherwise it is reported with the status `unverified_unique`. The numerical search is careful but is not a proof of exhaustiveness.
- **IRR search range.** Roots are searched between -99 % and +1000 %. For conventional flows the script can tell that an IRR exists outside that range; for irregular flows it can only say that none was found.
- **Payback that does not last.** The usual payback is the first time the cumulative total reaches zero. A later replacement or dismantling cost can push it back below zero, so the script also gives the sustained payback and flags the reversal. A project can show a short first payback and still end with a loss.
- **Discount rate with a loan.** The return required on own funds is not the project's: debt concentrates the risk on the equity. Reusing the project rate, or worse the loan rate, overstates the equity NPV. The script accepts a separate `equity_discount_rate` and warns when it falls back to the project rate.
- **Profitable but short of cash.** A positive NPV says nothing about the worst year. Read the peak funding need, the additional funding after year 0 and, with a loan, the minimum DSCR.
- **Sensitivity on zero or unused variables.** The variation is a percentage of the base value, so a variable at zero cannot be tested this way; a revenue or cost variable is unused when explicit `cash_flows` are given. Both are skipped with a warning.
- **IRR assumes reinvestment at the IRR.** A very high IRR on a short project does not mean the money keeps earning that rate afterwards.
- **ROI ignores time.** 100 % in 5 years and 100 % in 25 years are not the same result.
- **Leverage.** Borrowing raises return on equity whenever the project's IRR exceeds the loan rate, and lowers it otherwise. It always adds a fixed payment, hence the `negative_cash_flow_during_loan` warning.
- **Residual value.** Often optimistic. Test the result with zero.
- **Sensitivity is one-at-a-time.** It does not show what happens when several inputs go wrong together; scenarios do.

## Scope

This is a general-purpose economic profitability calculator, not a universal one: it works on yearly, pre-tax figures for projects that fit a single outlay followed by yearly flows. Anything else is out of scope unless netted into the yearly figures by the user.

## Not modelled

Tax, depreciation schedules, VAT, working capital, inflation indexing by formula, monthly seasonality, probability distributions. Users needing these should net them into the yearly figures (or use `cash_flows`) and have the specifics checked by an accountant or adviser.

## Extending

`scripts/roi.py` exposes `run(dict) -> dict`, `npv`, `irr_analysis`, `payback`, `sustained_payback`, `annuity`, `loan_schedule`. The input contract is `schema.json`; every result carries `engine_version`, `schema_version`, the normalised inputs and the calculation conventions, so it can be reproduced without the original conversation. Sector calculators can build yearly `cash_flows` from their own logic and pass them in, keeping the indicators identical across domains.

## Formulas used by the engine

Flows: `CF0 = -initial_investment + subsidy`. For year t = 1..n: `CFt = annual_revenue x (1+revenue_growth)^(t-1) - annual_costs x (1+cost_growth)^(t-1)`, plus any `one_off` amount of that year, plus `residual_value` in year n. Flows are taken at year end.

- `NPV = sum of CFt / (1+r)^t` for t = 0..n
- `IRR` = rate where NPV = 0, searched between -99 % and +1000 %. Flows with a single sign change have exactly one IRR, found by bisection. Irregular flows are scanned on a fine grid, including roots that only touch zero: several roots mean no IRR is reported, and a single root is marked unproven unless the cumulative flows change sign only once. This search is numerical and cannot guarantee that every root of irregular flows is found
- `ROI = sum of CFt / -CF0`
- `Profitability index = (NPV - CF0) / -CF0`
- `Payback` = first year where cumulative flows reach zero, interpolated linearly inside the year; discounted payback uses discounted flows; sustained payback is the last such crossing, after which the cumulative total stays non-negative
- Loan annuity `A = L x i / (1 - (1+i)^-m)` (or `L / m` if i = 0); equity flows = project flows + L at year 0, minus A during the m years; equity indicators are discounted at `equity_discount_rate`; `DSCR_t = CFt / A`
- Sensitivity: each chosen variable multiplied by (1 - delta) and (1 + delta), others unchanged, ranked by NPV swing; variables equal to zero, or unused because `cash_flows` is given, are skipped and flagged
- Thresholds: `max investment = initial_investment + NPV` and `min revenue = annual_revenue - NPV / sum((1+g)^(t-1) / (1+r)^t)`, both exact because NPV is linear in these two inputs
- Liquidity: peak funding need = the lowest point of the cumulative flows
- Catalog: `initial_investment = sum(unit_price x quantity)` over investment lines; `annual_revenue = sum(unit_price x quantity)` and `annual_costs = fixed costs + sum(unit_cost x quantity)` over sales lines
