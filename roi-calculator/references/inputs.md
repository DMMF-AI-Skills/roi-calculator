# Inputs: detailed rules

Read when collecting inputs for a loan, explicit `cash_flows` or a catalog.

## Discount rate

Discount rate (`discount_rate`): the yearly return the user requires from this project, that is what the same money could earn elsewhere at comparable risk. If they have no idea, do not invent a "market" figure: ask what the money would otherwise earn, or run the calculation at two or three rates (for instance 3 %, 5 %, 8 %) and show how the conclusion moves. A loan rate is not a discount rate: it is only a floor, since a project that returns less than its loan costs loses money, and using it as the required return overstates the value of a risky project.

With a loan, also ask for `equity_discount_rate`, the return required on the user's own money. Borrowing makes the own-funds position riskier, so this rate is normally higher than the project rate. If the user cannot give one, let the script default to the project rate, and say plainly that the equity NPV is then probably optimistic.

## cash_flows

`cash_flows` does not contain the upfront cost. The script rejects any input without `initial_investment`, because every indicator is measured against that outlay. If the user gives a single list starting with a negative amount, move that first amount into `initial_investment` (as a positive number) and keep the rest as `cash_flows`. Do not send `annual_revenue`, `annual_costs` or growth rates together with `cash_flows`: the script rejects the mix instead of silently ignoring them. `residual_value` and `one_off` are still added on top of `cash_flows`.

## Catalog

Catalog (`catalog`): use it when the user reasons in products or services rather than in totals ("I sell 900 units at 49", "I need two machines and a van"). It has two optional lists:

- `investment`: what is bought at the start, each line with `name`, `unit_price`, `quantity`. Their total is the initial investment, so do not send `initial_investment` as well.
- `sales`: what is sold each year, each line with `name`, `unit_price`, `unit_cost`, `quantity` (per year). Their total revenue is the yearly revenue, so do not send `annual_revenue` or `cash_flows` as well. Unit costs are added to `annual_costs`, which then means the fixed yearly costs only (rent, salaries, subscriptions).

The script rejects any overlap instead of guessing. Ask for the lines the user knows and do not pad the catalog with invented products or prices. The result carries a `catalog` block with each line's total, margin and share; mention the one or two lines that carry most of the revenue or margin.
