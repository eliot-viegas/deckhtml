"""Negative regression fixtures for the browser validator, each paired with a healthy case.

Requires Playwright + Chromium. When unavailable the tests are SKIPPED (reported as BLOCKED by
scripts/qa_all.py), never counted as passing.
Run: python -m unittest tests.test_qa_regressions -v
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from deckhtml.compiler import compile_spec  # noqa: E402
from deckhtml.util import SpecError  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
    HAVE_PW = True
except ImportError:  # pragma: no cover
    HAVE_PW = False

BASE = {
    "schemaVersion": "1.0", "meta": {"title": "Régression", "language": "fr"}, "theme": {"colors": "#E10A1E, noir, #F7F7F5"},
    "sources": [{"id": "s", "label": "Fixture", "kind": "illustrative"}],
    "slides": [
        {"id": "a", "layout": "content", "title": "Base saine", "notes": "n", "dataStatus": "illustrative", "sourceIds": ["s"],
         "blocks": [{"component": "kpis", "data": {"items": [{"value": 42, "unit": "%", "label": "valeur test"}]}},
                    {"component": "bars", "data": {"labels": ["A", "B"], "values": [3, 5]}}]},
        {"id": "b", "layout": "content", "title": "Seconde slide", "notes": "n",
         "blocks": [{"component": "text", "data": {"bullets": ["Un point", "Un autre point"]}}]}]}
GEOMETRY = (ROOT / "deckhtml" / "qa" / "geometry.js").read_text(encoding="utf-8")

# defect name -> (snippet injected in slide 1 body, substring expected in geometry failures)
GEOM_CASES = {
    "text outside slide": ('<p style="position:absolute;left:1500px;top:20px;font-size:24px;white-space:nowrap">Texte qui sort du cadre</p>', "outside"),
    "HTML collision": ('<div style="position:absolute;left:0;top:0"><p style="position:absolute;font-size:24px">Collision AAA</p><p style="position:absolute;font-size:24px">Collision BBB</p></div>', "Text collision"),
    "SVG collision": ('<svg viewBox="0 0 400 100" style="position:absolute;left:0;top:0;width:400px;height:100px"><text x="10" y="40" font-size="24">Label A</text><text x="10" y="40" font-size="24">Label B</text></svg>', "SVG label collision"),
    "mixed collision": ('<svg viewBox="0 0 400 100" style="position:absolute;left:0;top:0;width:400px;height:100px"><text x="10" y="40" font-size="24">Libellé SVG</text></svg><p style="position:absolute;left:10px;top:22px;font-size:24px">Libellé HTML</p>', "Mixed text collision"),
    "masked text": ('<p style="position:absolute;left:0;top:0;font-size:24px">Texte caché</p><div style="position:absolute;left:0;top:0;width:300px;height:60px;background:#123"></div>', "masked"),
    "low contrast": ('<p style="position:absolute;left:0;top:0;font-size:20px;color:#c9c9c9">Texte pâle illisible</p>', "Contrast"),
    "text below 14px": ('<p style="position:absolute;left:0;top:0;font-size:11px">Minuscule</p>', "below 14px"),
    "clipped container": ('<div style="position:absolute;left:0;top:0;height:20px;width:300px;overflow:hidden"><p style="font-size:24px">Ligne 1</p><p style="font-size:24px">Ligne 2</p></div>', "clipping"),
}
HEALTHY = '<p style="position:absolute;left:0;top:0;font-size:24px">Texte sain lisible</p>'


def build(spec=None) -> str:
    html, _ = compile_spec(json.loads(json.dumps(spec or BASE)))
    return html


@unittest.skipUnless(HAVE_PW, "Playwright not installed: regression suite BLOCKED")
class TestGeometryRegressions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()
        cls.page = cls.browser.new_page(viewport={"width": 1600, "height": 900}, reduced_motion="reduce")
        cls.page.set_content(build())
        cls.page.wait_for_function("!!window.DeckHTML")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def probe(self, snippet: str) -> dict:
        self.page.evaluate("()=>{DeckHTML.show(1);DeckHTML.finish()}")  # text-only slide, free lower area
        self.page.evaluate("(h)=>{const b=document.querySelector('.slide.active .s-body');b.querySelector('.qa-fixture')?.remove();"
                           "const d=document.createElement('div');d.className='qa-fixture';d.style.cssText='position:absolute;left:0;top:300px;width:1px;height:1px';"
                           "d.innerHTML=h;b.appendChild(d)}", snippet)
        return self.page.evaluate(GEOMETRY)

    def test_healthy_baseline_has_no_failure(self):
        r = self.probe(HEALTHY)
        self.assertEqual(r["bad"], [], r["bad"])

    def test_each_defect_is_detected(self):
        for name, (snippet, term) in GEOM_CASES.items():
            with self.subTest(defect=name):
                r = self.probe(snippet)
                self.assertTrue(any(term.lower() in x.lower() for x in r["bad"]), f"{name}: {r['bad']}")

    def test_intentional_overlap_annotation_is_respected(self):
        snippet = GEOM_CASES["HTML collision"][0].replace("<div ", '<div data-overlap-reason="décor volontaire" ', 1)
        self.assertEqual(self.probe(snippet)["bad"], [])


@unittest.skipUnless(HAVE_PW, "Playwright not installed: regression suite BLOCKED")
class TestValidatorRegressions(unittest.TestCase):
    """Whole-file defects checked through the CLI validator (quick mode)."""

    def check(self, html: str, name: str) -> dict:
        from deckhtml.qa.validate import run
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "deck.html"
            f.write_text(html, encoding="utf-8")
            run(f, Path(d) / "qa", quick=True, screenshots=False)
            rep = json.loads((Path(d) / "qa" / "report.json").read_text(encoding="utf-8"))
        return {c["check"]: c["status"] for c in rep["checks"]}

    def assertCheck(self, res: dict, prefix: str, status: str):
        hits = [v for k, v in res.items() if k.startswith(prefix)]
        self.assertTrue(hits, f"no check named {prefix!r}: {list(res)}")
        self.assertIn(status, hits, f"{prefix}: {hits}")

    def test_healthy_deck_passes(self):
        res = self.check(build(), "healthy")
        self.assertNotIn("FAIL", res.values(), {k: v for k, v in res.items() if v == "FAIL"})

    def test_network_dependency_detected(self):
        html = build().replace("</main>", '<img src="https://example.com/pixel.png" alt="x"></main>')
        res = self.check(html, "network")
        self.assertCheck(res, "Static: no external render dependency", "FAIL")

    def test_duplicate_id_detected(self):
        html = build().replace('<aside class="speaker-notes">', '<span id="a"></span><aside class="speaker-notes">', 1)
        self.assertCheck(self.check(html, "dup"), "Unique HTML/SVG ids", "FAIL")

    def test_wrong_final_counter_detected(self):
        html = build().replace('data-final="42"', 'data-final="41"', 1)
        self.assertIn('data-final="41"', html)
        self.assertCheck(self.check(html, "counter"), "Counters display their declared value", "FAIL")

    def test_incomplete_print_detected(self):
        html = build().replace("</style>", "@media print{#b{display:none!important}}</style>", 1)
        self.assertCheck(self.check(html, "print"), "Print stylesheet shows every slide", "FAIL")

    def test_missing_image_detected(self):
        html = build().replace("</main>", '<img src="data:image/png;base64,AAAA" alt="cassée"></main>')
        self.assertCheck(self.check(html, "img"), "Images decoded", "FAIL")

    def test_inline_handler_detected(self):
        html = build().replace("<main ", '<main onclick="alert(1)" ', 1)
        self.assertCheck(self.check(html, "handler"), "Static: no inline event handlers", "FAIL")


@unittest.skipUnless(HAVE_PW, "Playwright not installed: Studio test BLOCKED")
class TestStudio(unittest.TestCase):
    """deckhtml-studio.html: repairs an AI-written fragment and flags its real defect, in Chromium."""

    def test_fragment_is_repaired_and_checked(self):
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            pg = b.new_page(viewport={"width": 1400, "height": 900})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto((ROOT / "deckhtml-studio.html").resolve().as_uri())
            pg.evaluate("(t)=>DeckStudio.run(t)", (ROOT / "tests" / "fixtures" / "ai_fragment.html").read_text(encoding="utf-8"))
            pg.wait_for_function("DeckStudio.results.length===2", timeout=10000)
            bad = pg.evaluate("DeckStudio.results.map(r=>r.bad.length)")
            html = pg.evaluate("DeckStudio.html")
            pg.evaluate("(t)=>DeckStudio.run(t)", build())
            pg.wait_for_function("DeckStudio.results.length===2", timeout=10000)
            healthy = pg.evaluate("DeckStudio.results.map(r=>r.bad.length)")
            b.close()
        self.assertEqual(errs, [])
        self.assertEqual(bad[0], 0)
        self.assertGreater(bad[1], 0)  # the deliberately out-of-frame text
        self.assertEqual(healthy, [0, 0])
        self.assertIn("window.DeckHTML", html)
        self.assertNotIn("<script>alert", html)
        self.assertNotIn("example.com", html)
        self.assertNotIn("%%DH_", html)


@unittest.skipUnless(HAVE_PW, "Playwright not installed: edge-case test BLOCKED")
class TestEngineEdgeCases(unittest.TestCase):
    """Combinations that produced contrast/overflow defects in real AI tests (Gemini, 3.1.0-rc1)."""

    def test_edge_cases_are_clean(self):
        spec = json.loads((ROOT / "tests" / "fixtures" / "edge_cases.json").read_text(encoding="utf-8"))
        html, _ = compile_spec(spec)
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            pg = b.new_page(viewport={"width": 1600, "height": 900}, reduced_motion="reduce")
            pg.set_content(html)
            pg.wait_for_function("!!window.DeckHTML")
            bad = {}
            for i in range(pg.evaluate("DeckHTML.count")):
                pg.evaluate("(i)=>{DeckHTML.show(i);DeckHTML.finish()}", i)
                r = pg.evaluate(GEOMETRY)
                if r["bad"]:
                    bad[i] = r["bad"]
            b.close()
        self.assertEqual(bad, {})


class TestSpecLevelRegressions(unittest.TestCase):
    """Defects that must be stopped before any HTML exists."""

    def test_missing_data_rejected(self):
        spec = json.loads(json.dumps(BASE))
        del spec["slides"][0]["blocks"][1]["data"]["values"]
        with self.assertRaises(SpecError):
            compile_spec(spec)

    def test_hostile_payload_rejected(self):
        spec = json.loads(json.dumps(BASE))
        spec["slides"][1]["blocks"][0]["data"]["bullets"] = ['<script>fetch("https://evil")</script>']
        with self.assertRaises(SpecError) as cm:
            compile_spec(spec)
        self.assertTrue(any(i.type == "security" for i in cm.exception.issues))


if __name__ == "__main__":
    unittest.main()
