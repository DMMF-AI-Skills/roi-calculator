#!/usr/bin/env python3
"""General-purpose profitability calculator / Calculateur généraliste de rentabilité économique.

Standard library only. Reads a JSON project description (contract: schema.json),
prints JSON results (or a Markdown summary with --markdown).

Usage:
    python roi.py project.json
    python roi.py project.json --markdown --lang fr
    python roi.py project.json --html report.html --lang fr
    python roi.py project.json --html-interactive simulateur.html --lang fr
    cat project.json | python roi.py -

All amounts are pre-tax unless the user has already netted taxes out of them.
This is a simulation tool, not financial, tax or legal advice.
"""
import argparse
import copy
import json
import math
import sys

ENGINE_VERSION = "1.2.0"
SCHEMA_VERSION = "1.1"

DEFAULTS = {
    "name": "Projet",
    "currency": "EUR",
    "initial_investment": None,   # required, > 0, paid at year 0
    "subsidy": 0.0,               # received at year 0
    "horizon_years": None,        # required unless cash_flows is given
    "discount_rate": 0.0,         # required return on the project, e.g. 0.05
    "equity_discount_rate": None,  # required return on own funds (with a loan)
    "annual_revenue": 0.0,        # year-1 value
    "revenue_growth": 0.0,        # per year, > -1 (negative = degradation)
    "annual_costs": 0.0,          # year-1 value
    "cost_growth": 0.0,           # per year, > -1
    "residual_value": 0.0,        # added to the last year
    "cash_flows": None,           # explicit net flows for years 1..n
    "one_off": [],                # [{"year": 10, "amount": -8000, "label": "..."}]
    "financing": None,            # {"loan_amount":, "rate":, "years":}
}
NUMERIC = ["initial_investment", "subsidy", "discount_rate", "annual_revenue",
           "revenue_growth", "annual_costs", "cost_growth", "residual_value"]
# fields that describe computed flows and are meaningless next to cash_flows
COMPUTED_FLOW_FIELDS = ["annual_revenue", "revenue_growth", "annual_costs", "cost_growth"]

CONVENTIONS = {
    "period": "annual",
    "flow_timing": "year 0 = day of the outlay; every later flow at year end",
    "growth": "applies from year 2 (year 1 uses the stated value)",
    "residual_value_and_one_off": "added on top of the yearly flows, including explicit cash_flows",
    "payback": "linear interpolation inside the year",
    "irr_search_range_pct": [-99.0, 1000.0],
    "tax": "not modelled; inputs are taken as given",
    "catalog": "investment lines sum to initial_investment; sales lines sum to annual_revenue "
               "and their unit costs are added to annual_costs (fixed costs); quantities are per year",
}

IRR_LO, IRR_HI = -0.99, 10.0


class InputError(ValueError):
    pass


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _normalise(raw):
    if not isinstance(raw, dict):
        raise InputError("The project must be a JSON object")
    unknown = set(raw) - set(DEFAULTS)
    if unknown:
        raise InputError("Unknown field(s): " + ", ".join(sorted(unknown)))
    p = dict(DEFAULTS)
    p.update(raw)
    for k in ("name", "currency"):
        if not isinstance(p[k], str):
            raise InputError("Field %s must be text" % k)
    if p["initial_investment"] is None:
        raise InputError("Missing required field: initial_investment (the year-0 outlay "
                         "is always required, even when cash_flows is given: cash_flows "
                         "only covers years 1..n)")
    for k in NUMERIC:
        if not _is_num(p[k]):
            raise InputError("Field %s must be a finite number" % k)
    if p["initial_investment"] <= 0:
        raise InputError("initial_investment must be > 0")
    if p["subsidy"] < 0:
        raise InputError("subsidy must be >= 0")
    if p["discount_rate"] <= -1:
        raise InputError("discount_rate must be > -1")
    for k in ("revenue_growth", "cost_growth"):
        if p[k] <= -1:
            raise InputError("%s must be > -1 (a drop of 100 %% or more per year "
                             "makes no economic sense)" % k)
    if p["equity_discount_rate"] is not None:
        if not _is_num(p["equity_discount_rate"]) or p["equity_discount_rate"] <= -1:
            raise InputError("equity_discount_rate must be a finite number > -1")

    if p["cash_flows"] is not None:
        cf = p["cash_flows"]
        if not isinstance(cf, list) or not cf or not all(_is_num(x) for x in cf):
            raise InputError("cash_flows must be a non-empty list of finite numbers")
        clash = [k for k in COMPUTED_FLOW_FIELDS if k in raw]
        if clash:
            raise InputError("cash_flows already gives the net flow of each year; remove "
                             + ", ".join(clash) + " (they would be ignored)")
        if raw.get("horizon_years") not in (None, len(cf)):
            raise InputError("horizon_years (%s) does not match the %d values of cash_flows"
                             % (raw["horizon_years"], len(cf)))
        p["horizon_years"] = len(cf)
    n = p["horizon_years"]
    if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= 100:
        raise InputError("horizon_years must be an integer between 1 and 100")

    if not isinstance(p["one_off"], list):
        raise InputError("one_off must be a list")
    for item in p["one_off"]:
        if not isinstance(item, dict):
            raise InputError("each one_off item must be an object with year and amount")
        y = item.get("year")
        if isinstance(y, bool) or not isinstance(y, int) or not 0 <= y <= n:
            raise InputError("one_off year must be an integer between 0 and horizon_years")
        if not _is_num(item.get("amount")):
            raise InputError("one_off amount must be a finite number")

    f = p["financing"]
    if f is not None:
        if not isinstance(f, dict) or set(f) != {"loan_amount", "rate", "years"}:
            raise InputError("financing needs exactly loan_amount, rate and years")
        if not _is_num(f["loan_amount"]) or f["loan_amount"] <= 0:
            raise InputError("financing: loan_amount must be a finite number > 0")
        if not _is_num(f["rate"]) or f["rate"] < 0:
            raise InputError("financing: rate must be a finite number >= 0")
        y = f["years"]
        if isinstance(y, bool) or not isinstance(y, int) or not 1 <= y <= n:
            raise InputError("financing years must be an integer between 1 and horizon_years")
    elif p["equity_discount_rate"] is not None:
        raise InputError("equity_discount_rate only applies when financing is given")
    return p


# ------------------------------------------------------------------ catalog

def _catalog_lines(lines, kind):
    if not isinstance(lines, list) or not lines or len(lines) > 200:
        raise InputError("catalog.%s must be a list of 1 to 200 lines" % kind)
    allowed = {"name", "unit_price", "quantity"} | ({"unit_cost"} if kind == "sales" else set())
    out = []
    for i, line in enumerate(lines, 1):
        where = "catalog.%s line %d" % (kind, i)
        if not isinstance(line, dict):
            raise InputError(where + " must be an object")
        extra = set(line) - allowed
        if extra:
            raise InputError(where + ": unknown field(s) " + ", ".join(sorted(extra)))
        name = line.get("name")
        if not isinstance(name, str) or not name.strip():
            raise InputError(where + ": name must be a non-empty text")
        row = {"name": name.strip()}
        for k in ("unit_price", "quantity") + (("unit_cost",) if kind == "sales" else ()):
            v = line.get(k, 0 if k == "unit_cost" else None)
            if not _is_num(v) or v < 0:
                raise InputError("%s: %s must be a finite number >= 0" % (where, k))
            row[k] = v
        out.append(row)
    return out


def expand_catalog(raw):
    """Turns the optional catalog into the plain fields of the model.

    catalog.investment : lines (name, unit_price, quantity) whose total IS
                         initial_investment (which must then be absent).
    catalog.sales      : lines (name, unit_price, unit_cost, quantity per year)
                         whose total revenue IS annual_revenue (which must be
                         absent); their variable costs are ADDED to
                         annual_costs, which then means fixed yearly costs.
    Returns (flat project without catalog, summary or None)."""
    if not isinstance(raw, dict) or "catalog" not in raw:
        return raw, None
    cat = raw["catalog"]
    if not isinstance(cat, dict) or not cat or set(cat) - {"investment", "sales"}:
        raise InputError("catalog must contain investment and/or sales")
    flat = {k: v for k, v in raw.items() if k != "catalog"}
    summary = {}
    if "investment" in cat:
        if "initial_investment" in raw:
            raise InputError("catalog.investment already gives the initial investment; "
                             "remove initial_investment")
        lines = _catalog_lines(cat["investment"], "investment")
        total = sum(l["unit_price"] * l["quantity"] for l in lines)
        if total <= 0:
            raise InputError("catalog.investment total must be > 0")
        for l in lines:
            l["total"] = round(l["unit_price"] * l["quantity"], 2)
            l["share_pct"] = round(100.0 * l["unit_price"] * l["quantity"] / total, 2)
        flat["initial_investment"] = total
        summary["investment"] = {"lines": lines, "total": round(total, 2)}
    if "sales" in cat:
        for k in ("annual_revenue", "cash_flows"):
            if k in raw:
                raise InputError("catalog.sales already gives the yearly revenue; remove " + k)
        fixed = raw.get("annual_costs", 0.0)
        if not _is_num(fixed):
            raise InputError("Field annual_costs must be a finite number")
        lines = _catalog_lines(cat["sales"], "sales")
        revenue = sum(l["unit_price"] * l["quantity"] for l in lines)
        variable = sum(l["unit_cost"] * l["quantity"] for l in lines)
        for l in lines:
            rev = l["unit_price"] * l["quantity"]
            l["revenue"] = round(rev, 2)
            l["cost"] = round(l["unit_cost"] * l["quantity"], 2)
            l["margin"] = round(rev - l["unit_cost"] * l["quantity"], 2)
            l["revenue_share_pct"] = round(100.0 * rev / revenue, 2) if revenue > 0 else 0.0
        flat["annual_revenue"] = revenue
        flat["annual_costs"] = fixed + variable
        summary["sales"] = {"lines": lines, "annual_revenue": round(revenue, 2),
                            "variable_costs": round(variable, 2), "fixed_costs": round(fixed, 2),
                            "annual_margin": round(revenue - variable - fixed, 2)}
    return flat, summary


# ---------------------------------------------------------------- core maths

def npv(rate, flows):
    """flows[0] is year 0."""
    return sum(cf / (1.0 + rate) ** t for t, cf in enumerate(flows))


def sign_changes(values):
    signs = [1 if x > 0 else -1 for x in values if x != 0]
    return sum(1 for a, b in zip(signs, signs[1:]) if a != b)


def _bisect(flows, lo, hi):
    f_lo = npv(lo, flows)
    for _ in range(200):
        mid = (lo + hi) / 2.0
        f_mid = npv(mid, flows)
        if f_mid == 0 or hi - lo < 1e-13:
            return mid
        if f_lo * f_mid < 0:
            hi = mid
        else:
            lo, f_lo = mid, f_mid
    return (lo + hi) / 2.0


def _golden_min(g, a, b):
    k = (math.sqrt(5.0) - 1.0) / 2.0
    c, d = b - k * (b - a), a + k * (b - a)
    gc, gd = g(c), g(d)
    for _ in range(120):
        if gc < gd:
            b, d, gd = d, c, gc
            c = b - k * (b - a)
            gc = g(c)
        else:
            a, c, gc = c, d, gd
            d = a + k * (b - a)
            gd = g(d)
    x = (a + b) / 2.0
    return x, g(x)


def irr_roots(flows):
    """Rates between -99 % and +1000 % where NPV is zero.

    The range is scanned on a fine grid (regular in log(1+r)). Sign changes
    are refined by bisection; cells where NPV approaches zero without
    crossing it on the grid are searched for a tangent (double) root or a
    pair of close roots. This is a careful numerical search, not a proof:
    for unconventional flows it cannot guarantee that every root is found.
    """
    scale = sum(abs(x) for x in flows)
    if scale == 0:
        return []
    tol = 1e-9 * scale
    steps = 2000
    ratio = ((1.0 + IRR_HI) / (1.0 + IRR_LO)) ** (1.0 / steps)
    xs = [(1.0 + IRR_LO) * ratio ** i - 1.0 for i in range(steps + 1)]
    fs = [npv(x, flows) for x in xs]
    roots = []
    for i in range(steps):
        if fs[i] == 0:
            roots.append(xs[i])
        elif fs[i] * fs[i + 1] < 0:
            roots.append(_bisect(flows, xs[i], xs[i + 1]))
    if fs[steps] == 0:
        roots.append(xs[steps])
    for i in range(1, steps):
        a, b, c = fs[i - 1], fs[i], fs[i + 1]
        if a * b > 0 and b * c > 0 and abs(b) <= abs(a) and abs(b) <= abs(c):
            s = 1.0 if b > 0 else -1.0
            x, gmin = _golden_min(lambda r: s * npv(r, flows), xs[i - 1], xs[i + 1])
            if gmin < -tol:      # dips through zero: two close roots
                roots.append(_bisect(flows, xs[i - 1], x))
                roots.append(_bisect(flows, x, xs[i + 1]))
            elif gmin <= tol:    # touches zero: double root
                roots.append(x)
    roots.sort()
    merged = []
    for r in roots:
        if not merged or abs(r - merged[-1]) > 1e-7:
            merged.append(r)
    return merged


def irr_analysis(flows):
    """Returns (rate or None, status, candidate rates).

    ok                 a single IRR, uniqueness established
    unverified_unique  one root found, flows unconventional, uniqueness not proven
    multiple           several roots: no single IRR is meaningful
    none               flows never change sign: no IRR exists
    indeterminate      all flows are zero
    outside_range      conventional flows: an IRR exists but beyond the range
    not_found_in_range unconventional flows: nothing found in the range
    """
    if all(x == 0 for x in flows):
        return None, "indeterminate", []
    changes = sign_changes(flows)
    if changes == 0:
        return None, "none", []
    if changes == 1:  # conventional: exactly one root for rate > -100 %
        if npv(IRR_LO, flows) * npv(IRR_HI, flows) > 0:
            return None, "outside_range", []
        return _bisect(flows, IRR_LO, IRR_HI), "ok", []
    roots = irr_roots(flows)
    if not roots:
        return None, "not_found_in_range", []
    if len(roots) > 1:
        return None, "multiple", roots
    # one root found. Norstrom's criterion: if the cumulative undiscounted
    # flows start negative, change sign once and end positive, there is
    # exactly one positive IRR.
    cum, cums = 0.0, []
    for x in flows:
        cum += x
        cums.append(cum)
    proven = cums[0] < 0 and cums[-1] > 0 and sign_changes(cums) == 1 and roots[0] > 0
    return roots[0], ("ok" if proven else "unverified_unique"), []


def irr(flows):
    return irr_analysis(flows)[0]


def irr_all(flows):
    """Every root found (see irr_roots for the limits of the search)."""
    return irr_roots(flows)


def payback(flows):
    """First time cumulative flows turn non-negative (linear interpolation
    inside the year). None if never reached within the horizon."""
    cum = flows[0]
    if cum >= 0:
        return 0.0
    for t in range(1, len(flows)):
        prev = cum
        cum += flows[t]
        if cum >= 0:
            return (t - 1) + (-prev / flows[t])
    return None


def sustained_payback(flows):
    """Time after which cumulative flows stay non-negative until the end.
    None if the project ends with a negative cumulative total."""
    cums, cum = [], 0.0
    for x in flows:
        cum += x
        cums.append(cum)
    if cums[-1] < 0:
        return None
    last_neg = max((t for t, c in enumerate(cums) if c < 0), default=None)
    if last_neg is None:
        return 0.0
    return last_neg + (-cums[last_neg] / flows[last_neg + 1])


def annuity(amount, rate, years):
    if rate == 0:
        return amount / years
    return amount * rate / (1.0 - (1.0 + rate) ** -years)


def loan_schedule(amount, rate, years):
    a, bal, rows = annuity(amount, rate, years), amount, []
    for t in range(1, years + 1):
        interest = bal * rate
        principal = a - interest
        bal = max(0.0, bal - principal)
        rows.append({"year": t, "payment": round(a, 2), "interest": round(interest, 2),
                     "principal": round(principal, 2), "balance": round(bal, 2)})
    return rows


# ------------------------------------------------------------ project model

def build_flows(p):
    n = p["horizon_years"]
    flows = [-p["initial_investment"] + p["subsidy"]]
    for t in range(1, n + 1):
        if p["cash_flows"] is not None:
            cf = float(p["cash_flows"][t - 1])
        else:
            rev = p["annual_revenue"] * (1.0 + p["revenue_growth"]) ** (t - 1)
            cost = p["annual_costs"] * (1.0 + p["cost_growth"]) ** (t - 1)
            cf = rev - cost
        flows.append(cf)
    flows[n] += p["residual_value"]
    for item in p["one_off"]:
        flows[item["year"]] += item["amount"]
    return flows


def _r2(v):
    return None if v is None else round(v, 2)


def metrics(flows, rate):
    outlay = -flows[0]
    total = sum(flows)
    value = npv(rate, flows)
    disc = [cf / (1.0 + rate) ** t for t, cf in enumerate(flows)]
    cums, cum = [], 0.0
    for x in flows:
        cum += x
        cums.append(cum)
    low = min(range(len(cums)), key=lambda t: cums[t])
    peak_need = max(0.0, -cums[low])
    r, status, candidates = irr_analysis(flows)
    first, kept = payback(flows), sustained_payback(flows)
    out = {
        "discount_rate_pct": round(100.0 * rate, 3),
        "net_outlay_year0": round(outlay, 2),
        "total_net_gain": round(total, 2),
        "roi_pct": round(100.0 * total / outlay, 2) if outlay > 0 else None,
        "npv": round(value, 2),
        "irr_pct": None if r is None else round(100.0 * r, 2),
        "irr_status": status,
        "profitability_index": round((value + outlay) / outlay, 3) if outlay > 0 else None,
        "payback_years": _r2(first),
        "sustained_payback_years": _r2(kept),
        "payback_reversed": first is not None and (kept is None or kept > first + 1e-9),
        "discounted_payback_years": _r2(payback(disc)),
        "sustained_discounted_payback_years": _r2(sustained_payback(disc)),
        "peak_funding_need": round(peak_need, 2),
        "low_point_year": low,
        "additional_funding_after_year0": round(max(0.0, peak_need - max(0.0, outlay)), 2),
    }
    if candidates:
        out["irr_candidates_pct"] = [round(100.0 * x, 2) for x in candidates]
    return out


IRR_WARNINGS = {
    "multiple": "multiple_irr_use_npv",
    "unverified_unique": "irr_uniqueness_not_proven_use_npv",
    "none": "irr_does_not_exist_no_sign_change",
    "indeterminate": "irr_indeterminate_all_flows_zero",
    "outside_range": "irr_outside_-99pct_1000pct",
    "not_found_in_range": "irr_not_found_between_-99pct_and_1000pct",
}


def _block_warnings(m, warnings, prefix):
    code = IRR_WARNINGS.get(m["irr_status"])
    if code:
        warnings.append(prefix + code)
    if m["payback_years"] is None:
        warnings.append(prefix + "investment_not_recovered_within_horizon")
    elif m["payback_reversed"]:
        warnings.append(prefix + "payback_reversed")
    if m["additional_funding_after_year0"] > 0:
        warnings.append(prefix + "additional_funding_needed_after_year0")


def _breakeven(p, flows, rate):
    """Exact thresholds (NPV is linear in both quantities)."""
    value = npv(rate, flows)
    max_inv = p["initial_investment"] + value
    out = {"max_initial_investment_for_npv_zero": round(max_inv, 2) if max_inv > 0 else None}
    if p["cash_flows"] is None:
        k = sum((1.0 + p["revenue_growth"]) ** (t - 1) / (1.0 + rate) ** t
                for t in range(1, p["horizon_years"] + 1))
        rev_be = p["annual_revenue"] - value / k
        out["min_annual_revenue_for_npv_zero"] = round(rev_be, 2)
        if p["annual_revenue"] > 0:
            out["revenue_safety_margin_pct"] = round(
                100.0 * (p["annual_revenue"] - rev_be) / p["annual_revenue"], 2)
    return out


def evaluate(raw):
    raw, catalog = expand_catalog(raw)
    p = _normalise(raw)
    flows = build_flows(p)
    rate = p["discount_rate"]
    warnings = []
    cums, cum = [], 0.0
    for x in flows:
        cum += x
        cums.append(round(cum, 2))
    res = {
        "engine_version": ENGINE_VERSION,
        "schema_version": SCHEMA_VERSION,
        "name": p["name"],
        "currency": p["currency"],
        "horizon_years": p["horizon_years"],
        "normalized_inputs": None,  # filled below
        "calculation_conventions": CONVENTIONS,
        "project": metrics(flows, rate),
        "breakeven": _breakeven(p, flows, rate),
        "cash_flows": [round(x, 2) for x in flows],
        "cumulative_cash_flows": cums,
        "warnings": warnings,
    }
    _block_warnings(res["project"], warnings, "")

    f = p["financing"]
    if f is not None:
        eq_rate = p["equity_discount_rate"]
        if eq_rate is None:
            eq_rate = p["equity_discount_rate"] = rate
            warnings.append("equity_discount_rate_defaulted_to_project_rate")
        schedule = loan_schedule(f["loan_amount"], f["rate"], f["years"])
        a = annuity(f["loan_amount"], f["rate"], f["years"])
        eq = list(flows)
        eq[0] += f["loan_amount"]
        for t in range(1, f["years"] + 1):
            eq[t] -= a
        dscr = [(t, flows[t] / a) for t in range(1, f["years"] + 1)]
        worst = min(dscr, key=lambda x: x[1])
        res["financing"] = {
            "loan_amount": f["loan_amount"],
            "annual_payment": round(a, 2),
            "total_interest": round(a * f["years"] - f["loan_amount"], 2),
            "min_dscr": round(worst[1], 3),
            "min_dscr_year": worst[0],
            "worst_year_cash_flow": round(min(eq[1:]), 2),
            "schedule": schedule,
        }
        if eq[0] < 0:
            res["equity"] = metrics(eq, eq_rate)
            _block_warnings(res["equity"], warnings, "equity_")
        else:
            warnings.append("loan_covers_full_outlay_equity_metrics_undefined")
        res["equity_cash_flows"] = [round(x, 2) for x in eq]
        ecum, ecums = 0.0, []
        for x in eq:
            ecum += x
            ecums.append(round(ecum, 2))
        res["equity_cumulative_cash_flows"] = ecums
        if min(eq[1:f["years"] + 1]) < 0:
            warnings.append("negative_cash_flow_during_loan")
        if worst[1] < 1.0:
            warnings.append("dscr_below_1")
    res["normalized_inputs"] = p
    if catalog:
        res["catalog"] = catalog
    return res


def run(raw):
    """Base case + optional scenarios + optional sensitivity."""
    if not isinstance(raw, dict):
        raise InputError("The project must be a JSON object")
    base = {k: v for k, v in raw.items() if k not in ("scenarios", "sensitivity")}
    out = evaluate(base)
    flat = expand_catalog(base)[0]

    scenarios = raw.get("scenarios")
    if scenarios is not None:
        if not isinstance(scenarios, dict) or not all(isinstance(v, dict) for v in scenarios.values()):
            raise InputError("scenarios must map a label to an object of overridden fields")
        out["scenarios"] = {}
        for label, overrides in scenarios.items():
            variant = copy.deepcopy(base if "catalog" in overrides else flat)
            variant.update(overrides)
            r = evaluate(variant)
            out["scenarios"][label] = {"overrides": overrides, "project": r["project"],
                                       "equity": r.get("equity"), "warnings": r["warnings"]}

    sens = raw.get("sensitivity")
    if sens is not None:
        if not isinstance(sens, dict) or not isinstance(sens.get("variables"), list):
            raise InputError("sensitivity needs a list of variables")
        delta = sens.get("delta", 0.10)
        if not _is_num(delta) or not 0 < delta < 1:
            raise InputError("sensitivity delta must be between 0 and 1")
        table = []
        for var in sens["variables"]:
            if var not in NUMERIC:
                raise InputError("sensitivity variable not supported: %s" % var)
            if "cash_flows" in flat and var in COMPUTED_FLOW_FIELDS:
                out["warnings"].append("sensitivity_skipped_unused_variable:" + var)
                continue
            value = flat.get(var, DEFAULTS[var])
            if value == 0:
                out["warnings"].append("sensitivity_skipped_zero_value:" + var)
                continue
            row = {"variable": var}
            for tag, factor in (("low", 1 - delta), ("high", 1 + delta)):
                variant = copy.deepcopy(flat)
                variant[var] = value * factor
                m = evaluate(variant)["project"]
                row[tag] = {"npv": m["npv"], "irr_pct": m["irr_pct"],
                            "payback_years": m["payback_years"]}
            row["npv_swing"] = round(abs(row["high"]["npv"] - row["low"]["npv"]), 2)
            table.append(row)
        table.sort(key=lambda r: -r["npv_swing"])
        out["sensitivity"] = {"delta_pct": round(100 * delta, 2), "ranked": table}
    return out


# ----------------------------------------------------------------- markdown

LABELS = {
    "fr": {"metric": "Indicateur", "value": "Valeur", "outlay": "Mise de départ nette",
           "gain": "Gain net cumulé", "roi": "ROI", "npv": "VAN", "irr": "TRI",
           "rate": "Taux d'actualisation",
           "pi": "Indice de profitabilité", "pb": "Délai de retour",
           "spb": "Délai de retour définitif",
           "dpb": "Délai de retour actualisé", "years": "ans", "na": "non atteint",
           "peak": "Besoin maximal de trésorerie", "year": "année",
           "dscr": "Couverture de la dette (DSCR) minimale",
           "maxinv": "Investissement maximal (VAN nulle)",
           "minrev": "Recette annuelle minimale (VAN nulle)",
           "margin": "Marge de sécurité sur les recettes",
           "irr_txt": {"multiple": "plusieurs valeurs possibles", "none": "inexistant",
                       "indeterminate": "indéterminé", "outside_range": "hors plage de recherche",
                       "not_found_in_range": "non trouvé"},
           "unproven": "(unicité non établie)",
           "project": "Projet (hors financement)",
           "equity": "Fonds propres (après emprunt)", "scen": "Scénarios",
           "sens": "Sensibilité", "be": "Seuils", "warn": "Points d'attention",
           "engine": "Moteur",
           "note": "Simulation indicative, avant impôt sauf mention contraire. "
                   "Ne constitue pas un conseil financier, fiscal ou juridique."},
    "en": {"metric": "Metric", "value": "Value", "outlay": "Net initial outlay",
           "gain": "Cumulative net gain", "roi": "ROI", "npv": "NPV", "irr": "IRR",
           "rate": "Discount rate",
           "pi": "Profitability index", "pb": "Payback period",
           "spb": "Lasting payback",
           "dpb": "Discounted payback", "years": "years", "na": "not reached",
           "peak": "Peak funding need", "year": "year",
           "dscr": "Minimum debt service coverage (DSCR)",
           "maxinv": "Maximum investment (zero NPV)",
           "minrev": "Minimum annual revenue (zero NPV)",
           "margin": "Revenue safety margin",
           "irr_txt": {"multiple": "several possible values", "none": "does not exist",
                       "indeterminate": "indeterminate", "outside_range": "outside search range",
                       "not_found_in_range": "not found"},
           "unproven": "(uniqueness not established)",
           "project": "Project (before financing)",
           "equity": "Equity (after loan)", "scen": "Scenarios",
           "sens": "Sensitivity", "be": "Thresholds", "warn": "Warnings",
           "engine": "Engine",
           "note": "Indicative simulation, pre-tax unless stated otherwise. "
                   "Not financial, tax or legal advice."},
}


def _money(x, cur, lang):
    s = "{:,.0f}".format(x)
    if lang == "fr":
        s = s.replace(",", " ")
    return "%s %s" % (s, cur)


def _irr_text(m, L):
    if m["irr_pct"] is None:
        return L["irr_txt"][m["irr_status"]]
    text = "%s %%" % m["irr_pct"]
    return text + " " + L["unproven"] if m["irr_status"] == "unverified_unique" else text


def _block(title, m, cur, L, lang):
    yr = lambda v: L["na"] if v is None else "%s %s" % (v, L["years"])
    rows = [(L["rate"], "%s %%" % m["discount_rate_pct"]),
            (L["outlay"], _money(m["net_outlay_year0"], cur, lang)),
            (L["gain"], _money(m["total_net_gain"], cur, lang)),
            (L["roi"], L["na"] if m["roi_pct"] is None else "%s %%" % m["roi_pct"]),
            (L["npv"], _money(m["npv"], cur, lang)),
            (L["irr"], _irr_text(m, L)),
            (L["pi"], str(m["profitability_index"])),
            (L["pb"], yr(m["payback_years"]))]
    if m["payback_reversed"]:
        rows.append((L["spb"], yr(m["sustained_payback_years"])))
    rows += [(L["dpb"], yr(m["discounted_payback_years"])),
             (L["peak"], "%s (%s %d)" % (_money(m["peak_funding_need"], cur, lang),
                                         L["year"], m["low_point_year"]))]
    lines = ["### " + title, "", "| %s | %s |" % (L["metric"], L["value"]), "|---|---|"]
    lines += ["| %s | %s |" % r for r in rows]
    return lines + [""]


def to_markdown(out, lang="fr"):
    L, cur = LABELS[lang], out["currency"]
    lines = ["## %s — %d %s" % (out["name"], out["horizon_years"], L["years"]), ""]
    lines += _block(L["project"], out["project"], cur, L, lang)
    if out.get("equity"):
        lines += _block(L["equity"], out["equity"], cur, L, lang)
    if out.get("financing"):
        f = out["financing"]
        lines += ["%s : %s (%s %d)" % (L["dscr"], f["min_dscr"], L["year"], f["min_dscr_year"]), ""]
    be = out["breakeven"]
    rows = []
    if be.get("max_initial_investment_for_npv_zero") is not None:
        rows.append((L["maxinv"], _money(be["max_initial_investment_for_npv_zero"], cur, lang)))
    if "min_annual_revenue_for_npv_zero" in be:
        rows.append((L["minrev"], _money(be["min_annual_revenue_for_npv_zero"], cur, lang)))
    if "revenue_safety_margin_pct" in be:
        rows.append((L["margin"], "%s %%" % be["revenue_safety_margin_pct"]))
    if rows:
        lines += ["### " + L["be"], "", "| %s | %s |" % (L["metric"], L["value"]), "|---|---|"]
        lines += ["| %s | %s |" % r for r in rows] + [""]
    if out.get("scenarios"):
        lines += ["### " + L["scen"], "",
                  "| | %s | %s | %s |" % (L["npv"], L["irr"], L["pb"]), "|---|---|---|---|"]
        for label, s in out["scenarios"].items():
            m = s["project"]
            lines.append("| %s | %s | %s | %s |" % (
                label, _money(m["npv"], cur, lang), _irr_text(m, L),
                L["na"] if m["payback_years"] is None else m["payback_years"]))
        lines.append("")
    if out.get("sensitivity") and out["sensitivity"]["ranked"]:
        d = out["sensitivity"]["delta_pct"]
        lines += ["### %s (±%s %%)" % (L["sens"], d), "",
                  "| Variable | %s -%s%% | %s +%s%% |" % (L["npv"], d, L["npv"], d),
                  "|---|---|---|"]
        for r in out["sensitivity"]["ranked"]:
            lines.append("| %s | %s | %s |" % (r["variable"],
                                               _money(r["low"]["npv"], cur, lang),
                                               _money(r["high"]["npv"], cur, lang)))
        lines.append("")
    if out["warnings"]:
        lines += ["**%s:** %s" % (L["warn"], ", ".join(out["warnings"])), ""]
    lines.append("_%s %s roi.py %s._" % (L["note"], L["engine"], out["engine_version"]))
    return "\n".join(lines)


def _reject_constant(name):
    raise InputError("%s is not an accepted number" % name)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("input", help="JSON file, or - for stdin")
    ap.add_argument("--markdown", action="store_true", help="print a Markdown summary")
    ap.add_argument("--lang", choices=["fr", "en"], default="fr")
    ap.add_argument("--html", metavar="FILE", help="also write an HTML report to FILE")
    ap.add_argument("--html-interactive", metavar="FILE",
                    help="also write an interactive page (catalog with fields and sliders) to FILE")
    ap.add_argument("--html-fragment", action="store_true",
                    help="with --html / --html-interactive: one embeddable <section> instead of a full page")
    ap.add_argument("--no-signature", action="store_true",
                    help="omit the discreet \"Generated with DMMF ROI Calculator\" line from HTML outputs")
    ap.add_argument("--version", action="version", version=ENGINE_VERSION)
    args = ap.parse_args(argv)
    try:
        text = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
        project = json.loads(text, parse_constant=_reject_constant)
        out = run(project)
        if args.html or args.html_interactive:
            import os
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        if args.html_interactive:
            import roi_sim
            page = roi_sim.render(project, args.lang, fragment=args.html_fragment,
                                 signature=not args.no_signature)
            with open(args.html_interactive, "w", encoding="utf-8") as f:
                f.write(page)
    except (InputError, json.JSONDecodeError, OSError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    if args.html:
        import roi_html
        with open(args.html, "w", encoding="utf-8") as f:
            f.write(roi_html.render(out, args.lang, fragment=args.html_fragment,
                                       signature=not args.no_signature))
    print(to_markdown(out, args.lang) if args.markdown
          else json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
