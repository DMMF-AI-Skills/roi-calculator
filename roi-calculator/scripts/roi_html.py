#!/usr/bin/env python3
"""HTML report for roi.py results / Rapport HTML des résultats de roi.py.

Standard library only, no external asset: the page works offline and can be
embedded in a website (fragment mode: one <section> with scoped styles).

    python roi.py project.json --html report.html --lang fr
    python roi.py project.json --html block.html --html-fragment

Every figure comes from the result of roi.run(); nothing is recomputed here.
"""
from html import escape

BLUE, ORANGE = "#2563eb", "#ea580c"   # validated pair (CVD-safe, >= 3:1 on white)

T = {
    "fr": {
        "cat_inv": "Catalogue — investissement de départ", "cat_sales": "Catalogue — ventes annuelles",
        "cat_name": "Produit ou service", "cat_price": "Prix unitaire", "cat_cost": "Coût unitaire",
        "cat_qty": "Quantité", "cat_qty_y": "Quantité par an", "total": "Total", "cat_rev": "Chiffre d'affaires",
        "cat_margin": "Marge", "cat_share": "Part", "cat_fixed": "charges fixes annuelles en plus : {a}",
        "lang": "fr", "years": "ans", "year": "Année", "yes": "Rentable", "no": "Non rentable",
        "verdict_yes": "VAN positive : le projet dépasse le rendement exigé de {r} %.",
        "verdict_no": "VAN négative : le projet n'atteint pas le rendement exigé de {r} %.",
        "npv": "VAN", "npv_h": "gain en valeur d'aujourd'hui",
        "irr": "TRI", "irr_h": "rendement annuel équivalent",
        "pb": "Délai de retour", "pb_h": "mise de départ récupérée",
        "spb_h": "récupération définitive",
        "roi": "ROI", "roi_h": "gain net / mise de départ",
        "peak": "Besoin maximal de trésorerie", "peak_h": "point bas en année {y}",
        "dscr": "DSCR minimal", "dscr_h": "couverture de l'emprunt, année {y}",
        "na": "non atteint", "project": "Projet", "equity": "Fonds propres",
        "project_sub": "hors financement, actualisé à {r} %",
        "equity_sub": "après emprunt, actualisé à {r} %",
        "chart": "Trésorerie cumulée du projet", "chart_sub": "en {cur}, fin de chaque année",
        "pos": "Cumul positif", "neg": "Cumul négatif", "cum": "Cumul", "flow": "Flux de l'année",
        "thresholds": "Seuils de rentabilité", "maxinv": "Investissement maximal",
        "minrev": "Recette annuelle minimale", "margin": "Marge de sécurité sur les recettes",
        "th_h": "valeurs pour lesquelles la VAN est nulle",
        "scen": "Scénarios", "base": "Référence", "sens": "Sensibilité",
        "sens_sub": "VAN quand une seule hypothèse varie de ±{d} %",
        "variable": "Hypothèse", "low": "−{d} %", "high": "+{d} %",
        "warn": "Points d'attention", "inputs": "Hypothèses utilisées", "value": "Valeur",
        "flows": "Détail des flux annuels", "loan": "Échéancier de l'emprunt",
        "payment": "Annuité", "interest": "Intérêts", "principal": "Capital", "balance": "Reste dû",
        "eq_flow": "Flux fonds propres", "indicator": "Indicateur",
        "irr_txt": {"multiple": "plusieurs valeurs", "none": "inexistant", "indeterminate": "indéterminé",
                    "outside_range": "hors plage", "not_found_in_range": "non trouvé"},
        "unproven": "unicité non établie",
        "note": "Simulation indicative, avant impôt sauf mention contraire. Ne constitue pas un "
                "conseil financier, fiscal ou juridique.",
        "engine": "Moteur roi.py {v} · schéma {s}",
        "fields": {"initial_investment": "Investissement initial", "subsidy": "Subvention",
                   "horizon_years": "Durée étudiée (ans)", "discount_rate": "Taux d'actualisation du projet",
                   "equity_discount_rate": "Taux d'actualisation des fonds propres",
                   "annual_revenue": "Recettes ou économies, année 1", "revenue_growth": "Évolution annuelle des recettes",
                   "annual_costs": "Charges, année 1", "cost_growth": "Évolution annuelle des charges",
                   "residual_value": "Valeur résiduelle", "cash_flows": "Flux saisis",
                   "one_off": "Éléments exceptionnels", "financing": "Emprunt"},
        "cf_given": "{n} flux annuels saisis", "loan_txt": "{a} à {r} % sur {y} ans",
        "w": {
            "investment_not_recovered_within_horizon": "La mise de départ n'est pas récupérée sur la durée étudiée.",
            "payback_reversed": "La mise de départ est récupérée, puis des dépenses ultérieures font repasser le cumul en négatif.",
            "additional_funding_needed_after_year0": "Des apports complémentaires sont nécessaires après l'investissement initial.",
            "multiple_irr_use_npv": "Plusieurs TRI possibles : se fier à la VAN.",
            "irr_uniqueness_not_proven_use_npv": "Flux irréguliers : l'unicité du TRI n'est pas établie, se fier à la VAN.",
            "irr_does_not_exist_no_sign_change": "Aucun TRI : les flux ne changent jamais de signe.",
            "irr_indeterminate_all_flows_zero": "TRI indéterminé : tous les flux sont nuls.",
            "irr_outside_-99pct_1000pct": "Le TRI existe mais sort de la plage de recherche (−99 % à +1000 %).",
            "irr_not_found_between_-99pct_and_1000pct": "Aucun TRI trouvé entre −99 % et +1000 % : se fier à la VAN.",
            "negative_cash_flow_during_loan": "Certaines années, l'annuité dépasse ce que rapporte le projet : il faut combler l'écart.",
            "dscr_below_1": "DSCR inférieur à 1 au moins une année : le projet ne couvre pas seul son emprunt.",
            "equity_discount_rate_defaulted_to_project_rate": "Taux des fonds propres non fourni : celui du projet a été repris, la VAN des fonds propres est probablement optimiste.",
            "loan_covers_full_outlay_equity_metrics_undefined": "L'emprunt couvre toute la mise : la rentabilité des fonds propres n'est pas calculable.",
            "sensitivity_skipped_zero_value": "Sensibilité non calculée (valeur nulle) : {v}.",
            "sensitivity_skipped_unused_variable": "Sensibilité non calculée (hypothèse sans effet avec des flux saisis) : {v}.",
            "equity_prefix": "Fonds propres — ",
        },
    },
    "en": {
        "cat_inv": "Catalog — initial investment", "cat_sales": "Catalog — yearly sales",
        "cat_name": "Product or service", "cat_price": "Unit price", "cat_cost": "Unit cost",
        "cat_qty": "Quantity", "cat_qty_y": "Quantity per year", "total": "Total", "cat_rev": "Revenue",
        "cat_margin": "Margin", "cat_share": "Share", "cat_fixed": "plus fixed yearly costs: {a}",
        "lang": "en", "years": "years", "year": "Year", "yes": "Profitable", "no": "Not profitable",
        "verdict_yes": "Positive NPV: the project beats the required return of {r} %.",
        "verdict_no": "Negative NPV: the project falls short of the required return of {r} %.",
        "npv": "NPV", "npv_h": "gain in today's money",
        "irr": "IRR", "irr_h": "equivalent yearly return",
        "pb": "Payback", "pb_h": "initial outlay recovered",
        "spb_h": "lasting recovery",
        "roi": "ROI", "roi_h": "net gain / initial outlay",
        "peak": "Peak funding need", "peak_h": "low point in year {y}",
        "dscr": "Minimum DSCR", "dscr_h": "loan coverage, year {y}",
        "na": "not reached", "project": "Project", "equity": "Equity",
        "project_sub": "before financing, discounted at {r} %",
        "equity_sub": "after loan, discounted at {r} %",
        "chart": "Cumulative project cash flow", "chart_sub": "in {cur}, end of each year",
        "pos": "Positive cumulative", "neg": "Negative cumulative", "cum": "Cumulative", "flow": "Flow of the year",
        "thresholds": "Break-even thresholds", "maxinv": "Maximum investment",
        "minrev": "Minimum annual revenue", "margin": "Revenue safety margin",
        "th_h": "values at which NPV is zero",
        "scen": "Scenarios", "base": "Base case", "sens": "Sensitivity",
        "sens_sub": "NPV when a single assumption moves by ±{d} %",
        "variable": "Assumption", "low": "−{d} %", "high": "+{d} %",
        "warn": "Warnings", "inputs": "Assumptions used", "value": "Value",
        "flows": "Yearly cash flows", "loan": "Loan schedule",
        "payment": "Payment", "interest": "Interest", "principal": "Principal", "balance": "Balance",
        "eq_flow": "Equity flow", "indicator": "Metric",
        "irr_txt": {"multiple": "several values", "none": "does not exist", "indeterminate": "indeterminate",
                    "outside_range": "out of range", "not_found_in_range": "not found"},
        "unproven": "uniqueness not established",
        "note": "Indicative simulation, pre-tax unless stated otherwise. Not financial, tax or legal advice.",
        "engine": "Engine roi.py {v} · schema {s}",
        "fields": {"initial_investment": "Initial investment", "subsidy": "Subsidy",
                   "horizon_years": "Period studied (years)", "discount_rate": "Project discount rate",
                   "equity_discount_rate": "Equity discount rate",
                   "annual_revenue": "Revenue or savings, year 1", "revenue_growth": "Yearly revenue change",
                   "annual_costs": "Running costs, year 1", "cost_growth": "Yearly cost change",
                   "residual_value": "Residual value", "cash_flows": "Flows entered",
                   "one_off": "One-off items", "financing": "Loan"},
        "cf_given": "{n} yearly flows entered", "loan_txt": "{a} at {r} % over {y} years",
        "w": {
            "investment_not_recovered_within_horizon": "The initial outlay is not recovered within the period studied.",
            "payback_reversed": "The outlay is recovered, then later costs push the cumulative total back below zero.",
            "additional_funding_needed_after_year0": "Additional funding is needed after the initial investment.",
            "multiple_irr_use_npv": "Several possible IRRs: rely on NPV.",
            "irr_uniqueness_not_proven_use_npv": "Irregular flows: the IRR may not be unique, rely on NPV.",
            "irr_does_not_exist_no_sign_change": "No IRR: flows never change sign.",
            "irr_indeterminate_all_flows_zero": "IRR indeterminate: all flows are zero.",
            "irr_outside_-99pct_1000pct": "The IRR exists but lies outside the search range (−99 % to +1000 %).",
            "irr_not_found_between_-99pct_and_1000pct": "No IRR found between −99 % and +1000 %: rely on NPV.",
            "negative_cash_flow_during_loan": "In some years the loan payment exceeds what the project brings in: the gap must be covered.",
            "dscr_below_1": "DSCR below 1 in at least one year: the project does not cover its loan on its own.",
            "equity_discount_rate_defaulted_to_project_rate": "No equity discount rate given: the project rate was reused, equity NPV is probably optimistic.",
            "loan_covers_full_outlay_equity_metrics_undefined": "The loan covers the whole outlay: return on equity cannot be computed.",
            "sensitivity_skipped_zero_value": "Sensitivity not computed (zero value): {v}.",
            "sensitivity_skipped_unused_variable": "Sensitivity not computed (no effect with entered flows): {v}.",
            "equity_prefix": "Equity — ",
        },
    },
}

ICONS = {
    "npv": '<path d="M4 18V6m0 12h16M8 14l3-4 3 2 5-6"/>',
    "irr": '<circle cx="7" cy="7" r="2.5"/><circle cx="17" cy="17" r="2.5"/><path d="M6 18L18 6"/>',
    "pb": '<circle cx="12" cy="12" r="8"/><path d="M12 7v5l3 2"/>',
    "roi": '<path d="M5 19V9m7 10V5m7 14v-7"/>',
    "peak": '<path d="M4 7h16v10H4zM4 11h16M8 15h3"/>',
    "dscr": '<path d="M12 4l7 3v5c0 4-3 7-7 8-4-1-7-4-7-8V7z"/>',
}

CSS = """
.roi-report{--blue:%(blue)s;--orange:%(orange)s;--ink:#0f172a;--muted:#64748b;--line:#e2e8f0;
--bg:#f8fafc;--card:#fff;--blue-soft:#eff6ff;--orange-soft:#fff7ed;color-scheme:light;
font-family:system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;color:var(--ink);
background:var(--bg);line-height:1.45;font-size:15px;padding:24px;box-sizing:border-box}
.roi-report *{box-sizing:border-box}
.roi-report .wrap{max-width:980px;margin:0 auto}
.roi-report h1{font-size:26px;line-height:1.2;margin:0 0 4px;letter-spacing:-.01em}
.roi-report h2{font-size:16px;margin:0 0 2px}
.roi-report .sub{color:var(--muted);font-size:13px;margin:0 0 14px}
.roi-report .head{display:flex;flex-wrap:wrap;gap:12px 20px;align-items:flex-start;justify-content:space-between;margin-bottom:18px}
.roi-report .badge{display:inline-flex;align-items:center;gap:8px;font-weight:600;font-size:14px;
padding:8px 14px;border-radius:999px;border:1px solid var(--line);background:var(--card);white-space:nowrap}
.roi-report .badge i{width:10px;height:10px;border-radius:50%%;background:var(--blue);display:block}
.roi-report .badge.no i{background:var(--orange);border-radius:2px}
.roi-report .verdict{margin:0 0 20px;padding:14px 16px;border-radius:12px;background:var(--blue-soft);border-left:4px solid var(--blue)}
.roi-report .verdict.no{background:var(--orange-soft);border-left-color:var(--orange)}
.roi-report .group{font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin:18px 0 8px}
.roi-report .group span{font-weight:400;text-transform:none;letter-spacing:0}
.roi-report .cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}
.roi-report .card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px;
box-shadow:0 1px 2px rgba(15,23,42,.04);animation:roi-in .5s ease-out both}
.roi-report .card .ic{width:30px;height:30px;border-radius:9px;background:var(--blue-soft);display:grid;place-items:center;margin-bottom:10px}
.roi-report .card.alt .ic{background:var(--orange-soft)}
.roi-report .card svg{width:18px;height:18px;fill:none;stroke:var(--blue);stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.roi-report .card.alt svg{stroke:var(--orange)}
.roi-report .card .k{font-size:12px;color:var(--muted);font-weight:600}
.roi-report .card .v{font-size:22px;font-weight:700;letter-spacing:-.01em;margin:2px 0;font-variant-numeric:tabular-nums}
.roi-report .card .h{font-size:12px;color:var(--muted)}
.roi-report .panel{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px;margin-top:16px}
.roi-report .legend{display:flex;gap:16px;font-size:12px;color:var(--muted);margin:0 0 6px}
.roi-report .legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px;vertical-align:-1px}
.roi-report .chart{position:relative}
.roi-report .chart svg{display:block;width:100%%;height:auto}
.roi-report .chart text{font-size:11px;fill:var(--muted);font-variant-numeric:tabular-nums}
.roi-report .chart .lab{fill:var(--ink);font-weight:600}
.roi-report .chart .grid{stroke:var(--line);stroke-width:1}
.roi-report .chart .zero{stroke:#94a3b8;stroke-width:1}
.roi-report .chart .bar{transform-box:fill-box;animation:roi-grow .7s cubic-bezier(.2,.8,.2,1) both}
.roi-report .chart .bar.p{fill:var(--blue);transform-origin:50%% 100%%}
.roi-report .chart .bar.n{fill:var(--orange);transform-origin:50%% 0}
.roi-report .chart .hit{fill:transparent}
.roi-report .chart .hit:hover,.roi-report .chart .hit:focus{fill:rgba(15,23,42,.05);outline:none}
.roi-report .tip{position:absolute;pointer-events:none;background:var(--ink);color:#fff;font-size:12px;
padding:8px 10px;border-radius:8px;white-space:nowrap;opacity:0;transition:opacity .12s;z-index:2;line-height:1.5}
.roi-report .tip b{font-weight:600}
.roi-report table{width:100%%;border-collapse:collapse;font-size:13px}
.roi-report th,.roi-report td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:right;font-variant-numeric:tabular-nums}
.roi-report th{color:var(--muted);font-weight:600;font-size:12px}
.roi-report th:first-child,.roi-report td:first-child{text-align:left}
.roi-report tr:last-child td{border-bottom:0}
.roi-report .scroll{overflow-x:auto}
.roi-report .warn{margin:0;padding:0;list-style:none}
.roi-report .warn li{padding:8px 0 8px 26px;position:relative;border-bottom:1px solid var(--line)}
.roi-report .warn li:last-child{border-bottom:0}
.roi-report .warn li:before{content:"!";position:absolute;left:0;top:9px;width:17px;height:17px;border-radius:50%%;
background:var(--orange);color:#fff;font-size:11px;font-weight:700;text-align:center;line-height:17px}
.roi-report details{margin-top:16px;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 18px}
.roi-report summary{cursor:pointer;font-weight:600}
.roi-report details .scroll{margin-top:10px}
.roi-report .foot{color:var(--muted);font-size:12px;margin-top:18px}
.roi-report .sign a{color:var(--muted);text-decoration:underline dotted}
@media print{.roi-report .sign{display:none}}
.roi-report .two{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}
.roi-report .two .panel{margin-top:16px}
@keyframes roi-in{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
@keyframes roi-grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}
@media (prefers-reduced-motion:reduce){.roi-report .card,.roi-report .chart .bar{animation:none}}
@media print{.roi-report{background:#fff;padding:0}.roi-report .card,.roi-report .chart .bar{animation:none}
.roi-report details{break-inside:avoid}.roi-report .tip{display:none}}
""" % {"blue": BLUE, "orange": ORANGE}

JS = """
(function(){var s=document.currentScript,r=s&&s.closest?s.closest('.roi-report'):null;
r=r||document.querySelector('.roi-report');if(!r)return;
var c=r.querySelector('.chart'),t=r.querySelector('.tip');if(!c||!t)return;
function show(e){var h=e.target;if(!h.getAttribute||!h.getAttribute('data-tip'))return;
t.innerHTML=h.getAttribute('data-tip');var b=c.getBoundingClientRect(),g=h.getBoundingClientRect();
var x=g.left-b.left+g.width/2-t.offsetWidth/2;x=Math.max(0,Math.min(x,b.width-t.offsetWidth));
t.style.left=x+'px';t.style.top='4px';t.style.opacity=1}
function hide(){t.style.opacity=0}
c.addEventListener('mouseover',show);c.addEventListener('focusin',show);
c.addEventListener('mouseout',hide);c.addEventListener('focusout',hide)})();
"""


def _num(x, lang, dec=0):
    s = "{:,.{d}f}".format(x, d=dec)
    if lang == "fr":
        s = s.replace(",", " ").replace(".", ",")
    return s


def _money(x, cur, lang):
    return "%s %s" % (_num(x, lang), escape(cur))


def _pct(x, lang, dec=2):
    s = ("%.*f" % (dec, x)).rstrip("0").rstrip(".") if dec else "%d" % round(x)
    if lang == "fr":
        s = s.replace(".", ",")
    return s + " %"


def _minus(fn):
    """Typographic minus sign instead of a hyphen."""
    return lambda *a, **k: fn(*a, **k).replace("-", chr(0x2212))


_num, _pct = _minus(_num), _minus(_pct)


def _irr(m, L, lang):
    if m["irr_pct"] is None:
        return L["irr_txt"][m["irr_status"]], ""
    note = L["unproven"] if m["irr_status"] == "unverified_unique" else ""
    return _pct(m["irr_pct"], lang), note


def _years(v, L, lang):
    return L["na"] if v is None else "%s %s" % (_num(v, lang, 1), L["years"])


def _payback(m, L, lang):
    """The lasting payback when the first one was later reversed."""
    return _years(m["sustained_payback_years"] if m["payback_reversed"] else m["payback_years"], L, lang)


def _card(key, label, value, hint, alt=False):
    return ('<div class="card%s"><div class="ic"><svg viewBox="0 0 24 24" aria-hidden="true">%s</svg></div>'
            '<div class="k">%s</div><div class="v">%s</div><div class="h">%s</div></div>'
            % (" alt" if alt else "", ICONS[key], escape(label), value, escape(hint)))


def _cards(m, L, lang, cur, alt=False, financing=None):
    irr_v, irr_note = _irr(m, L, lang)
    out = [_card("npv", L["npv"], _money(m["npv"], cur, lang), L["npv_h"], alt),
           _card("irr", L["irr"], escape(irr_v), irr_note or L["irr_h"], alt)]
    if m["payback_reversed"]:
        out.append(_card("pb", L["pb"], _years(m["sustained_payback_years"], L, lang), L["spb_h"], alt))
    else:
        out.append(_card("pb", L["pb"], _years(m["payback_years"], L, lang), L["pb_h"], alt))
    if m["roi_pct"] is not None:
        out.append(_card("roi", L["roi"], _pct(m["roi_pct"], lang, 0), L["roi_h"], alt))
    out.append(_card("peak", L["peak"], _money(m["peak_funding_need"], cur, lang),
                     L["peak_h"].format(y=m["low_point_year"]), alt))
    if financing:
        out.append(_card("dscr", L["dscr"], _num(financing["min_dscr"], lang, 2),
                         L["dscr_h"].format(y=financing["min_dscr_year"]), alt))
    return '<div class="cards">%s</div>' % "".join(out)


def _nice_ticks(lo, hi, n=4):
    span = (hi - lo) or 1.0
    raw = span / n
    mag = 10 ** len(str(int(raw))) / 10 if raw >= 1 else 1.0
    step = next(s * mag for s in (1, 2, 2.5, 5, 10) if s * mag >= raw)
    start = int(lo // step) * step
    ticks, v = [], start
    while v <= hi + step * 0.5:
        if v >= lo - step * 0.001:
            ticks.append(v)
        v += step
    return ticks


def _short(v, lang):
    a = abs(v)
    for div, suf in ((1e9, "Md" if lang == "fr" else "B"), (1e6, "M"), (1e3, "k")):
        if a >= div:
            s = ("%.1f" % (v / div)).rstrip("0").rstrip(".")
            return (s.replace(".", ",") if lang == "fr" else s) + " " + suf
    return _num(v, lang)


_short = _minus(_short)


def _chart(out, L, lang):
    cums, flows, cur = out["cumulative_cash_flows"], out["cash_flows"], out["currency"]
    n = len(cums)
    W, H, ml, mr, mt, mb = 760, 310, 58, 14, 40, 42
    lo, hi = min(0.0, min(cums)), max(0.0, max(cums))
    if lo == hi:
        hi = 1.0
    ticks = _nice_ticks(lo, hi)
    lo, hi = min(lo, ticks[0]), max(hi, ticks[-1])
    pw, ph = W - ml - mr, H - mt - mb
    y = lambda v: mt + ph * (hi - v) / (hi - lo)
    slot = pw / n
    bw = max(2.0, min(24.0, slot - 2.0))
    y0 = y(0)
    p = ['<svg viewBox="0 0 %d %d" role="img" aria-label="%s">' % (W, H, escape(L["chart"]))]
    for t in ticks:
        if t != 0:
            p.append('<line class="grid" x1="%d" x2="%d" y1="%.1f" y2="%.1f"/>' % (ml, W - mr, y(t), y(t)))
        p.append('<text x="%d" y="%.1f" text-anchor="end">%s</text>' % (ml - 8, y(t) + 4, _short(t, lang)))
    every = next(k for k in (1, 2, 5, 10, 20, 25, 50) if n / k <= 16)
    low_i = min(range(n), key=lambda i: cums[i])
    for i, c in enumerate(cums):
        cx = ml + slot * i + slot / 2
        x, top = cx - bw / 2, y(c)
        h = abs(top - y0)
        r = min(4.0, h, bw / 2)
        if h >= 0.5:
            if c >= 0:
                d = "M%.1f %.1fV%.1fQ%.1f %.1f %.1f %.1fH%.1fQ%.1f %.1f %.1f %.1fV%.1fZ" % (
                    x, y0, top + r, x, top, x + r, top, x + bw - r, x + bw, top, x + bw, top + r, y0)
            else:
                d = "M%.1f %.1fV%.1fQ%.1f %.1f %.1f %.1fH%.1fQ%.1f %.1f %.1f %.1fV%.1fZ" % (
                    x, y0, top - r, x, top, x + r, top, x + bw - r, x + bw, top, x + bw, top - r, y0)
            p.append('<path class="bar %s" style="animation-delay:%dms" d="%s"/>'
                     % ("p" if c >= 0 else "n", min(i * 25, 900), d))
        if i % every == 0 or i == n - 1:
            p.append('<text x="%.1f" y="%d" text-anchor="middle">%d</text>' % (cx, H - 8, i))
        if i in (low_i, n - 1) and (i == low_i or low_i != n - 1):
            ly = top - 6 if c >= 0 else top + 14
            anchor = "end" if cx > W - 70 else ("start" if cx < ml + 40 else "middle")
            lx = cx + bw / 2 if anchor == "end" else (cx - bw / 2 if anchor == "start" else cx)
            p.append('<text class="lab" x="%.1f" y="%.1f" text-anchor="%s">%s</text>'
                     % (lx, ly, anchor, _short(c, lang)))
    p.append('<line class="zero" x1="%d" x2="%d" y1="%.1f" y2="%.1f"/>' % (ml, W - mr, y0, y0))
    for i, c in enumerate(cums):
        tip = "<b>%s %d</b><br>%s : %s<br>%s : %s" % (
            L["year"], i, L["flow"], _money(flows[i], cur, lang), L["cum"], _money(c, cur, lang))
        p.append('<rect class="hit" tabindex="0" x="%.1f" y="%d" width="%.1f" height="%d" data-tip="%s">'
                 '<title>%s %d — %s %s</title></rect>'
                 % (ml + slot * i, mt, slot, ph, escape(tip, quote=True), L["year"], i, L["cum"],
                    _money(c, cur, lang)))
    p.append("</svg>")
    legend = ('<div class="legend"><span><i style="background:%s"></i>%s</span>'
              '<span><i style="background:%s"></i>%s</span></div>' % (BLUE, L["pos"], ORANGE, L["neg"]))
    return ('<div class="panel"><h2>%s</h2><p class="sub">%s</p>%s<div class="chart"><div class="tip"></div>%s</div></div>'
            % (L["chart"], L["chart_sub"].format(cur=escape(out["currency"])), legend, "".join(p)))


def _table(head, rows):
    h = "".join("<th>%s</th>" % c for c in head)
    b = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % c for c in r) for r in rows)
    return '<div class="scroll"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (h, b)


def _warning_text(code, L):
    w, prefix = L["w"], ""
    if code.startswith("equity_") and code not in w:
        prefix, code = w["equity_prefix"], code[len("equity_"):]
    key, _, var = code.partition(":")
    text = w.get(key)
    if text is None:
        return escape(prefix + code)
    return escape(prefix + text.format(v=L["fields"].get(var, var)))


def _inputs_rows(p, L, lang, cur):
    rows = []
    rate_fields = ("discount_rate", "equity_discount_rate", "revenue_growth", "cost_growth")
    for k in ("initial_investment", "subsidy", "horizon_years", "discount_rate", "equity_discount_rate",
              "annual_revenue", "revenue_growth", "annual_costs", "cost_growth", "residual_value",
              "cash_flows", "one_off", "financing"):
        v = p.get(k)
        if v is None or v == []:
            continue
        if p.get("cash_flows") is not None and k in ("annual_revenue", "revenue_growth", "annual_costs", "cost_growth"):
            continue
        if k in rate_fields:
            s = _pct(100.0 * v, lang)
        elif k == "horizon_years":
            s = str(v)
        elif k == "cash_flows":
            s = L["cf_given"].format(n=len(v))
        elif k == "one_off":
            s = "<br>".join("%s %d : %s%s" % (L["year"], i["year"], _money(i["amount"], cur, lang),
                                               " — " + escape(str(i["label"])) if i.get("label") else "")
                            for i in v)
        elif k == "financing":
            s = L["loan_txt"].format(a=_money(v["loan_amount"], cur, lang),
                                     r=_pct(100.0 * v["rate"], lang).replace(" %", ""), y=v["years"])
        else:
            s = _money(v, cur, lang)
        rows.append((escape(L["fields"][k]), s))
    return rows


PRODUCT_URL = "https://github.com/DMMF-AI-Skills/roi-calculator"
SIGNATURE = {"fr": "Généré avec DMMF ROI Calculator, skill gratuit pour Claude",
             "en": "Generated with DMMF ROI Calculator, a free Claude skill"}


def signature_html(lang):
    """Discreet credit line with a link to the product. Opt out with signature=False / --no-signature."""
    return '<span class="sign"><a href="%s" target="_blank" rel="noopener">%s</a></span>' % (
        PRODUCT_URL, SIGNATURE["en" if lang == "en" else "fr"])


def render(out, lang="fr", fragment=False, signature=True):
    """HTML report of a roi.run() result. fragment=True returns one <section>
    with scoped styles, to paste into an existing web page."""
    L, cur = T[lang], out["currency"]
    m, eq, fin = out["project"], out.get("equity"), out.get("financing")
    ok = m["npv"] > 0
    name = escape(out["name"])
    b = ['<div class="wrap">',
         '<div class="head"><div><h1>%s</h1><p class="sub">%d %s</p></div>'
         '<div class="badge%s"><i></i>%s</div></div>'
         % (name, out["horizon_years"], L["years"], "" if ok else " no", L["yes"] if ok else L["no"]),
         '<p class="verdict%s">%s</p>' % ("" if ok else " no", escape(
             (L["verdict_yes"] if ok else L["verdict_no"]).format(
                 r=_pct(m["discount_rate_pct"], lang).replace(" %", "")))),
         '<div class="group">%s <span>— %s</span></div>' % (L["project"], escape(L["project_sub"].format(
             r=_pct(m["discount_rate_pct"], lang).replace(" %", "")))),
         _cards(m, L, lang, cur)]
    if eq:
        b += ['<div class="group">%s <span>— %s</span></div>' % (L["equity"], escape(L["equity_sub"].format(
            r=_pct(eq["discount_rate_pct"], lang).replace(" %", "")))),
              _cards(eq, L, lang, cur, alt=True, financing=fin)]
    b.append(_chart(out, L, lang))

    cat = out.get("catalog") or {}
    if "investment" in cat:
        c = cat["investment"]
        rows = [(escape(l["name"]), _money(l["unit_price"], cur, lang), _num(l["quantity"], lang, 2).rstrip("0").rstrip(",."),
                 _money(l["total"], cur, lang), _pct(l["share_pct"], lang, 1)) for l in c["lines"]]
        rows.append(("<b>%s</b>" % L["total"], "", "", "<b>%s</b>" % _money(c["total"], cur, lang), ""))
        b.append('<div class="panel"><h2>%s</h2><p class="sub">&nbsp;</p>%s</div>' % (
            L["cat_inv"], _table([L["cat_name"], L["cat_price"], L["cat_qty"], L["total"], L["cat_share"]], rows)))
    if "sales" in cat:
        c = cat["sales"]
        rows = [(escape(l["name"]), _money(l["unit_price"], cur, lang), _money(l["unit_cost"], cur, lang),
                 _num(l["quantity"], lang, 2).rstrip("0").rstrip(",."), _money(l["revenue"], cur, lang),
                 _money(l["margin"], cur, lang), _pct(l["revenue_share_pct"], lang, 1)) for l in c["lines"]]
        rows.append(("<b>%s</b>" % L["total"], "", "", "", "<b>%s</b>" % _money(c["annual_revenue"], cur, lang),
                     "<b>%s</b>" % _money(c["annual_revenue"] - c["variable_costs"], cur, lang), ""))
        b.append('<div class="panel"><h2>%s</h2><p class="sub">%s</p>%s</div>' % (
            L["cat_sales"], escape(L["cat_fixed"].format(a=_money(c["fixed_costs"], cur, lang))),
            _table([L["cat_name"], L["cat_price"], L["cat_cost"], L["cat_qty_y"], L["cat_rev"], L["cat_margin"],
                    L["cat_share"]], rows)))

    side = []
    be = out.get("breakeven", {})
    rows = []
    if be.get("max_initial_investment_for_npv_zero") is not None:
        rows.append((L["maxinv"], _money(be["max_initial_investment_for_npv_zero"], cur, lang)))
    if "min_annual_revenue_for_npv_zero" in be:
        rows.append((L["minrev"], _money(be["min_annual_revenue_for_npv_zero"], cur, lang)))
    if "revenue_safety_margin_pct" in be:
        rows.append((L["margin"], _pct(be["revenue_safety_margin_pct"], lang, 1)))
    if rows:
        side.append('<div class="panel"><h2>%s</h2><p class="sub">%s</p>%s</div>'
                    % (L["thresholds"], L["th_h"], _table([L["indicator"], L["value"]], rows)))
    if out.get("scenarios"):
        rows = [(L["base"], _money(m["npv"], cur, lang), escape(_irr(m, L, lang)[0]),
                 _payback(m, L, lang))]
        for label, s in out["scenarios"].items():
            sm = s["project"]
            rows.append((escape(str(label)), _money(sm["npv"], cur, lang), escape(_irr(sm, L, lang)[0]),
                         _payback(sm, L, lang)))
        side.append('<div class="panel"><h2>%s</h2><p class="sub">&nbsp;</p>%s</div>'
                    % (L["scen"], _table(["", L["npv"], L["irr"], L["pb"]], rows)))
    if side:
        b.append('<div class="two">%s</div>' % "".join(side))
    sens = out.get("sensitivity")
    if sens and sens["ranked"]:
        d = _num(sens["delta_pct"], lang)
        rows = [(escape(L["fields"].get(r["variable"], r["variable"])), _money(r["low"]["npv"], cur, lang),
                 _money(r["high"]["npv"], cur, lang)) for r in sens["ranked"]]
        b.append('<div class="panel"><h2>%s</h2><p class="sub">%s</p>%s</div>' % (
            L["sens"], L["sens_sub"].format(d=d),
            _table([L["variable"], L["low"].format(d=d), L["high"].format(d=d)], rows)))
    if out["warnings"]:
        b.append('<div class="panel"><h2>%s</h2><ul class="warn">%s</ul></div>' % (
            L["warn"], "".join("<li>%s</li>" % _warning_text(w, L) for w in out["warnings"])))
    b.append('<details open><summary>%s</summary>%s</details>' % (
        L["inputs"], _table([L["variable"], L["value"]],
                            _inputs_rows(out["normalized_inputs"], L, lang, cur))))
    eqf = out.get("equity_cash_flows")
    head = [L["year"], L["flow"], L["cum"]] + ([L["eq_flow"]] if eqf else [])
    rows = [[str(i), _money(f, cur, lang), _money(out["cumulative_cash_flows"][i], cur, lang)]
            + ([_money(eqf[i], cur, lang)] if eqf else []) for i, f in enumerate(out["cash_flows"])]
    b.append('<details><summary>%s</summary>%s</details>' % (L["flows"], _table(head, rows)))
    if fin:
        rows = [(str(r["year"]), _money(r["payment"], cur, lang), _money(r["interest"], cur, lang),
                 _money(r["principal"], cur, lang), _money(r["balance"], cur, lang)) for r in fin["schedule"]]
        b.append('<details><summary>%s</summary>%s</details>' % (L["loan"], _table(
            [L["year"], L["payment"], L["interest"], L["principal"], L["balance"]], rows)))
    b.append('<p class="foot">%s<br>%s%s</p></div>' % (L["note"], L["engine"].format(
        v=escape(out["engine_version"]), s=escape(out["schema_version"])),
        ("<br>" + signature_html(lang)) if signature else ""))
    section = '<section class="roi-report" lang="%s"><style>%s</style>%s<script>%s</script></section>' % (
        L["lang"], CSS, "".join(b), JS)
    if fragment:
        return section
    return ('<!DOCTYPE html>\n<html lang="%s"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>%s</title><style>body{margin:0;background:#f8fafc}</style></head><body>%s</body></html>\n'
            % (L["lang"], name, section))
