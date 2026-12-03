# Reading the results

Read when writing the answer after a run: how to explain each figure, and what to tell the user for each warning code.

How to read the figures for a non-specialist:

- **Payback / délai de retour**: years until the money put in has come back. If `payback_reversed` is true, the money came back and was then spent again (for example a replacement): lead with `sustained_payback_years`, the date after which it stays recovered, and never present the first payback alone.
- **NPV / VAN**: total gain expressed in today's money after requiring the discount rate. Above zero means the project beats that required return.
- **IRR / TRI**: the yearly return the project is equivalent to. Compare it with the discount rate or the loan rate.
- **ROI**: total net gain over the period divided by the outlay. It ignores time, so never present it alone for long projects.
- **Profitability index / indice de profitabilité**: value created per unit invested; above 1 is positive.
- **Peak funding need / besoin maximal de trésorerie**: the most the user is out of pocket at any time, and in which year. `additional_funding_after_year0` is what must be found beyond the initial outlay.
- **DSCR**: yearly project cash flow divided by the loan payment. Below 1, the project does not cover its own loan that year.

## Warning codes:

| Code | Tell the user |
|---|---|
| `investment_not_recovered_within_horizon` | The outlay is not paid back within the period studied |
| `payback_reversed` | The outlay was recovered, then later costs pushed the cumulative total back below zero. Give the lasting payback, or say it is never durably recovered |
| `additional_funding_needed_after_year0` | Losses after the start exceed the initial outlay at some point: more money must be brought in later |
| `irr_not_found_between_-99pct_and_1000pct` | Irregular flows and no IRR found in the range searched; it may not exist. Rely on NPV |
| `irr_outside_-99pct_1000pct` | An IRR exists but lies outside the range searched (typically above +1000 %) |
| `irr_does_not_exist_no_sign_change` | Flows are all gains or all losses, so no IRR exists |
| `irr_indeterminate_all_flows_zero` | All flows are zero; there is nothing to compute |
| `irr_uniqueness_not_proven_use_npv` | One IRR was found but the flows are irregular and other values cannot be excluded: quote it with that caveat and rely on NPV |
| `multiple_irr_use_npv` | Several rates cancel the NPV, so no single IRR is meaningful and `irr_pct` is empty (candidates are listed in `irr_candidates_pct`). Rely on NPV |
| `sensitivity_skipped_zero_value:<variable>` | That variable is zero or absent, so a percentage change has no effect; it was left out of the sensitivity table. To test it, give it a non-zero value in a scenario |
| `negative_cash_flow_during_loan` | In some years the loan payment exceeds what the project brings in; the user must cover the gap from other funds |
| `dscr_below_1` | In at least one year the project's cash flow is lower than the loan payment; a lender would look at this first |
| `equity_discount_rate_defaulted_to_project_rate` | No required return on own funds was given, so the project rate was reused; the equity NPV is probably optimistic |
| `sensitivity_skipped_unused_variable:<variable>` | That variable plays no role because explicit `cash_flows` were given; it was left out of the sensitivity table |
| `loan_covers_full_outlay_equity_metrics_undefined` | Nothing is invested from own funds, so return on equity cannot be computed |

IRR, payback and funding codes can appear with an `equity_` prefix when they concern the equity block.

When a loan is present the output has two blocks: `project` (the investment on its own merits) and `equity` (what the user's own money earns after loan payments). Show both and explain the difference, because a loan can make a mediocre project look good on equity while adding risk.
