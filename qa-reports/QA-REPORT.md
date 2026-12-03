# DeckHTML — rapport QA

Généré le 2026-12-03 21:46 · macOS-26.2-arm64-arm-64bit-Mach-O · Python 3.14.5

Statuts : PASS / FAIL / BLOCKED (environnement indisponible) / NOT RUN. Un test non exécuté n'est jamais compté comme PASS.

## Synthèse

| Contrôle | Statut | Preuve |
|---|---|---|
| Build examples + gallery (`python -m deckhtml build-examples`) | PASS |   WARNING [g18list] $.blocks: Contenu textuel court : la zone de contenu reste en partie vide -> Ajouter un visuel de preuve, associer un bandeau KPI/schéma, ou passer en layout statement avec ces blocs. |
| Build SKILL.md + skill folder (`python -m deckhtml build-skill`) | PASS | OK SKILL.md (123 KB) + skill/deckhtml/ + schemas/deck.schema.json |
| Unit tests: compiler, schema, theme, components, determinism, skill sync | PASS | Ran 37 tests in 0.708s OK |
| JSON Schema validates every example spec | PASS | 7 specs |
| Validator regressions (12 defects + healthy cases) and Studio repair test | PASS | Ran 29 tests in 84.023s OK |
| Mode B proof: deck rebuilt only from SKILL.md passes browser QA | PASS | Platform: macOS-26.2-arm64-arm-64bit-Mach-O · load: file:// · NOT RUN: 2 · PASS: 44 · WARN: 2 |

## Matrice navigateurs × decks (validateur `python -m deckhtml validate`)

Chromium : mode complet (stress polices, 8 formats, PDF). Firefox / WebKit : mode `--quick` (pas de PDF : API Chromium uniquement).

| Deck | chromium | firefox | webkit |
|---|---|---|---|
| 00-brief-minimal-banques.html | PASS (NOT RUN 1, PASS 51, WARN 3) | PASS (NOT RUN 4, PASS 38, WARN 2) | PASS (NOT RUN 4, PASS 38, WARN 2) |
| 01-analytics-decrochage.html | PASS (PASS 55, WARN 2) | PASS (NOT RUN 3, PASS 42, WARN 1) | PASS (NOT RUN 3, PASS 42, WARN 1) |
| 02-process-parcel.html | PASS (PASS 53, WARN 4) | PASS (NOT RUN 3, PASS 41, WARN 2) | PASS (NOT RUN 3, PASS 41, WARN 2) |
| 03-soutenance-teletravail.html | PASS (PASS 54, WARN 3) | PASS (NOT RUN 3, PASS 41, WARN 2) | PASS (NOT RUN 3, PASS 41, WARN 2) |
| 04-finance-festival.html | PASS (PASS 54, WARN 2) | PASS (NOT RUN 3, PASS 41, WARN 1) | PASS (NOT RUN 3, PASS 41, WARN 1) |
| 05-pitch-tandem.html | PASS (NOT RUN 1, PASS 52, WARN 2) | PASS (NOT RUN 4, PASS 39, WARN 1) | PASS (NOT RUN 4, PASS 39, WARN 1) |
| 06-qualitatif-droit-oubli.html | PASS (NOT RUN 1, PASS 51, WARN 3) | PASS (NOT RUN 4, PASS 38, WARN 2) | PASS (NOT RUN 4, PASS 38, WARN 2) |
| gallery.html | PASS (NOT RUN 2, PASS 44, WARN 2) | PASS (NOT RUN 3, PASS 41, WARN 2) | PASS (NOT RUN 3, PASS 41, WARN 2) |

Versions : chromium 159.0.8154.6, firefox 159.0, webkit 27.2

Rapports détaillés : `qa-reports/browsers/<navigateur>/<deck>/report.md` ; captures Chromium : `slide-NN.png`.
