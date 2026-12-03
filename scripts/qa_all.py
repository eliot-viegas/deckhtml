"""One-command QA: unit tests, schema, validator regressions, browser matrix on every example,
standalone-skill proof, screenshots and contact sheets. Writes qa-reports/QA-REPORT.md (dated).

Usage: python scripts/qa_all.py [--browsers chromium,firefox,webkit] [--fast]
Statuses: PASS / FAIL / BLOCKED (environment missing) / NOT RUN. Exit 1 on any FAIL.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import json
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "qa-reports"


def sh(cmd: list[str], timeout=1800) -> tuple[int, str]:
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout + p.stderr)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--browsers", default="chromium,firefox,webkit")
    ap.add_argument("--fast", action="store_true", help="quick validator mode for every browser")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    rows: list[tuple[str, str, str]] = []
    py = sys.executable
    rc, out = sh([py, "-m", "deckhtml", "build-examples"])
    rows.append(("Build examples + gallery (`python -m deckhtml build-examples`)", "PASS" if rc == 0 else "FAIL", out.strip().splitlines()[-1] if out.strip() else ""))
    rc, out = sh([py, "-m", "deckhtml", "build-skill"])
    rows.append(("Build SKILL.md + skill folder (`python -m deckhtml build-skill`)", "PASS" if rc == 0 else "FAIL", out.strip().splitlines()[-1]))
    rc, out = sh([py, "-m", "unittest", "tests.test_compiler"])
    last = [l for l in out.splitlines() if l.startswith("Ran ") or l.startswith("OK") or l.startswith("FAILED")]
    rows.append(("Unit tests: compiler, schema, theme, components, determinism, skill sync", "PASS" if rc == 0 else "FAIL", " ".join(last)))
    try:
        import jsonschema
        schema = json.loads((ROOT / "schemas" / "deck.schema.json").read_text(encoding="utf-8"))
        errs = []
        for f in sorted((ROOT / "examples" / "specs").glob("*.json")):
            v = jsonschema.Draft202012Validator(schema)
            errs += [f"{f.name}: {e.message}" for e in v.iter_errors(json.loads(f.read_text(encoding="utf-8")))]
        rows.append(("JSON Schema validates every example spec", "PASS" if not errs else "FAIL", "; ".join(errs)[:300] or "7 specs"))
    except ImportError:
        rows.append(("JSON Schema validates every example spec", "BLOCKED", "pip install jsonschema"))
    try:
        import playwright  # noqa: F401
        have_pw = True
    except ImportError:
        have_pw = False
    if have_pw:
        rc, out = sh([py, "-m", "unittest", "tests.test_qa_regressions"])
        last = [l for l in out.splitlines() if l.startswith("Ran ") or l.startswith("OK") or l.startswith("FAILED")]
        rows.append(("Validator regressions (12 defects + healthy cases) and Studio repair test", "PASS" if rc == 0 else "FAIL", " ".join(last)))
        rc, out = sh([py, "scripts/check_standalone_skill.py", "--out", str(OUT / "standalone")])
        rows.append(("Mode B proof: deck rebuilt only from SKILL.md passes browser QA", {0: "PASS", 2: "BLOCKED"}.get(rc, "FAIL"), (out.strip().splitlines() or [""])[2][:200] if len(out.strip().splitlines()) > 2 else out[:200]))
    else:
        rows.append(("Validator regressions", "BLOCKED", "Playwright not installed"))
        rows.append(("Mode B proof", "BLOCKED", "Playwright not installed"))
    decks = sorted((ROOT / "examples" / "html").glob("0*.html")) + [ROOT / "examples" / "html" / "gallery.html"]
    jobs = []
    for b in a.browsers.split(","):
        for d in decks:
            quick = a.fast or b != "chromium" or d.name == "gallery.html"
            cmd = [py, "-m", "deckhtml", "validate", str(d), "--browser", b, "--out", str(OUT / "browsers" / b / d.stem)]
            if quick:
                cmd.append("--quick")
            if b != "chromium" or d.name == "gallery.html":
                cmd.append("--no-shots")
            jobs.append((b, d, cmd))
    matrix = {}
    if have_pw:
        with cf.ThreadPoolExecutor(max_workers=4) as ex:
            futs = {ex.submit(sh, cmd, 2400): (b, d) for b, d, cmd in jobs}
            for f in cf.as_completed(futs):
                b, d = futs[f]
                rc, _ = f.result()
                rep_f = OUT / "browsers" / b / d.stem / "report.json"
                summ = json.loads(rep_f.read_text(encoding="utf-8")) if rep_f.exists() else {}
                status = {0: "PASS", 1: "FAIL", 2: "BLOCKED"}.get(rc, "FAIL")
                matrix[(b, d.stem)] = (status, summ.get("summary", {}), summ.get("browserVersion", ""))
    lines = [f"# DeckHTML — rapport QA", "", f"Généré le {dt.datetime.now().strftime('%Y-%m-%d %H:%M')} · {platform.platform()} · Python {platform.python_version()}",
             "", "Statuts : PASS / FAIL / BLOCKED (environnement indisponible) / NOT RUN. Un test non exécuté n'est jamais compté comme PASS.",
             "", "## Synthèse", "", "| Contrôle | Statut | Preuve |", "|---|---|---|"]
    lines += [f"| {n} | {s} | {e.replace('|', '/')} |" for n, s, e in rows]
    lines += ["", "## Matrice navigateurs × decks (validateur `python -m deckhtml validate`)", "",
              "Chromium : mode complet (stress polices, 8 formats, PDF). Firefox / WebKit : mode `--quick` (pas de PDF : API Chromium uniquement).", "",
              "| Deck | " + " | ".join(a.browsers.split(",")) + " |", "|---|" + "---|" * len(a.browsers.split(","))]
    for d in decks:
        cells = []
        for b in a.browsers.split(","):
            st, summ, ver = matrix.get((b, d.stem), ("NOT RUN", {}, ""))
            cells.append(f"{st} ({', '.join(f'{k} {v}' for k, v in sorted(summ.items()))})")
        lines.append(f"| {d.name} | " + " | ".join(cells) + " |")
    versions = sorted({(b, v) for (b, _), (_, _, v) in matrix.items() if v})
    lines += ["", "Versions : " + ", ".join(f"{b} {v}" for b, v in versions), "",
              "Rapports détaillés : `qa-reports/browsers/<navigateur>/<deck>/report.md` ; captures Chromium : `slide-NN.png`."]
    (OUT / "QA-REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    fails = any(s == "FAIL" for _, s, _ in rows) or any(v[0] == "FAIL" for v in matrix.values())
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
