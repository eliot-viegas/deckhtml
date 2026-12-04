"""Negative regression fixtures for the browser validator, each paired with a healthy case.

Requires Playwright + Chromium. When unavailable the tests are SKIPPED (reported as BLOCKED by
scripts/qa_all.py), never counted as passing.
Run: python -m unittest tests.test_qa_regressions -v
"""
from __future__ import annotations

import json
import re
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
    "label crossing a shape edge": ('<svg viewBox="0 0 400 200" style="position:absolute;left:0;top:0;width:400px;height:200px"><rect x="0" y="0" width="300" height="60" fill="#333"/><text x="10" y="100" font-size="80" fill="#333">200</text></svg>', "crosses a shape edge"),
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
                           "b.querySelectorAll('.blk.fill').forEach(x=>x.classList.remove('fill','dense'));"  # keep the lower area free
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

    def test_label_on_its_own_backdrop_is_not_a_defect(self):
        # pill over a lane edge, badge over a card corner: the label sits wholly on a shape painted above
        snippet = ('<svg viewBox="0 0 400 200" style="position:absolute;left:0;top:0;width:400px;height:200px"><rect x="0" y="0" width="400" height="60" fill="#eee"/>'
                   '<rect x="20" y="40" width="90" height="40" fill="#fff"/><text x="30" y="68" font-size="22" fill="#111">yes</text></svg>')
        self.assertEqual(self.probe(snippet)["bad"], [])

    def test_tight_big_number_and_label_are_not_a_collision(self):
        # glyph cells overlap (line-height 1.04) but the letters do not: false positive in 3.1.0
        snippet = ('<div class="insight" style="position:absolute;left:0;top:0;width:600px"><div><div class="v" style="--iv:100px">84,2 %</div>'
                   '<div class="l">Score F1</div></div></div>')
        self.assertEqual(self.probe(snippet)["bad"], [])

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
            pg.goto((ROOT / "deckhtml-studio.html").resolve().as_uri() + "?lang=fr")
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


TRIALS = ROOT / "docs" / "ai-tests"


def studio_run(pg, text: str) -> None:
    pg.evaluate("(t)=>DeckStudio.run(t)", text)
    pg.wait_for_function("!DeckStudio.busy", timeout=30000)


@unittest.skipUnless(HAVE_PW, "Playwright not installed: AI-trial regression BLOCKED")
class TestAiTrials(unittest.TestCase):
    """The first outputs of real or simulated AI tests are kept verbatim in docs/ai-tests/ and replayed here."""

    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def studio(self):
        pg = self.browser.new_page(viewport={"width": 1400, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto((ROOT / "deckhtml-studio.html").resolve().as_uri() + "?lang=fr")
        return pg, errs

    def test_raw_markdown_answer_is_assembled_and_composition_is_reported(self):
        pg, errs = self.studio()
        studio_run(pg, (TRIALS / "2026-12-03-chatgpt-gratuit-SIMULATION" / "chatgpt-gratuit-test1b-brut.txt").read_text(encoding="utf-8"))
        n = pg.evaluate("DeckStudio.results.length")
        fix = pg.evaluate("DeckStudio.fixText")
        rows = pg.evaluate("[...document.querySelectorAll('#slides li')].map(l=>l.className)")
        pg.close()
        self.assertEqual(errs, [])
        self.assertEqual(n, 8)
        self.assertIn("Diapositive 2", fix)
        self.assertIn("viewBox", fix)          # small SVG labels come with the sizing advice
        self.assertIn("wa", rows)               # composition warnings are visible, not only defects

    def test_step_one_builds_the_message_and_ships_the_skill(self):
        pg, errs = self.studio()
        pg.fill("#q-topic", "le vélo en ville")
        pg.fill("#q-colors", "bleu canard et corail")
        msg = pg.input_value("#prompt")
        size = pg.evaluate("document.documentElement.outerHTML.length")
        pg.close()
        self.assertEqual(errs, [])
        self.assertIn("Sujet : le vélo en ville. Couleurs : bleu canard et corail.", msg)
        html = (ROOT / "deckhtml-studio.html").read_text(encoding="utf-8")
        self.assertIn(json.dumps((ROOT / "SKILL.md").read_text(encoding="utf-8")[:200], ensure_ascii=False)[1:-1].replace("</", "<\\/"), html)
        self.assertGreater(size, 300000)  # SKILL.md and deckhtml.py are embedded: one file is enough

    def test_logo_colours_are_read_exactly(self):
        # brand colours guessed from memory were wrong in a Gemini test: the Studio reads them from the logo instead
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="300" height="120"><rect width="300" height="120" fill="#fff"/>'
               '<circle cx="60" cy="60" r="50" fill="#0B6E4F"/><rect x="130" y="30" width="150" height="60" fill="#E9B44C"/></svg>')
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "logo.svg"
            f.write_text(svg, encoding="utf-8")
            pg, errs = self.studio()
            pg.set_input_files("#logo-file", str(f))
            pg.wait_for_function("document.getElementById('q-colors').value.includes('#')", timeout=5000)
            colours, msg = pg.input_value("#q-colors"), pg.input_value("#prompt")
            pg.close()
        self.assertEqual(errs, [])
        self.assertEqual(sorted(colours.split(", ")), ["#0B6E4F", "#E9B44C"])
        self.assertIn("codes exacts", msg)

    def test_studio_language_selector(self):
        # the Studio follows the browser language, can be switched, and translates results and the correction message
        pg = self.browser.new_page(locale="de-DE")
        pg.goto((ROOT / "deckhtml-studio.html").resolve().as_uri())
        self.assertEqual(pg.evaluate("DeckStudio.lang"), "de")
        self.assertIn("Thema:", pg.input_value("#prompt"))
        studio_run(pg, (TRIALS / "2026-12-03-chatgpt-gratuit-SIMULATION" / "chatgpt-gratuit-test1b-brut.txt").read_text(encoding="utf-8"))
        self.assertIn("Folie 2", pg.evaluate("DeckStudio.fixText"))
        pg.select_option("#ui-lang", "es")
        self.assertIn("Diapositiva 2", pg.evaluate("DeckStudio.fixText"))
        self.assertEqual(pg.get_attribute("html", "lang"), "es")
        langs = pg.evaluate("[...document.querySelectorAll('#ui-lang option')].map(o=>o.value)")
        pg.close()
        self.assertEqual(langs, ["fr", "en", "es", "de", "it", "pt"])

    def test_colours_can_be_removed(self):
        pg, errs = self.studio()
        pg.fill("#q-colors", "#111111, #222222 et #333333")
        self.assertEqual(pg.locator("#swatches button").count(), 3)
        pg.click('#swatches button[data-hex="#222222"]')
        self.assertEqual(pg.input_value("#q-colors"), "#111111 et #333333")
        pg.click('#swatches button[data-hex="#111111"]')
        pg.click('#swatches button[data-hex="#333333"]')
        self.assertEqual(pg.input_value("#q-colors"), "")
        self.assertIn("Couleurs : au choix", pg.input_value("#prompt"))
        pg.close()
        self.assertEqual(errs, [])

    def test_transitions_checkbox_and_kept_on_repair(self):
        pg, errs = self.studio()
        pg.check("#q-trans")
        self.assertIn("transitions animées", pg.input_value("#prompt"))
        studio_run(pg, '<body class="g-product" data-transition="zoom"><section class="slide"><h2>A</h2><aside class="speaker-notes">n</aside></section></body>')
        html = pg.evaluate("DeckStudio.html")
        pg.close()
        self.assertEqual(errs, [])
        self.assertIn('data-transition="zoom"', html)

    def test_drag_and_drop_from_downloads(self):
        # Safari: a file dropped next to the zone used to replace the Studio; links and web archives gave no message
        drop = """([sel, name, content, uri]) => { const dt = new DataTransfer();
          if (name) dt.items.add(new File([content], name)); if (uri) dt.setData('text/uri-list', uri);
          const el = document.querySelector(sel), o = { bubbles: true, cancelable: true, dataTransfer: dt };
          el.dispatchEvent(new DragEvent('dragenter', o)); el.dispatchEvent(new DragEvent('dragover', o));
          const ev = new DragEvent('drop', o); el.dispatchEvent(ev); return ev.defaultPrevented; }"""
        deck_html = (TRIALS / "2026-12-03-gemini-studio-3.2" / "gemini-grimp-v2-apres-correction.html").read_text(encoding="utf-8")
        pg, errs = self.studio()
        url = pg.url
        self.assertTrue(pg.evaluate(drop, ["#pv", "presentation.html", deck_html, None]))   # outside the zone: taken, not opened
        pg.wait_for_function("!DeckStudio.busy && DeckStudio.results.length === 8", timeout=30000)
        self.assertEqual(pg.url, url)
        self.assertIn("chargé", pg.inner_text("#drop-status"))            # feedback right under the zone
        pg.evaluate(drop, ["#drop", "page.webarchive", "bplist00", None])
        self.assertIn("page.webarchive", pg.inner_text("#summary"))
        self.assertIn("page.webarchive", pg.inner_text("#drop-status"))
        pg.evaluate(drop, ["#drop", "vide.html", "<p>rien</p>", None])
        pg.wait_for_timeout(100)
        self.assertIn("Aucune diapositive", pg.inner_text("#drop-status"))   # a file without slides is no longer silent near the zone
        pg.evaluate(drop, ["#drop", None, None, "file:///Users/x/Downloads/presentation.html"])
        self.assertIn("Safari", pg.inner_text("#summary"))
        pg.close()
        self.assertEqual(errs, [])

    def test_missing_notes_is_one_neutral_line_and_slides_get_names(self):
        deck = "<body>" + "".join(f'<section class="slide"><div class="eyebrow">ATELIER</div><div class="ttl">Choix {i}</div></section>' for i in range(1, 6)) + "</body>"
        pg, errs = self.studio()
        studio_run(pg, deck)
        notes = pg.evaluate("[...document.querySelectorAll('#notes li')].map(l => [l.className, l.textContent])")
        names = pg.evaluate("[...document.querySelectorAll('#slides li')].map(l => l.textContent)")
        pg.close()
        self.assertEqual(errs, [])
        self.assertEqual([c for c, t in notes if "notes" in t], ["info"])          # not 5 red lines
        self.assertTrue(all(f"Choix {i}" in n for i, n in enumerate(names, 1)), names)

    def test_several_presenters(self):
        pg, errs = self.studio()
        pg.fill("#sp-name", "Léa, Hugo"); pg.keyboard.press("Enter")
        pg.fill("#sp-min", "12")
        self.assertIn("Léa, Hugo", pg.input_value("#prompt"))
        self.assertIn("« Léa — … »", pg.input_value("#prompt"))
        deck = '<body lang="fr">' + "".join(f'<section class="slide"><h2>T{i}</h2><aside class="speaker-notes">{"Léa" if i < 3 else "Hugo"} — texte {i} ' + "mot " * 40 + "</aside></section>" for i in range(1, 6)) + "</body>"
        studio_run(pg, deck)
        plan = pg.evaluate("DeckStudio.speakerPlan().plan.map(p => [p.name, p.slides])")
        self.assertEqual(plan, [["Léa", [0, 1]], ["Hugo", [2, 3, 4]]])     # read from the AI's notes
        script = pg.evaluate("DeckStudio.scriptText()")
        self.assertIn("== Hugo", script)
        self.assertIn("[3] T3", script)
        # the downloadable script: an A4 PDF, one presenter per page
        pg2 = self.browser.new_page(accept_downloads=True)
        pg2.goto((ROOT / "deckhtml-studio.html").resolve().as_uri() + "?lang=fr")
        pg2.fill("#sp-name", "Léa, Hugo"); pg2.keyboard.press("Enter")
        studio_run(pg2, deck)
        with pg2.expect_download(timeout=60000) as d:
            pg2.click("#sp-dl")
        pdf = Path(d.value.path()).read_bytes()
        self.assertTrue(d.value.suggested_filename.endswith("script-par-personne.pdf"))
        self.assertEqual(len(re.findall(rb"/Type /Page\b", pdf)), 2)
        self.assertIn(b"/MediaBox [0 0 595.28 841.89]", pdf)
        pg2.close()
        pg.close()
        self.assertEqual(errs, [])

    def test_english_deck_gets_english_controls(self):
        pg, _ = self.studio()
        studio_run(pg, (TRIALS / "2026-12-03-chatgpt-gratuit-SIMULATION" / "chatgpt-gratuit-test3.html").read_text(encoding="utf-8"))
        html = pg.evaluate("DeckStudio.html")
        pg.close()
        self.assertIn('<html lang="en"', html)
        self.assertIn('aria-label="Previous"', html)

    def test_compact_body_declares_language_and_grammar(self):
        frag = '<title>Plan</title><style>:root{--bg:#fff}</style><body lang="de" class="g-finance"><section class="slide"><h2>Ein Titel</h2><aside class="speaker-notes">n</aside></section>'
        pg, _ = self.studio()
        studio_run(pg, frag)
        html = pg.evaluate("DeckStudio.html")
        pg.close()
        self.assertIn('<html lang="de"', html)
        self.assertIn('class="g-finance"', html)
        self.assertIn("<title>Plan</title>", html)

    def test_hand_written_french_shell_is_relabelled_in_english(self):
        html = (TRIALS / "2026-12-03-chatgpt-gratuit-SIMULATION" / "chatgpt-gratuit-test3.html").read_text(encoding="utf-8")
        engine = (ROOT / "deckhtml" / "runtime" / "engine.js").read_text(encoding="utf-8")
        html = html[:html.index("<script>") + 8] + engine + html[html.index("</script>"):]
        pg = self.browser.new_page(viewport={"width": 1600, "height": 900})
        pg.set_content(html)
        pg.wait_for_function("!!window.DeckHTML")
        label = pg.get_attribute("#prev", "aria-label")
        pg.close()
        self.assertEqual(label, "Previous")

    def probe_file(self, path: Path) -> dict:
        pg = self.browser.new_page(viewport={"width": 1600, "height": 900}, reduced_motion="reduce")
        pg.goto(path.resolve().as_uri())
        pg.wait_for_function("!!window.DeckHTML")
        out = {}
        for i in range(pg.evaluate("DeckHTML.count")):
            pg.evaluate("(i)=>{DeckHTML.show(i);DeckHTML.finish()}", i)
            out[i + 1] = pg.evaluate(GEOMETRY)
        pg.close()
        return out

    def test_simulated_free_chatgpt_decks(self):
        d = TRIALS / "2026-12-03-chatgpt-gratuit-SIMULATION"
        t2 = self.probe_file(d / "chatgpt-gratuit-test2.html")
        self.assertTrue(any("crosses a shape edge" in x for x in t2[1]["bad"]), t2[1]["bad"])  # « 200 » on the bar
        for k in (4, 7):
            self.assertEqual(t2[k]["bad"], [], (k, t2[k]["bad"]))  # typographic false positives of 3.1.0
        t3 = self.probe_file(d / "chatgpt-gratuit-test3.html")
        self.assertTrue(any("below 14px" in x for x in t3[1]["bad"]))  # 11.9 px SVG labels on the cover
        self.assertTrue(t3[4]["layout"], "sparse slide must be reported")

    def test_mistral_deck(self):
        r = self.probe_file(TRIALS / "2026-12-03-mistral-le-chat-gratuit" / "mistral-test1.html")
        self.assertEqual([k for k, v in r.items() if v["bad"]], [4])  # 13 px labels in the evening timeline
        self.assertTrue(any("Empty column" in x for x in r[3]["layout"]))


@unittest.skipUnless(HAVE_PW, "Playwright not installed: densify test BLOCKED")
class TestDensify(unittest.TestCase):
    def test_short_cards_fill_their_cell_and_lone_dark_card_does_not(self):
        spec = json.loads(json.dumps(BASE))
        spec["slides"].append({"id": "c", "layout": "content", "title": "Trois conditions courtes", "notes": "n", "columns": [2, 1],
                               "blocks": [{"component": "cards", "variant": "top", "data": {"items": [{"title": "Un", "text": "Court."}, {"title": "Deux", "text": "Court."}]}},
                                          {"component": "cards", "variant": "dark-first", "data": {"items": [{"title": "Lecture", "text": "Une phrase."}]}}]})
        html, _ = compile_spec(spec)
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            pg = b.new_page(viewport={"width": 1600, "height": 900}, reduced_motion="reduce")
            pg.set_content(html)
            pg.wait_for_function("!!window.DeckHTML")
            classes = pg.evaluate("[...document.querySelectorAll('#c .s-body > .blk')].map(b=>b.className)")
            pg.evaluate("DeckHTML.show(2);DeckHTML.finish()")
            r = pg.evaluate(GEOMETRY)
            b.close()
        self.assertIn("fill", classes[0])
        self.assertNotIn("fill", classes[1])
        self.assertEqual(r["bad"], [])


THEME_CASES = ["bleu nuit et blanc", "#E10A1E, noir, #F7F7F5", "vert sapin et jaune moutarde", "bleu canard et corail", "olive / crème",
               "orange et anthracite", "bordeaux", "noir et blanc", "deep teal and coral", "bleu foncé, vert clair", "rose poudre et gris",
               "gold navy", "lavande et prune et crème", "rgb(10,120,200) et blanc", "", "marine/or", "#123", "sable, terracotta, vert sauge"]


@unittest.skipUnless(HAVE_PW, "Playwright not installed: Studio tools test BLOCKED")
class TestStudioTools(unittest.TestCase):
    """Palette port, automatic repairs, editing, slide order and exports of deckhtml-studio.html."""

    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def studio(self):
        pg = self.browser.new_page(viewport={"width": 1400, "height": 1000}, accept_downloads=True)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto((ROOT / "deckhtml-studio.html").resolve().as_uri() + "?lang=fr")
        return pg, errs

    def ready(self, pg):
        pg.wait_for_function("!DeckStudio.busy && DeckStudio.results.length > 0", timeout=30000)

    def test_palette_port_matches_the_compiler(self):
        from deckhtml.theme import build_theme
        pg, errs = self.studio()
        styles = ["consulting", "academic", "finance", "editorial", "product", "technical"]
        for k, c in enumerate(THEME_CASES):
            spec = {"colors": c, "style": styles[k % 6]}
            self.assertEqual(pg.evaluate("s => DeckTheme.build(s).css", spec), build_theme(spec).css_vars(), spec)
        spec = {"colors": "bleu nuit et or", "mode": "dark"}
        self.assertEqual(pg.evaluate("s => DeckTheme.build(s).css", spec), build_theme(spec).css_vars())
        pg.fill("#q-colors", "bleu canard et corail")
        self.assertIn("--accentText:", pg.input_value("#prompt"))
        pg.fill("#q-colors", "bleu schtroumpf")
        self.assertNotIn(":root{", pg.input_value("#prompt"))  # unrecognised colour: left to the AI, no partial theme
        pg.close()
        self.assertEqual(errs, [])

    def test_edit_order_and_exports(self):
        import zipfile, io
        pg, errs = self.studio()
        pg.evaluate("t => DeckStudio.run(t)", (TRIALS / "2026-12-03-mistral-le-chat-gratuit" / "mistral-test1.html").read_text(encoding="utf-8"))
        self.ready(pg)
        self.assertEqual(pg.locator("#autofix, #x-png").count(), 0)   # removed at the user's request (3.4.2)
        pg.click("#edit")
        h1 = pg.frame_locator("iframe").locator("#stage > .slide.active h1").first
        h1.click(); pg.keyboard.press("End"); pg.keyboard.type(" TEST")
        pg.click("#edit"); pg.wait_for_timeout(200); self.ready(pg)
        self.assertIn("TEST", pg.evaluate("DeckStudio.deck.slides[0]"))
        second = pg.evaluate("DeckStudio.deck.slides[1]")
        pg.click("#slides li:nth-child(2) button[data-act=up]"); pg.wait_for_timeout(200); self.ready(pg)
        self.assertEqual(pg.evaluate("DeckStudio.deck.slides[0]"), second)
        self.assertRegex(pg.evaluate("DeckStudio.html"), r'<section class="[^"]*\bactive\b')
        with pg.expect_download(timeout=90000) as d:
            pg.click("#x-pptx")
        data = Path(d.value.path()).read_bytes()
        z = zipfile.ZipFile(io.BytesIO(data))
        names = z.namelist()
        self.assertIn("[Content_Types].xml", names)
        self.assertEqual(sum(1 for n in names if n.startswith("ppt/slides/slide")), 10)
        self.assertEqual(sum(1 for n in names if n.startswith("ppt/media/image")), 10)
        self.assertIn("HBSC", z.read("ppt/notesSlides/notesSlide1.xml").decode("utf-8") + z.read("ppt/notesSlides/notesSlide2.xml").decode("utf-8"))
        self.assertTrue(z.read("ppt/media/image1.png").startswith(b"\x89PNG"))
        with pg.expect_download(timeout=90000) as d:
            pg.click("#x-pdf")
        pdf = Path(d.value.path()).read_bytes()
        self.assertTrue(pdf.startswith(b"%PDF-1.4"))
        self.assertEqual(len(re.findall(rb"/Type /Page\b", pdf)), 10)   # one page per slide, no print dialog
        self.assertIn(b"/MediaBox [0 0 960 540]", pdf)
        # a browser that paints the slide image blank (seen in Safari) must not yield an empty PDF: print fallback instead
        pg.evaluate("""() => { const d = CanvasRenderingContext2D.prototype.drawImage;
            CanvasRenderingContext2D.prototype.drawImage = function (img, ...a) { if (img instanceof HTMLImageElement) return; return d.call(this, img, ...a); }; }""")
        pg.click("#x-pdf")
        pg.wait_for_function("document.querySelector('#notes').textContent.includes('Impression ouverte')", timeout=60000)
        try:
            from pptx import Presentation
            self.assertEqual(len(Presentation(io.BytesIO(data)).slides), 10)
        except ImportError:  # python-pptx is optional (dev only)
            pass
        pg.close()
        self.assertEqual(errs, [])


@unittest.skipUnless(HAVE_PW, "Playwright not installed: transition test BLOCKED")
class TestTransitions(unittest.TestCase):
    def test_push_transition_motion_reduced_motion_and_print(self):
        spec = json.loads(json.dumps(BASE))
        spec["options"] = {"transition": "slide"}
        html, _ = compile_spec(spec)
        tf = "[...document.querySelectorAll('.slide')].map(s=>getComputedStyle(s).transform)"
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            pg = b.new_page(viewport={"width": 1600, "height": 900})
            pg.set_content(html)
            pg.wait_for_function("!!window.DeckHTML")
            pg.wait_for_timeout(100)
            self.assertEqual(pg.evaluate(tf)[1], "matrix(1, 0, 0, 1, 1600, 0)")  # next slide waits off-canvas, no load-time animation
            pg.keyboard.press("ArrowRight")
            pg.wait_for_timeout(200)
            mid = pg.evaluate(tf)
            pg.evaluate("DeckHTML.finish()")
            end = pg.evaluate(tf)
            pg.emulate_media(media="print")
            printed = pg.evaluate(tf)
            pg2 = b.new_page(viewport={"width": 1600, "height": 900}, reduced_motion="reduce")
            pg2.set_content(html)
            pg2.wait_for_function("!!window.DeckHTML")
            reduced = pg2.evaluate(tf)
            b.close()
        self.assertNotEqual(mid[0], "none")                       # leaving slide is moving
        self.assertEqual(end, ["matrix(1, 0, 0, 1, -1600, 0)", "none"])
        self.assertEqual(printed, ["none", "none"])
        self.assertEqual(reduced, ["none", "none"])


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
