import io
import json
import random
import os
import shutil
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout

ROOT = os.path.join(os.path.dirname(__file__), "..", "skills", "roi-calculator")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import roi  # noqa: E402


class TestCore(unittest.TestCase):
    def test_npv_textbook(self):
        # -1000 then 500 x 3 at 10 % -> 243.43
        self.assertAlmostEqual(roi.npv(0.10, [-1000, 500, 500, 500]), 243.426, places=2)

    def test_irr_textbook(self):
        self.assertAlmostEqual(roi.irr([-1000, 1100]), 0.10, places=6)
        self.assertAlmostEqual(roi.irr([-1000, 500, 500, 500]), 0.23375, places=4)

    def test_annuity_and_schedule(self):
        # 100 000 at 5 % over 10 years -> 12 950.46
        self.assertAlmostEqual(roi.annuity(100000, 0.05, 10), 12950.46, places=2)
        self.assertAlmostEqual(roi.annuity(1200, 0, 12), 100)
        rows = roi.loan_schedule(100000, 0.05, 10)
        self.assertEqual(rows[0]["interest"], 5000.0)
        self.assertEqual(rows[-1]["balance"], 0.0)
        self.assertAlmostEqual(sum(r["principal"] for r in rows), 100000, places=0)


class TestIrrStatus(unittest.TestCase):
    def status(self, flows):
        return roi.irr_analysis(flows)[1]

    def test_no_sign_change(self):
        self.assertEqual(self.status([-1000, -10, -10]), "none")

    def test_all_zero(self):
        out = roi.run({"initial_investment": 100, "subsidy": 100, "cash_flows": [0, 0]})
        self.assertEqual(out["project"]["irr_status"], "indeterminate")
        self.assertNotIn("irr_candidates_pct", out["project"])

    def test_conventional_outside_range(self):
        out = roi.run({"initial_investment": 1, "cash_flows": [50]})  # true IRR 4900 %
        self.assertEqual(out["project"]["irr_status"], "outside_range")
        self.assertIn("irr_outside_-99pct_1000pct", out["warnings"])

    def test_two_roots(self):
        # -100, +230, -132 : NPV = 0 at 10 % and at 20 %
        out = roi.run({"initial_investment": 100, "cash_flows": [230, -132]})
        self.assertIsNone(out["project"]["irr_pct"])
        self.assertEqual(out["project"]["irr_candidates_pct"], [10.0, 20.0])
        self.assertIn("multiple_irr_use_npv", out["warnings"])

    def test_double_root_found_but_flagged(self):
        # -100, +220, -121 = -(1 - 1.1/(1+r))^2 * 100 : tangent root at 10 %
        out = roi.run({"initial_investment": 100, "cash_flows": [220, -121]})
        self.assertEqual(out["project"]["irr_pct"], 10.0)
        self.assertEqual(out["project"]["irr_status"], "unverified_unique")
        self.assertIn("irr_uniqueness_not_proven_use_npv", out["warnings"])

    def test_two_very_close_roots(self):
        # roots at 10.00 % and 10.02 %, far closer than the scan grid
        a, b = 1.10, 1.1002
        flows = [-100, 100 * (a + b), -100 * a * b]
        roots = roi.irr_roots(flows)
        self.assertEqual([round(r, 4) for r in roots], [0.10, 0.1002])
        self.assertEqual(roi.irr_analysis(flows)[1], "multiple")

    def test_unique_irr_kept_despite_negative_year(self):
        # one negative year mid-life; cumulative flows change sign once (Norstrom)
        out = roi.run({"initial_investment": 1000, "cash_flows": [500, 500, -200, 500, 500]})
        self.assertEqual(out["project"]["irr_status"], "ok")
        self.assertIsNotNone(out["project"]["irr_pct"])


class TestPayback(unittest.TestCase):
    def test_simple(self):
        self.assertAlmostEqual(roi.payback([-1000, 400, 400, 400]), 2.5)
        self.assertIsNone(roi.payback([-1000, 100, 100]))
        self.assertAlmostEqual(roi.sustained_payback([-1000, 400, 400, 400]), 2.5)

    def test_reversed_and_never_kept(self):
        out = roi.run({"initial_investment": 100, "cash_flows": [120, -200]})
        m = out["project"]
        self.assertEqual(m["payback_years"], 0.83)
        self.assertIsNone(m["sustained_payback_years"])
        self.assertTrue(m["payback_reversed"])
        self.assertIn("payback_reversed", out["warnings"])
        self.assertEqual(m["total_net_gain"], -180)

    def test_reversed_then_recovered(self):
        m = roi.run({"initial_investment": 100, "cash_flows": [120, -60, 80]})["project"]
        self.assertEqual(m["payback_years"], 0.83)
        self.assertEqual(m["sustained_payback_years"], 2.5)
        self.assertTrue(m["payback_reversed"])


class TestProject(unittest.TestCase):
    BASE = {"initial_investment": 1000, "horizon_years": 3, "discount_rate": 0.10,
            "annual_revenue": 600, "annual_costs": 100}

    def test_basic(self):
        out = roi.run(self.BASE)
        m = out["project"]
        self.assertEqual(m["npv"], 243.43)
        self.assertEqual(m["roi_pct"], 50.0)
        self.assertEqual(m["payback_years"], 2.0)
        self.assertFalse(m["payback_reversed"])
        self.assertEqual(m["profitability_index"], 1.243)
        self.assertEqual(m["peak_funding_need"], 1000)
        self.assertEqual(m["additional_funding_after_year0"], 0)
        self.assertEqual(out["warnings"], [])

    def test_reproducibility_block(self):
        out = roi.run(self.BASE)
        self.assertEqual(out["engine_version"], roi.ENGINE_VERSION)
        self.assertEqual(out["schema_version"], roi.SCHEMA_VERSION)
        self.assertEqual(out["normalized_inputs"]["revenue_growth"], 0.0)
        self.assertIn("flow_timing", out["calculation_conventions"])
        # a result must be reproducible from its own normalized inputs
        again = roi.run({k: v for k, v in out["normalized_inputs"].items() if v is not None})
        self.assertEqual(again["project"], out["project"])

    def test_growth_residual_oneoff(self):
        p = dict(self.BASE, revenue_growth=0.10, residual_value=50,
                 one_off=[{"year": 2, "amount": -30}])
        self.assertEqual(roi.run(p)["cash_flows"], [-1000, 500, 530, 676])

    def test_breakeven_is_exact(self):
        be = roi.run(self.BASE)["breakeven"]
        self.assertEqual(be["max_initial_investment_for_npv_zero"], 1243.43)
        at_max = roi.run(dict(self.BASE, initial_investment=1243.43))["project"]["npv"]
        self.assertAlmostEqual(at_max, 0, places=1)
        at_min = roi.run(dict(self.BASE, annual_revenue=be["min_annual_revenue_for_npv_zero"]))
        self.assertAlmostEqual(at_min["project"]["npv"], 0, places=1)
        self.assertGreater(be["revenue_safety_margin_pct"], 0)

    def test_additional_funding(self):
        out = roi.run({"initial_investment": 100, "cash_flows": [-50, 300]})
        self.assertEqual(out["project"]["peak_funding_need"], 150)
        self.assertEqual(out["project"]["low_point_year"], 1)
        self.assertEqual(out["project"]["additional_funding_after_year0"], 50)
        self.assertIn("additional_funding_needed_after_year0", out["warnings"])

    def test_financing(self):
        p = dict(self.BASE, financing={"loan_amount": 600, "rate": 0.0, "years": 3})
        out = roi.run(p)
        self.assertEqual(out["equity_cash_flows"], [-400, 300, 300, 300])
        self.assertEqual(out["equity_cumulative_cash_flows"], [-400, -100, 200, 500])
        self.assertEqual(out["financing"]["total_interest"], 0)
        self.assertEqual(out["financing"]["min_dscr"], 2.5)
        self.assertEqual(len(out["financing"]["schedule"]), 3)
        self.assertIn("equity_discount_rate_defaulted_to_project_rate", out["warnings"])

    def test_equity_rate_is_distinct(self):
        fin = {"loan_amount": 600, "rate": 0.05, "years": 3}
        same = roi.run(dict(self.BASE, financing=fin))
        higher = roi.run(dict(self.BASE, financing=fin, equity_discount_rate=0.20))
        self.assertEqual(higher["project"]["npv"], same["project"]["npv"])
        self.assertLess(higher["equity"]["npv"], same["equity"]["npv"])
        self.assertEqual(higher["equity"]["discount_rate_pct"], 20.0)
        self.assertNotIn("equity_discount_rate_defaulted_to_project_rate", higher["warnings"])

    def test_dscr_below_one(self):
        p = dict(self.BASE, financing={"loan_amount": 900, "rate": 0.05, "years": 1})
        out = roi.run(p)
        self.assertLess(out["financing"]["min_dscr"], 1)
        self.assertIn("dscr_below_1", out["warnings"])

    def test_scenarios_and_sensitivity(self):
        p = dict(self.BASE, scenarios={"bas": {"annual_revenue": 400}},
                 sensitivity={"variables": ["annual_costs", "annual_revenue"], "delta": 0.1})
        out = roi.run(p)
        self.assertLess(out["scenarios"]["bas"]["project"]["npv"], 0)
        self.assertEqual(out["sensitivity"]["ranked"][0]["variable"], "annual_revenue")

    def test_sensitivity_skips(self):
        out = roi.run(dict(self.BASE, sensitivity={"variables": ["residual_value", "annual_revenue"]}))
        self.assertIn("sensitivity_skipped_zero_value:residual_value", out["warnings"])
        self.assertEqual(len(out["sensitivity"]["ranked"]), 1)
        out = roi.run({"initial_investment": 100, "cash_flows": [60, 60],
                       "sensitivity": {"variables": ["annual_revenue", "initial_investment"]}})
        self.assertIn("sensitivity_skipped_unused_variable:annual_revenue", out["warnings"])
        self.assertEqual([r["variable"] for r in out["sensitivity"]["ranked"]], ["initial_investment"])


class TestValidation(unittest.TestCase):
    BASE = TestProject.BASE

    def bad(self, project, fragment=None):
        with self.assertRaises(roi.InputError) as ctx:
            roi.run(project)
        if fragment:
            self.assertIn(fragment, str(ctx.exception))

    def test_required_and_unknown(self):
        self.bad({"horizon_years": 3}, "initial_investment")
        self.bad({"cash_flows": [400, 400]}, "cash_flows only covers years 1..n")
        self.bad(dict(self.BASE, typo_field=1), "Unknown")
        self.bad(dict(self.BASE, initial_investment=-5))
        self.bad([1, 2, 3])

    def test_non_finite_numbers(self):
        self.bad(dict(self.BASE, initial_investment=float("nan")), "finite")
        self.bad(dict(self.BASE, annual_revenue=float("inf")), "finite")
        self.bad(dict(self.BASE, initial_investment=True))
        self.bad(dict(self.BASE, annual_revenue="600"))

    def test_growth_bounds(self):
        self.bad(dict(self.BASE, revenue_growth=-2), "revenue_growth")
        self.bad(dict(self.BASE, cost_growth=-1), "cost_growth")

    def test_cash_flows_shape_and_clashes(self):
        self.bad({"initial_investment": 100, "cash_flows": 5}, "list")
        self.bad({"initial_investment": 100, "cash_flows": []}, "list")
        self.bad({"initial_investment": 100, "cash_flows": [1, "a"]}, "list")
        self.bad({"initial_investment": 100, "cash_flows": [60, 60], "annual_revenue": 999},
                 "annual_revenue")
        self.bad({"initial_investment": 100, "cash_flows": [60, 60], "horizon_years": 5},
                 "does not match")

    def test_financing_and_other_blocks(self):
        self.bad(dict(self.BASE, financing={"loan_amount": 100, "rate": 0.05}))
        self.bad(dict(self.BASE, financing={"loan_amount": 100, "rate": 0.05, "years": 9}))
        self.bad(dict(self.BASE, equity_discount_rate=0.1), "financing")
        self.bad(dict(self.BASE, one_off=[{"year": 9, "amount": 1}]))
        self.bad(dict(self.BASE, scenarios={"x": 3}))
        self.bad(dict(self.BASE, sensitivity={"variables": ["name"]}))
        self.bad(dict(self.BASE, subsidy=-1))

    def test_cli_rejects_nan_literal(self):
        path = os.path.join(os.path.dirname(__file__), "_nan.json")
        with open(path, "w") as f:
            f.write('{"initial_investment": NaN, "horizon_years": 3}')
        try:
            err = io.StringIO()
            with redirect_stderr(err), redirect_stdout(io.StringIO()):
                code = roi.main([path])
            self.assertEqual(code, 2)
            self.assertIn("NaN", err.getvalue())
        finally:
            os.remove(path)


class TestContract(unittest.TestCase):
    def test_schema_matches_engine(self):
        with open(os.path.join(ROOT, "schema.json"), encoding="utf-8") as f:
            schema = json.load(f)
        self.assertEqual(set(schema["properties"]) - {"scenarios", "sensitivity", "catalog"},
                         set(roi.DEFAULTS))
        self.assertEqual(schema["properties"]["sensitivity"]["properties"]["variables"]
                         ["items"]["enum"], roi.NUMERIC)
        self.assertIn(roi.SCHEMA_VERSION, schema["description"])

    def test_examples_run_in_both_languages(self):
        folder = os.path.join(ROOT, "examples")
        for name in sorted(n for n in os.listdir(folder) if n.endswith(".json")):
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                out = roi.run(json.load(f))
            for lang in ("fr", "en"):
                self.assertIn(out["name"], roi.to_markdown(out, lang))


class TestCatalog(unittest.TestCase):
    P = {"horizon_years": 3, "discount_rate": 0.10, "annual_costs": 40,
         "catalog": {"investment": [{"name": "Machine", "unit_price": 400, "quantity": 2},
                                    {"name": "Pose", "unit_price": 200, "quantity": 1}],
                     "sales": [{"name": "A", "unit_price": 10, "unit_cost": 1, "quantity": 50},
                               {"name": "B", "unit_price": 20, "unit_cost": 2, "quantity": 5}]}}

    def test_same_result_as_plain_fields(self):
        out = roi.run(self.P)
        plain = roi.run({"initial_investment": 1000, "horizon_years": 3, "discount_rate": 0.10,
                         "annual_revenue": 600, "annual_costs": 100})
        self.assertEqual(out["project"], plain["project"])
        self.assertEqual(out["cash_flows"], plain["cash_flows"])

    def test_summary(self):
        c = roi.run(self.P)["catalog"]
        self.assertEqual(c["investment"]["total"], 1000)
        self.assertEqual(c["investment"]["lines"][0]["share_pct"], 80.0)
        self.assertEqual(c["sales"]["annual_revenue"], 600)
        self.assertEqual(c["sales"]["variable_costs"], 60)
        self.assertEqual(c["sales"]["fixed_costs"], 40)
        self.assertEqual(c["sales"]["lines"][0]["margin"], 450)
        self.assertEqual(c["sales"]["lines"][1]["revenue_share_pct"], 16.67)

    def test_reproducible_from_normalized_inputs(self):
        out = roi.run(self.P)
        self.assertNotIn("catalog", out["normalized_inputs"])
        again = roi.run({k: v for k, v in out["normalized_inputs"].items() if v is not None})
        self.assertEqual(again["project"], out["project"])

    def test_scenarios_and_sensitivity_with_catalog(self):
        other = {"sales": [{"name": "A", "unit_price": 10, "unit_cost": 1, "quantity": 20}],
                 "investment": self.P["catalog"]["investment"]}
        out = roi.run(dict(self.P, scenarios={"bas": {"annual_revenue": 400}, "autre": {"catalog": other}},
                           sensitivity={"variables": ["annual_revenue", "initial_investment"]}))
        self.assertLess(out["scenarios"]["bas"]["project"]["npv"], out["project"]["npv"])
        self.assertLess(out["scenarios"]["autre"]["project"]["npv"], 0)
        self.assertEqual(len(out["sensitivity"]["ranked"]), 2)

    def test_clashes_and_bad_lines(self):
        def bad(extra=None, **cat):
            p = dict(self.P, **(extra or {}))
            if cat:
                p["catalog"] = dict(self.P["catalog"], **cat)
            with self.assertRaises(roi.InputError):
                roi.run(p)
        bad({"initial_investment": 5})
        bad({"annual_revenue": 5})
        bad({"cash_flows": [1, 2, 3]})
        bad({"catalog": {}})
        bad({"catalog": {"other": []}})
        bad(sales=[])
        bad(sales=[{"name": "", "unit_price": 1, "quantity": 1}])
        bad(sales=[{"name": "A", "unit_price": -1, "quantity": 1}])
        bad(sales=[{"name": "A", "unit_price": 1}])
        bad(sales=[{"name": "A", "unit_price": 1, "quantity": float("nan")}])
        bad(investment=[{"name": "A", "unit_price": 1, "quantity": 1, "unit_cost": 1}])
        bad(investment=[{"name": "A", "unit_price": 0, "quantity": 1}])


class TestInteractivePage(unittest.TestCase):
    def setUp(self):
        import roi_sim
        self.sim = roi_sim
        with open(os.path.join(ROOT, "examples", "projet_catalogue.json"), encoding="utf-8") as f:
            self.project = json.load(f)

    def test_page_fragment_and_escaping(self):
        for lang in ("fr", "en"):
            self.assertTrue(self.sim.render(self.project, lang).startswith("<!DOCTYPE html>"))
            frag = self.sim.render(self.project, lang, fragment=True)
            self.assertTrue(frag.startswith('<section class="roi-report sim"'))
            self.assertNotIn("http", frag.replace("http://www.w3.org", "").replace("https://github.com/DMMF-AI-Skills/roi-calculator", ""))
        evil = dict(self.project, name="</script><script>alert(1)</script>")
        evil["catalog"] = {"investment": [{"name": "<img src=x onerror=1>", "unit_price": 5, "quantity": 1}]}
        evil["annual_revenue"] = 10
        page = self.sim.render(evil, "fr")
        self.assertNotIn("<script>alert", page)
        self.assertNotIn("<img src=x", page)

    def test_project_without_catalog_and_unsupported(self):
        project, ignored = self.sim.prepare({"name": "X", "initial_investment": 1000, "horizon_years": 3,
                                             "annual_revenue": 600, "annual_costs": 100,
                                             "financing": {"loan_amount": 500, "rate": 0.05, "years": 3}})
        self.assertEqual(project["investment"][0]["unit_price"], 1000)
        self.assertEqual(project["sales"][0]["unit_price"], 600)
        self.assertEqual(project["annual_costs"], 100)
        self.assertEqual(ignored, ["financing"])
        with self.assertRaises(roi.InputError):
            self.sim.prepare({"initial_investment": 100, "cash_flows": [60, 60]})

    @unittest.skipUnless(shutil.which("node"), "Node.js not available")
    def test_browser_engine_matches_python_engine(self):
        cases = [self.project,
                 TestCatalog.P,
                 {"name": "perte", "initial_investment": 5000, "horizon_years": 4, "annual_revenue": 900,
                  "annual_costs": 200, "discount_rate": 0.07, "residual_value": 300, "subsidy": 250},
                 {"name": "long", "initial_investment": 250000, "horizon_years": 25, "annual_revenue": 38000,
                  "annual_costs": 6000, "revenue_growth": -0.005, "cost_growth": 0.02, "discount_rate": 0.06,
                  "residual_value": 15000, "subsidy": 20000}]
        rnd = random.Random(2026)  # seeded: 60 random projects, same ones on every run
        for i in range(60):
            cases.append({"name": f"rnd{i}", "initial_investment": round(rnd.uniform(1e3, 5e5), 2),
                          "horizon_years": rnd.randint(1, 30), "annual_revenue": round(rnd.uniform(0, 1.5e5), 2),
                          "annual_costs": round(rnd.uniform(0, 5e4), 2),
                          "revenue_growth": round(rnd.uniform(-0.05, 0.08), 4),
                          "cost_growth": round(rnd.uniform(-0.02, 0.05), 4),
                          "discount_rate": round(rnd.uniform(0, 0.15), 4),
                          "residual_value": round(rnd.choice([0, rnd.uniform(0, 5e4)]), 2),
                          "subsidy": round(rnd.choice([0, rnd.uniform(0, 5e4)]), 2)})
        script = self.sim.ENGINE_JS + (
            "var c=JSON.parse(require('fs').readFileSync(0,'utf8'));"
            "console.log(JSON.stringify(c.map(roiCompute)));")
        prepared = [self.sim.prepare(c)[0] for c in cases]
        res = subprocess.run(["node", "-e", script], input=json.dumps(prepared), capture_output=True,
                             text=True, check=True)
        for case, js in zip(cases, json.loads(res.stdout)):
            py = roi.run({k: v for k, v in case.items() if k not in ("scenarios", "sensitivity")})
            m, be = py["project"], py["breakeven"]
            for got, want in ((js["npv"], m["npv"]), (js["roi_pct"], m["roi_pct"]),
                              (js["peak"], m["peak_funding_need"]), (js["total"], m["total_net_gain"]),
                              (js["min_revenue"], be["min_annual_revenue_for_npv_zero"])):
                self.assertAlmostEqual(got, want, delta=0.006)
            if js["irr_status"] == "irregular":
                # reduced engine: no IRR on unconventional flows, the full report decides
                self.assertIsNone(js["irr_pct"])
                self.assertIn(m["irr_status"], ("unverified_unique", "multiple", "not_found_in_range"))
            else:
                self.assertEqual(js["irr_status"], m["irr_status"])
                if m["irr_pct"] is None:
                    self.assertIsNone(js["irr_pct"])
                else:
                    self.assertAlmostEqual(js["irr_pct"], m["irr_pct"], delta=0.006)
            for got, want in ((js["payback"], m["payback_years"]),
                              (js["sustained"], m["sustained_payback_years"]),
                              (js["max_investment"], be["max_initial_investment_for_npv_zero"])):
                if want is None:
                    self.assertIsNone(got)
                else:
                    self.assertAlmostEqual(got, want, delta=0.006)
            self.assertEqual(js["reversed"], m["payback_reversed"])
            self.assertEqual(js["low_year"], m["low_point_year"])
            for a, b in zip(js["flows"], py["cash_flows"]):
                self.assertAlmostEqual(a, b, delta=0.006)


class TestHtml(unittest.TestCase):
    def setUp(self):
        import roi_html
        self.html = roi_html
        with open(os.path.join(ROOT, "examples", "projet_complet.json"), encoding="utf-8") as f:
            self.out = roi.run(json.load(f))

    def test_page_and_fragment(self):
        for lang in ("fr", "en"):
            page = self.html.render(self.out, lang)
            self.assertTrue(page.startswith("<!DOCTYPE html>"))
            self.assertIn('lang="%s"' % lang, page)
            frag = self.html.render(self.out, lang, fragment=True)
            self.assertTrue(frag.startswith('<section class="roi-report"'))
            self.assertTrue(frag.endswith("</section>"))
            self.assertNotIn("<html", frag)
        # no external asset: the credit link is the only URL, and it disappears with signature=False
        self.assertNotIn("http", self.html.render(self.out, "fr", fragment=True).replace(
            "http://www.w3.org", "").replace(self.html.PRODUCT_URL, ""))
        self.assertNotIn("http", self.html.render(self.out, "fr", fragment=True, signature=False).replace(
            "http://www.w3.org", ""))

    def test_figures_come_from_the_result(self):
        page = self.html.render(self.out, "en")
        self.assertIn("{:,.0f}".format(self.out["project"]["npv"]), page)
        self.assertIn(self.out["engine_version"], page)
        self.assertEqual(page.count('class="hit"'), len(self.out["cash_flows"]))

    def test_user_text_is_escaped(self):
        out = roi.run({"name": "<script>alert(1)</script>", "currency": "<u>", "initial_investment": 100,
                       "cash_flows": [120, -200, 30], "one_off": [{"year": 1, "amount": -1, "label": "<b>x</b>"}],
                       "scenarios": {"<img src=x>": {"subsidy": 10}}})
        page = self.html.render(out, "fr")
        for raw in ("<script>alert", "<u>", "<b>x</b>", "<img src=x>"):
            self.assertNotIn(raw, page)
        self.assertIn("non atteint", page)       # reversed payback: lasting value shown

    def test_every_warning_has_a_message(self):
        for lang in ("fr", "en"):
            w = self.html.T[lang]["w"]
            for code in roi.IRR_WARNINGS.values():
                self.assertIn(code, w)
            self.assertEqual(set(self.html.T[lang]["fields"]), set(roi.DEFAULTS) - {"name", "currency"})

    def test_cli_writes_file(self):
        target = os.path.join(os.path.dirname(__file__), "_report.html")
        try:
            with redirect_stdout(io.StringIO()):
                code = roi.main([os.path.join(ROOT, "examples", "projet_simple.json"),
                                 "--html", target, "--html-fragment", "--lang", "en"])
            self.assertEqual(code, 0)
            with open(target, encoding="utf-8") as f:
                self.assertIn("roi-report", f.read())
        finally:
            if os.path.exists(target):
                os.remove(target)


if __name__ == "__main__":
    unittest.main()


class TestBehaviourCases(unittest.TestCase):
    """The conversational rubric must stay well-formed and its golden values tied to the engine."""
    PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "behaviour", "cases.json")

    @classmethod
    def setUpClass(cls):
        with open(cls.PATH, encoding="utf8") as f:
            cls.cases = json.load(f)["cases"]

    def test_shape(self):
        ids = [c["id"] for c in self.cases]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(ids), 30)
        for c in self.cases:
            self.assertIn(c["lang"], ("fr", "en"))
            self.assertTrue(c["prompt"].strip() and isinstance(c["expect"], dict) and c["expect"])
        cats = {c["category"] for c in self.cases}
        for need in ("trigger", "no-trigger", "extraction", "missing-info", "integrity", "fallback"):
            self.assertIn(need, cats)

    def test_golden_values_match_engine(self):
        checked = 0
        for c in self.cases:
            if "engine_input" not in c:
                continue
            m = roi.run(dict(c["engine_input"]))["project"]
            g = c["golden"]
            self.assertAlmostEqual(m["npv"], g["npv"], delta=0.006, msg=c["id"])
            self.assertEqual(m["irr_status"], g["irr_status"], c["id"])
            if g["payback_years"] is None:
                self.assertIsNone(m["payback_years"], c["id"])
            else:
                self.assertAlmostEqual(m["payback_years"], g["payback_years"], delta=0.001, msg=c["id"])
            checked += 1
        self.assertGreaterEqual(checked, 20)


class TestSignature(unittest.TestCase):
    """Credit line: on by default, removable, never printed, never in the figures."""

    def setUp(self):
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        import roi_html, roi_sim
        self.html, self.sim = roi_html, roi_sim
        self.p = {"name": "t", "initial_investment": 1000, "annual_revenue": 400, "horizon_years": 5}
        self.out = roi.run(dict(self.p))

    def test_default_and_opt_out(self):
        for lang in ("fr", "en"):
            on = self.html.render(self.out, lang)
            self.assertIn(self.html.PRODUCT_URL, on)
            self.assertNotIn(self.html.PRODUCT_URL, self.html.render(self.out, lang, signature=False))
            self.assertIn(self.html.PRODUCT_URL, self.sim.render(self.p, lang))
            self.assertNotIn(self.html.PRODUCT_URL, self.sim.render(self.p, lang, signature=False))

    def test_cli_flag(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "p.json")
            json.dump(self.p, open(src, "w"))
            for flag, expected in (([], True), (["--no-signature"], False)):
                dst = os.path.join(d, "r.html")
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(roi.main([src, "--html", dst] + flag), 0)
                self.assertEqual(self.html.PRODUCT_URL in open(dst, encoding="utf8").read(), expected)
