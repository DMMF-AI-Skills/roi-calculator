---
name: roi-calculator
description: "Economic profitability calculator (calculateur de rentabilité) - NPV/VAN, IRR/TRI, ROI, payback/délai de retour, loan impact, scenarios, sensitivity, HTML report. ALWAYS use this skill, before answering from your own reasoning, for any question of the form \"is it worth it / est-ce rentable / vaut-il le coup / ça se rembourse en combien de temps / amortissement\", or whenever a message gives an upfront cost (machine, équipement, travaux, immobilier locatif, panneaux solaires, lancement d'activité, formation) with yearly gains, savings or costs over a number of years, or asks to compare two investments. Never compute VAN, TRI, ROI or payback by hand or with an ad-hoc script: run this skill's engine. Works in French and English."
---

# ROI Calculator / Calculateur de rentabilité

Help anyone, from a private individual to a finance professional, decide whether an investment pays off. The skill turns a plain-language description into a small set of inputs, runs a deterministic calculation, and explains the result in everyday words.

Reply in the user's language (French or English). Match their level: a private individual gets plain words ("you get your money back after 7 years"), a professional gets NPV/IRR vocabulary directly.

## Why a script

Discounting, IRR and loan schedules are easy to get slightly wrong by mental arithmetic, and a wrong number here can drive a real decision. Always compute with code, never in your head.

The reliability of a result depends on what actually computed it, so always tell the user which of these three modes was used:

1. **Official engine** - `scripts/roi.py` is present next to this file (Python 3, standard library only). Use it. The output carries `engine_version`; quote it. This is the only mode whose results follow the versioned, tested DMMF methodology. Rebuilt code can also be re-run if it is kept with its parameters, but nothing guarantees it applies the same conventions.
2. **Rebuilt engine** - the script is absent (the skill was installed as instructions only) but code execution is available. Write code from the "Formulas" section and run it, then label the result "simulation computed with code rebuilt for this conversation, not with the official engine". Edge cases (irregular flows, several IRRs) are handled less carefully in this mode, so on such flows rely on NPV and say so. Mention that installing the full skill folder gives the official engine.
3. **No code execution** - give an indicative estimate only: show the formulas and each intermediate figure, round visibly, label it "indicative estimate, to be recomputed", and do not present an IRR to more than one decimal.

Never present modes 2 or 3 as equivalent to mode 1.

## Workflow

### 1. Collect the inputs

Extract what the user already gave, then ask only for what is missing and matters. Two inputs are indispensable: the upfront cost and what it brings in (or saves) per year. For the rest, propose a default and state it rather than interrogating the user.

| Field | Meaning | Default if unknown |
|---|---|---|
| `initial_investment` | Upfront cost (positive number) | always required, including with `cash_flows` |
| `annual_revenue` | Year-1 income or savings | required (or `cash_flows`) |
| `horizon_years` | Period studied | lifetime of the asset; say which you assumed |
| `annual_costs` | Year-1 running costs (maintenance, insurance, fees) | 0, flagged |
| `discount_rate` | Required yearly return on the project, as a decimal | see below |
| `equity_discount_rate` | Required yearly return on the user's own funds, only with a loan | ask; if unknown the script reuses `discount_rate` and warns |
| `revenue_growth`, `cost_growth` | Yearly drift (negative = wear, degradation) | 0 |
| `subsidy` | Grant or aid received at the start | 0 |
| `residual_value` | Resale value at the end | 0 |
| `one_off` | Dated exceptional items, e.g. a replacement in year 10 | none |
| `cash_flows` | Explicit net flows for years 1..n only (never year 0), replaces revenue/costs | none |
| `financing` | `loan_amount`, `rate`, `years` | none |
| `catalog` | Lines of products or services, instead of single totals | none; see below |

Discount rate (`discount_rate`): the yearly return the user requires from this project, i.e. what the same money could earn elsewhere at comparable risk. If they have no idea, do not invent a "market" figure: ask, or run two or three rates (for instance 3 %, 5 %, 8 %) and show how the conclusion moves. A loan rate is not a discount rate. With a loan, also ask for `equity_discount_rate`; if unknown the script reuses the project rate and warns that equity NPV is probably optimistic.

`cash_flows` never contains the upfront cost: `initial_investment` is always required, and `annual_revenue`, `annual_costs` and growth rates must not be sent with `cash_flows` (the script rejects the mix). Rules and examples: `references/inputs.md`.

Catalog (`catalog`): use it when the user reasons in products or services rather than totals. `investment` lines (`name`, `unit_price`, `quantity`) replace `initial_investment`; `sales` lines (`name`, `unit_price`, `unit_cost`, `quantity` per year) replace `annual_revenue`, and their unit costs join `annual_costs`, which then means fixed costs only. Do not pad the catalog with invented lines. Full rules: `references/inputs.md`. In the result, mention the one or two lines carrying most of the revenue or margin.

Never invent a cost, price, tariff or yield. If a figure is unknown, ask, or run a clearly labelled assumption and say it is an assumption.

Keep the frame consistent: amounts all pre-tax or all after-tax, all excluding or all including VAT, all in the same currency. Say which frame you used.

### 2. Run the calculation

Write the inputs to a JSON file and run:

```bash
python scripts/roi.py project.json                      # full JSON
python scripts/roi.py project.json --markdown --lang fr # ready-made tables (fr or en)
python scripts/roi.py project.json --html report.html --lang fr  # plus an HTML report
python scripts/roi.py project.json --html-interactive simulateur.html --lang fr  # plus an interactive page
```

Minimal input:

```json
{
  "name": "Achat d'une machine",
  "initial_investment": 100000,
  "horizon_years": 10,
  "discount_rate": 0.05,
  "annual_revenue": 22000,
  "annual_costs": 4000
}
```

Optional blocks (see `examples/projet_complet.json` for all of them together; the full input contract is `schema.json`):

```json
"financing":   {"loan_amount": 150000, "rate": 0.045, "years": 12},
"equity_discount_rate": 0.10,
"scenarios":   {"pessimiste": {"annual_revenue": 32000}, "optimiste": {"annual_revenue": 42000}},
"sensitivity": {"variables": ["annual_revenue", "initial_investment"], "delta": 0.10},
"catalog":     {"investment": [{"name": "Machine", "unit_price": 40000, "quantity": 2}],
                "sales": [{"name": "Produit A", "unit_price": 49, "unit_cost": 21, "quantity": 900}]}
```

Unless the user only wants a single quick figure, add a pessimistic and an optimistic scenario and a sensitivity analysis on the two or three most uncertain inputs. A single number hides the risk; the spread is what a decision needs.

To compare two options, run each one separately over the same horizon and discount rate, then put the results side by side.

### HTML report

The engine can write a self-contained HTML report with `--html FILE`: indicator cards, an animated chart of the cumulative cash flow, break-even thresholds, scenarios, sensitivity, warnings in plain language, the assumptions used and the yearly flows. It needs no internet connection and no external library.

In mode 1, produce this report by default for any full analysis and give the file to the user together with the written answer, which then stays short (verdict, the three or four figures that matter, warnings). Skip the report for a quick single-figure question, or if the user says they do not want a file.

Generated pages end with a discreet credit line linking to the skill. Tell the user once, in one sentence, that it exists and can be removed with `--no-signature`; if the file is meant for a client or carries their own branding, or they ask for a clean or white-label version, add the flag without asking.

Add `--html-fragment` when the user wants to put the result on their own website: the output is then a single `<section class="roi-report">` with its own scoped styles, to paste into an existing page.

### Interactive page

`--html-interactive FILE` writes a simulator with fields and sliders (catalog lines, period, required return, fixed costs, subsidy, growth, resale value), recalculated live; `--html-fragment` applies too. Offer it when the user wants to try values, hand a tool to a client, or put a calculator on a website, and tell them: it runs a reduced calculation (NPV, IRR, payback, ROI, funding need, thresholds), checked against the official engine by the tests; it does not handle loans, one-off items, scenarios or sensitivity; its "Export" button gives the JSON to run through `roi.py` for the full report.

Do not write or edit the report's HTML by hand or change its figures. In modes 2 and 3 the official report is not available; if a page is requested anyway, build a simple one carrying the mode's label.

### 3. Present the result

Structure the answer like this, in the user's language:

1. **Verdict in one sentence** - profitable or not under these assumptions, and the single figure that matters most to this user (usually payback for an individual, NPV/IRR for a professional).
2. **Key figures table** - from the script output, including the peak funding need and, with a loan, the minimum DSCR.
3. **Assumptions used** - every input, marking which ones came from the user and which are your defaults. Take them from `normalized_inputs` so none is missed, and give `engine_version` so the result can be reproduced.
4. **What moves the result** - scenarios and the top sensitivity drivers, in plain words ("a 10 % drop in yearly income cuts the gain by about 42 000 EUR"). For negotiation questions use the `breakeven` block: the highest price that still gives a zero NPV, the lowest yearly revenue, and the safety margin on revenue.
5. **Warnings** - translate every code in `warnings` into plain words using `references/reading-results.md`, which also explains how to read each figure for a non-specialist (payback, NPV, IRR, ROI, DSCR...). Read it before writing the answer whenever `warnings` is non-empty, `payback_reversed` is true, or a loan is present.
6. **One-line reminder** that this is an indicative simulation and not financial, tax or legal advice. Keep it to one line; the user needs the caveat, not a lecture.

With a loan the output has two blocks, `project` and `equity`: show both and explain the difference.

## Formulas

Needed in full here because a skill installed without its folder has no other copy. Flows are taken at year end: `CF0 = -initial_investment + subsidy`; for t = 1..n, `CFt = annual_revenue x (1+revenue_growth)^(t-1) - annual_costs x (1+cost_growth)^(t-1)`, plus `one_off` of that year, plus `residual_value` in year n.

- `NPV = sum CFt/(1+r)^t`, t = 0..n. `ROI = sum CFt / -CF0`. `Profitability index = (NPV - CF0) / -CF0`
- `IRR`: rate where NPV = 0, searched in [-99 %, +1000 %]. One sign change: one IRR (bisection). Several: report none, rely on NPV
- `Payback`: first year cumulative flows reach 0, interpolated inside the year; sustained payback = last such crossing
- Loan: `A = L x i / (1-(1+i)^-m)`; equity flows = project flows + L at year 0, minus A for m years, discounted at `equity_discount_rate`; `DSCR_t = CFt / A`
- Thresholds (exact, NPV is linear): `max investment = initial_investment + NPV`; `min revenue = annual_revenue - NPV / sum((1+g)^(t-1)/(1+r)^t)`
- Peak funding need = lowest point of the cumulative flows. Catalog: totals of `unit_price x quantity`; unit costs add to `annual_costs`

Conventions, sensitivity method, IRR search details and limits: `references/methods.md`.

## Limits to state honestly

The model is annual, year-end, and deterministic. Counting every flow at year end slightly understates value when money actually comes in monthly; on short horizons (about five years or less) this can shift the payback by a few months, so say so when the result is close to the user's threshold. It does not compute tax, depreciation, VAT recovery or inflation by itself: the user's figures must already reflect the frame they want. For regulated or sector-specific cases (tax schemes, feed-in tariffs, subsidies with conditions), use the figures the user supplies and recommend they have the specifics confirmed by the relevant professional.
