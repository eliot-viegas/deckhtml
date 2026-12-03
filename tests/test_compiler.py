"""Compiler, schema, theme and component tests (stdlib unittest, no browser).

Run: python -m unittest discover -s tests -v
"""
from __future__ import annotations

import copy
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from deckhtml.compiler import compile_spec, runtime_files  # noqa: E402
from deckhtml.components import REGISTRY, catalog  # noqa: E402
from deckhtml.components.base import Ctx  # noqa: E402
from deckhtml.components.content import sanitize_svg  # noqa: E402
from deckhtml.components.population import cm_metrics  # noqa: E402
from deckhtml.schema import load  # noqa: E402
from deckhtml.theme import Color, build_theme, contrast, parse_palette  # noqa: E402
from deckhtml.util import SpecError, fmt_number, fmt_value, largest_remainder, merge_attrs  # noqa: E402


def deck(slides, **kw):
    base = {"schemaVersion": "1.0", "meta": {"title": "Test", "language": kw.pop("lang", "fr")},
            "theme": {"colors": kw.pop("colors", "bleu nuit et corail")},
            "sources": [{"id": "s1", "label": "Source test", "kind": "illustrative"}], "slides": slides}
    base.update(kw)
    return base


def bars_slide(**data):
    d = {"labels": ["A", "B"], "values": [60, 42], "unit": "min"}
    d.update(data)
    return {"id": "b", "layout": "content", "title": "Barres", "notes": "n", "dataStatus": "illustrative",
            "blocks": [{"component": "bars", "data": d}]}


def errors(spec):
    _, issues = load(spec)
    return [i for i in issues if i.severity == "error"]


class TestNumbers(unittest.TestCase):
    def test_locale_formatting_matches_intl(self):
        self.assertEqual(fmt_number(4000, 0, "fr"), "4 000")
        self.assertEqual(fmt_number(4000, 0, "en"), "4,000")
        self.assertEqual(fmt_number(1234567.5, 1, "fr"), "1 234 567,5")
        self.assertEqual(fmt_number(-3.25, 1, "fr"), "−3,3")  # half-up like Intl
        self.assertEqual(fmt_number(88.25, 1, "fr"), "88,3")
        self.assertEqual(fmt_number(-0.04, 1, "fr"), "0,0")  # no negative zero

    def test_units_and_sign(self):
        self.assertEqual(fmt_value(26.5, decimals=1, unit="%", locale="fr"), "26,5 %")
        self.assertEqual(fmt_value(26.5, decimals=1, unit="%", locale="en"), "26.5%")
        self.assertEqual(fmt_value(12, signed=True, locale="fr"), "+12")
        self.assertEqual(fmt_value(0, signed=True, locale="fr"), "0")
        self.assertEqual(fmt_value(2.4, decimals=1, unit="M€", locale="fr"), "2,4 M€")

    def test_largest_remainder_exact(self):
        for total in (7, 100, 240):
            alloc = largest_remainder([1061, 2939], total)
            self.assertEqual(sum(alloc), total)
        self.assertEqual(largest_remainder([1, 1, 1], 10), [4, 3, 3])
        self.assertEqual(largest_remainder([0, 0], 5), [0, 0])


class TestTheme(unittest.TestCase):
    def test_parse_french_and_english_names(self):
        cols, unknown = parse_palette("bleu nuit et blanc")
        self.assertEqual([c.to_hex() for c in cols], ["#12213F", "#FFFFFF"])
        self.assertFalse(unknown)
        cols, _ = parse_palette("deep teal and amber")
        self.assertEqual(len(cols), 2)
        cols, _ = parse_palette("#E10A1E, noir, #F7F7F5")
        self.assertEqual(cols[0].to_hex(), "#E10A1E")

    def test_roles_are_accessible_for_difficult_palettes(self):
        for pal in ["jaune", "marine/or", "turquoise et noir", "orange et anthracite", "deep teal and amber",
                    "bleu nuit et blanc", None, "rose poudré", "#FFFF00, #FFFFFF", "violet et blanc"]:
            t = build_theme({"colors": pal})
            R = {k: Color.hex(v) for k, v in t.roles.items()}
            with self.subTest(palette=pal):
                self.assertGreaterEqual(contrast(R["text"], R["bg"]), 7)
                self.assertGreaterEqual(contrast(R["muted"], R["bg"]), 4.5)
                self.assertGreaterEqual(contrast(R["muted"], R["surface2"]), 4.5)
                self.assertGreaterEqual(contrast(R["accentText"], R["bg"]), 4.5)
                self.assertGreaterEqual(contrast(R["accentOn"], R["accent"]), 3.0)
                self.assertGreaterEqual(contrast(R["inverseText"], R["inverse"]), 7)

    def test_accent_stays_recognisable_and_distinct_from_text(self):
        t = build_theme({"colors": "bleu nuit et blanc"})
        self.assertNotEqual(t.roles["accent"], t.roles["text"])
        self.assertGreaterEqual(contrast(Color.hex(t.roles["accent"]), Color.hex(t.roles["text"])), 2.0)
        t = build_theme({"colors": "#E10A1E, noir, #F7F7F5"})
        self.assertEqual(t.roles["accent"], "#E10A1E")


class TestSchema(unittest.TestCase):
    def test_minimal_valid(self):
        self.assertEqual(errors(deck([bars_slide()])), [])

    def test_missing_fields_reported_with_paths(self):
        bad = deck([{"layout": "content", "blocks": []}])
        del bad["meta"]["language"]
        paths = {e.path for e in errors(bad)}
        self.assertIn("$.meta.language", paths)
        self.assertIn("$.slides[0].id", paths)
        self.assertIn("$.slides[0].title", paths)
        self.assertIn("$.slides[0].notes", paths)

    def test_duplicate_ids_and_unknown_source(self):
        s = bars_slide()
        s2 = copy.deepcopy(s)
        s2["sourceIds"] = ["nope"]
        types = {e.type for e in errors(deck([s, s2]))}
        self.assertIn("duplicate", types)
        self.assertIn("reference", types)

    def test_numbers_need_source_or_uncertainty(self):
        s = bars_slide()
        del s["dataStatus"]
        self.assertTrue(any(e.type == "evidence" for e in errors(deck([s]))))
        s["dataStatus"] = "observed"
        self.assertTrue(any(e.type == "evidence" for e in errors(deck([s]))))
        s["sourceIds"] = ["s1"]
        self.assertFalse(any(e.type == "evidence" for e in errors(deck([s]))))

    def test_invalid_values_rejected(self):
        for data, typ in [({"values": [1, float("nan")]}, "value"), ({"values": [1, 2, 3]}, "cardinality"),
                          ({"values": ["x", 2]}, "value"), ({"max": 10}, "scale")]:
            with self.subTest(data=data):
                self.assertTrue(any(e.type == typ for e in errors(deck([bars_slide(**data)]))), data)

    def test_hostile_strings_rejected(self):
        s = bars_slide()
        s["title"] = "<script>alert(1)</script>"
        s["blocks"][0]["data"]["labels"] = ['<img src=x onerror=alert(1)>', "B"]
        errs = errors(deck([s]))
        self.assertGreaterEqual(sum(1 for e in errs if e.type == "security"), 2)
        ok = bars_slide()
        ok["title"] = "Taux < 5 % & écart > 2 « guillemets » 'apostrophes'"
        self.assertEqual(errors(deck([ok])), [])

    def test_aliases_and_legacy_contract(self):
        legacy = deck([{"id": "s01", "section": "Résultats", "layout": "chart-with-insight",
                        "title": "Le temps de préparation diminue", "sourceIds": ["s1"], "dataStatus": "illustrative",
                        "visual": {"component": "bar", "variant": "horizontal", "data": {"labels": ["Sans", "Avec"], "values": [60, 42], "unit": "min", "baseline": 0}},
                        "insight": {"value": "−30 %", "description": "Écart relatif simulé"}, "notes": "(42−60)/60"}])
        html, _ = compile_spec(legacy)
        self.assertIn('data-component="bars"', html)
        self.assertIn("−30 %", html)

    def test_component_specific_rules(self):
        cases = [
            ({"component": "confusion", "data": {"tn": 1, "fp": -2, "fn": 0, "tp": 1}}, "value"),
            ({"component": "confusion", "data": {"tn": 1, "fp": 2, "fn": 0, "tp": 1, "metrics": ["auc"]}}, "value"),
            ({"component": "waffle", "data": {"total": 100, "categories": [{"label": "A", "value": 120}]}}, "arithmetic"),
            ({"component": "flow", "data": {"nodes": [{"id": "a", "label": "A"}], "edges": [{"from": "a", "to": "zz"}]}}, "reference"),
            ({"component": "flow", "data": {"nodes": [{"id": "a", "label": "A"}, {"id": "a", "label": "B"}]}}, "duplicate"),
            ({"component": "erd", "data": {"entities": [{"name": "A", "fields": [{"name": "id", "key": "pk"}]}],
                                            "relations": [{"from": "A.x", "to": "A.id"}]}}, "reference"),
            ({"component": "waterfall", "data": {"start": {"label": "a", "value": 1}, "steps": [{"label": "b", "value": 2}],
                                                  "end": {"label": "c", "value": 4}}}, "arithmetic"),
            ({"component": "compare", "data": {"metrics": [{"name": "a", "unit": "%"}, {"name": "b", "unit": "s"}],
                                                "models": [{"name": "m", "values": [1, 2]}]}}, "scale"),
            ({"component": "table", "data": {"columns": [{"label": "a"}], "rows": [[1, 2]]}}, "cardinality"),
            ({"component": "crossval", "data": {"k": 1}}, "value"),
            ({"component": "recommendations", "data": {"items": [{"action": "x", "impact": 30}]}}, "evidence"),
            ({"component": "image", "data": {"src": "https://example.com/a.png", "alt": "a", "credit": "c"}}, "security"),
            ({"component": "svg", "data": {"svg": '<svg viewBox="0 0 10 10"><script>alert(1)</script></svg>', "alt": "a"}}, "security"),
        ]
        for block, typ in cases:
            with self.subTest(component=block["component"], expected=typ):
                s = {"id": "x", "layout": "content", "title": "T", "notes": "n", "dataStatus": "illustrative", "blocks": [block]}
                self.assertTrue(any(e.type == typ for e in errors(deck([s]))), [str(e) for e in errors(deck([s]))])


class TestComponents(unittest.TestCase):
    def ctx(self, variant, w=1000, h=500, lang="fr"):
        return Ctx(slide_id="t", w=w, h=h, variant=variant, theme=build_theme({}), lang=lang)

    def test_every_component_renders_its_contract_example_in_every_variant(self):
        for c in catalog():
            for v in c["variants"]:
                data = dict(c["example"])
                if c["name"] == "image":
                    data["src"] = "data:image/png;base64,iVBORw0KGgo="
                with self.subTest(component=c["name"], variant=v):
                    out = REGISTRY[c["name"]].render(data, self.ctx(v))
                    self.assertTrue(out.markup.strip())
                    self.assertNotIn("None", re.sub(r'data-[a-z]+="[^"]*"', "", out.markup))

    def test_bars_geometry_is_proportional_and_zero_based(self):
        out = REGISTRY["bars"].render({"labels": ["A", "B"], "values": [60, 30]}, self.ctx("horizontal"))
        widths = [float(w) for w in re.findall(r'<rect class="m-gx"[^>]* width="([\d.]+)"', out.markup)]
        self.assertEqual(len(widths), 2)
        self.assertAlmostEqual(widths[0] / widths[1], 2.0, places=2)

    def test_diverging_bars_handle_negative_and_zero(self):
        out = REGISTRY["bars"].render({"labels": ["A", "B", "C"], "values": [-2, 0, 3], "decimals": 1}, self.ctx("diverging"))
        self.assertIn("m-gxr", out.markup)
        self.assertIn("−2,0", out.markup)
        self.assertIn("+3,0", out.markup)

    def test_compare_best_respects_direction(self):
        data = {"metrics": [{"name": "Erreur", "unit": "%", "better": "lower"}, {"name": "Rappel", "unit": "%", "better": "higher"}],
                "models": [{"name": "A", "values": [5, 80]}, {"name": "B", "values": [9, 90]}]}
        out = REGISTRY["compare"].render(data, self.ctx("scorecard"))
        self.assertEqual(out.metrics["best"], [[0], [1]])

    def test_confusion_metrics_exact(self):
        m = cm_metrics(tn=90, fp=20, fn=10, tp=80)
        self.assertAlmostEqual(m["accuracy"], 0.85)
        self.assertAlmostEqual(m["precision"], 0.8)
        self.assertAlmostEqual(m["recall"], 80 / 90)
        out = REGISTRY["confusion"].render({"tn": 90, "fp": 20, "fn": 10, "tp": 80}, self.ctx("single"))
        self.assertIn("88,9", out.markup)
        self.assertIn("85,0", out.markup)

    def test_waffle_allocation_and_approximation(self):
        out = REGISTRY["waffle"].render({"total": 4000, "dots": 200, "categories": [{"label": "A", "value": 1061}, {"label": "B", "value": 2939}]}, self.ctx("scatter"))
        self.assertEqual(sum(out.metrics["counts"]), 200)
        self.assertTrue(out.metrics["exact"])
        out = REGISTRY["waffle"].render({"total": 1000, "dots": 300, "categories": [{"label": "A", "value": 333}, {"label": "B", "value": 667}]}, self.ctx("scatter"))
        self.assertFalse(out.metrics["exact"])
        self.assertIn("≈", out.markup)

    def test_svg_sanitizer(self):
        ok, _ = sanitize_svg('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><defs><marker id="m"/></defs><path d="M0 0" marker-end="url(#m)" fill="var(--accent)"/></svg>', "p")
        self.assertIn('id="p-m"', ok)
        self.assertIn("url(#p-m)", ok)
        for bad in ['<svg viewBox="0 0 1 1"><foreignObject/></svg>', '<svg viewBox="0 0 1 1" onload="x()"/>',
                    '<svg viewBox="0 0 1 1"><use href="http://evil/x.svg#a"/></svg>', '<svg viewBox="0 0 1 1"><rect fill="url(http://x)"/></svg>',
                    '<!DOCTYPE svg [<!ENTITY a "b">]><svg viewBox="0 0 1 1"/>', '<svg><rect/></svg>']:
            with self.subTest(svg=bad):
                with self.assertRaises(ValueError):
                    sanitize_svg(bad, "p")

    def test_merge_attrs(self):
        self.assertEqual(merge_attrs('<div class="a" class="b" style="x:1" style="y:2">'), '<div class="a b" style="x:1;y:2">')


class TestDistribution(unittest.TestCase):
    def test_single_file_compiler_matches_package(self):
        import subprocess
        import tempfile
        spec = ROOT / "examples" / "specs" / "04-finance-festival.json"
        with tempfile.TemporaryDirectory() as d:
            import shutil
            shutil.copy(ROOT / "deckhtml.py", d)
            shutil.copy(spec, d)
            r = subprocess.run([sys.executable, "deckhtml.py", "compile", spec.name, "-o", "p.html"], cwd=d, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            want, _ = compile_spec(json.loads(spec.read_text(encoding="utf-8")), base_dir=spec.parent)
            self.assertEqual((Path(d) / "p.html").read_text(encoding="utf-8"), want)
            r = subprocess.run([sys.executable, "deckhtml.py", "new", "-o", "b.json"], cwd=d, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            r = subprocess.run([sys.executable, "deckhtml.py", "compile", "b.json", "-o", "b.html"], cwd=d, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_studio_embeds_current_runtime(self):
        studio = (ROOT / "deckhtml-studio.html").read_text(encoding="utf-8")
        rt = runtime_files()
        self.assertIn(json.dumps(rt["js"].strip(), ensure_ascii=False)[1:200].replace("</", "<\\/"), studio)
        self.assertNotRegex(studio, r"%%(SHELLS|PROBE|DEFAULT_THEME|VERSION)%%")


class TestCovers(unittest.TestCase):
    def cover(self, title, **kw):
        s = {"id": "c", "layout": "cover", "title": title, "notes": "n"}
        s.update(kw)
        html, _ = compile_spec(deck([s]))
        return html

    def test_long_titles_get_smaller_type_and_accents_survive(self):
        short = self.cover("Qui va **décrocher** ?")
        long_ = self.cover("Une très longue question de recherche sur l'évaluation des politiques publiques d'éducation et ses effets réels")
        size = lambda h: int(re.search(r"--h1:(\d+)px", h).group(1))
        self.assertGreater(size(short), size(long_))
        self.assertGreaterEqual(size(long_), 54)
        self.assertIn('<em class="hl">décrocher</em>', short)

    def test_cover_variants_render(self):
        vis = {"component": "kpis", "data": {"items": [{"value": 3, "label": "x"}]}}
        for v in ("split", "hero", "editorial", "center"):
            with self.subTest(variant=v):
                html = self.cover("Titre", variant=v, visual=vis, dataStatus="illustrative")
                self.assertIn(f'class="cover {v}', html)
        closing = compile_spec(deck([{"id": "z", "layout": "closing", "title": "Questions ?", "notes": "n"}]))[0]
        self.assertIn("cover center novis", closing)


class TestSchemaFile(unittest.TestCase):
    def test_examples_match_exported_json_schema(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema not installed (BLOCKED)")
        schema = json.loads((ROOT / "schemas" / "deck.schema.json").read_text(encoding="utf-8"))
        v = jsonschema.Draft202012Validator(schema)
        for f in sorted((ROOT / "examples" / "specs").glob("*.json")):
            with self.subTest(spec=f.name):
                self.assertEqual([e.message for e in v.iter_errors(json.loads(f.read_text(encoding="utf-8")))], [])
        bad = {"schemaVersion": "1.0", "meta": {"title": "<b>x</b>", "language": "fr"}, "slides": [{"id": "1x", "layout": "nope"}]}
        self.assertGreaterEqual(len(list(v.iter_errors(bad))), 3)


SPEC_FOR_TRANSITIONS = {"schemaVersion": "1.0", "meta": {"title": "T", "language": "fr"}, "options": {"transition": "slide"},
                         "slides": [{"id": "a", "layout": "cover", "title": "A", "notes": "n"},
                                    {"id": "b", "layout": "closing", "title": "B", "notes": "n", "transition": "zoom"}]}


class TestCompiler(unittest.TestCase):
    def test_examples_compile_deterministically_and_cleanly(self):
        specs = sorted((ROOT / "examples" / "specs").glob("*.json"))
        self.assertGreaterEqual(len(specs), 6)
        for f in specs:
            with self.subTest(spec=f.name):
                spec = json.loads(f.read_text(encoding="utf-8"))
                a, issues = compile_spec(copy.deepcopy(spec), base_dir=f.parent)
                b, _ = compile_spec(copy.deepcopy(spec), base_dir=f.parent)
                self.assertEqual(a, b, "build must be reproducible")
                self.assertFalse(re.search(r"%%[A-Z_]+%%", a))
                self.assertNotIn("http://", re.sub(r'<span>https?://[^<]*</span>|xmlns="[^"]*"', "", a).split("<script>")[0].replace("https://", ""))
                ids = re.findall(r'\sid="([^"]+)"', a)
                self.assertEqual(len(ids), len(set(ids)), "duplicate ids")
                self.assertEqual(a.count('<section class="slide'), len(spec["slides"]) + (1 if spec.get("options", {}).get("referencesSlide") else 0))
                self.assertEqual(a.count('class="speaker-notes"'), a.count('<section class="slide'))

    def test_english_ui_and_fr_ui(self):
        en, _ = compile_spec(deck([bars_slide()], lang="en"))
        self.assertIn('lang="en"', en)
        self.assertIn('aria-label="Next"', en)
        fr, _ = compile_spec(deck([bars_slide()]))
        self.assertIn('aria-label="Suivant"', fr)
        self.assertIn("Données illustratives", fr)

    def test_errors_block_compilation(self):
        with self.assertRaises(SpecError) as cm:
            compile_spec(deck([bars_slide(values=[1])]))
        self.assertTrue(any(i.slideId == "b" for i in cm.exception.issues))

    def test_runtime_contract_preserved(self):
        html, _ = compile_spec(deck([bars_slide()]))
        self.assertIn('class="slide active', html)
        for needle in ['id="stage"', "<!-- DECK_SLIDES -->", "<!-- END_DECK_SLIDES -->",
                       'id="prev"', 'id="next"', 'id="counter"', 'id="overviewBtn"', 'id="notesBtn"', 'id="full"',
                       'id="hide"', 'id="recover"', 'id="notesPanel"', 'id="overview"', "window.DeckHTML"]:
            self.assertIn(needle, html)

    def test_file_asset_path_traversal_refused(self):
        s = {"id": "i", "layout": "content", "title": "Image", "notes": "n",
             "blocks": [{"component": "image", "data": {"src": "file:../../etc/passwd", "alt": "x", "credit": "y"}}]}
        with self.assertRaises(SpecError) as cm:
            compile_spec(deck([s]), base_dir=ROOT / "examples" / "specs")
        self.assertTrue(any(i.type == "security" for i in cm.exception.issues))

    def test_slide_transitions_option(self):
        spec = json.loads(json.dumps(SPEC_FOR_TRANSITIONS))
        html, _ = compile_spec(spec)
        self.assertIn('<body data-transition="slide" class="g-', html)
        self.assertIn('data-transition="zoom"', html)
        spec["slides"][0]["transition"] = "spin"
        with self.assertRaises(SpecError):
            compile_spec(spec)

    def test_studio_translations_are_complete(self):
        tr = json.loads((ROOT / "skill-src" / "studio.i18n.json").read_text(encoding="utf-8"))
        ref = tr["en"]
        for lang, d in tr.items():
            self.assertEqual(set(d), set(ref), lang)
            self.assertEqual(set(d["d"]), set(ref["d"]), lang)
            self.assertEqual(set(d["h"]), set(ref["h"]), lang)
            for k, v in d.items():
                if isinstance(v, str):
                    self.assertTrue(v.strip(), (lang, k))
                    self.assertEqual(set(re.findall(r"\{(\w+)\}", v)), set(re.findall(r"\{(\w+)\}", ref[k])), (lang, k))

    def test_skill_contains_every_recipe(self):
        from deckhtml.skillbuild import RECIPE_TITLES
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        for rid, title in RECIPE_TITLES.items():
            self.assertIn(f"### {title}", skill, rid)  # r10–r12 were silently dropped in 3.1.0

    def test_skill_embeds_current_runtime(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        rt = runtime_files()
        self.assertIn(rt["js"].strip(), skill, "SKILL.md runtime JS differs from deckhtml/runtime/engine.js: run build-skill")
        self.assertIn(rt["css"].strip(), skill, "SKILL.md runtime CSS differs: run build-skill")
        skill_dir = (ROOT / "skill" / "deckhtml" / "SKILL.md").read_text(encoding="utf-8")
        self.assertEqual(skill, skill_dir, "skill folder and standalone SKILL.md must share one source")


if __name__ == "__main__":
    unittest.main()


class TestValidatorFallback(unittest.TestCase):
    """Regression (found by ChatGPT Plus): when file:// is blocked, the validator must retry on a FRESH page."""

    def test_open_deck_uses_new_page_after_blocked_file_url(self):
        try:
            from deckhtml.qa.validate import open_deck
        except Exception as e:  # pragma: no cover
            self.skipTest(f"validator import failed: {e}")

        class Page:
            def __init__(self, ctx, n):
                self.ctx, self.n, self.closed, self.content = ctx, n, False, None
            def goto(self, *a, **k):
                raise RuntimeError("net::ERR_BLOCKED_BY_ADMINISTRATOR")
            def close(self):
                self.closed = True
            def set_content(self, html, **k):
                if self.closed or self.n == 0:
                    raise RuntimeError("Execution context was destroyed")
                self.content = html
            def on(self, *a):
                pass

        class Ctx:
            def __init__(self):
                self.pages = []
            def new_page(self):
                p = Page(self, len(self.pages))
                self.pages.append(p)
                return p

        ctx = Ctx()
        page, how, err = open_deck(ctx, ROOT / "examples" / "html" / "04-finance-festival.html")
        self.assertEqual(how, "set_content")
        self.assertIn("BLOCKED", err)
        self.assertEqual(len(ctx.pages), 2)
        self.assertTrue(ctx.pages[0].closed)
        self.assertIn("window.DeckHTML", page.content)
