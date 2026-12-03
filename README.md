# DeckHTML 3.4

![Exemples de présentations générées](docs/showcase.jpg)

Des présentations HTML professionnelles, animées et autonomes à partir d'un **sujet** et de **couleurs**, avec
n'importe quelle IA, sur n'importe quel ordinateur. *Professional, animated, offline HTML presentations from a topic
and colours, with any AI.*

## Utiliser
**Le plus simple : [ouvrir DeckHTML Studio](https://eliot-viegas.github.io/deckhtml/)** — en ligne, sans compte ; rien n'est envoyé,
tout reste dans votre navigateur (langue : menu 🌐 ou `?lang=en`, `es`, `de`, `it`, `pt`). Hors ligne : le kit ci-dessous.

**[⬇ Télécharger le kit (DeckHTML-kit-3.4.1.zip)](https://github.com/eliot-viegas/deckhtml/releases/latest)**,
décompressez-le et ouvrez `deckhtml-studio.html` : ce seul fichier prépare le message pour l'IA, fournit `SKILL.md`
et vérifie la réponse (guide : `COMMENCER-ICI.md`, EN : `START-HERE.md`). Sans compte ni installation :
1. Joignez `SKILL.md` à votre IA (+ `deckhtml.py` si elle exécute du Python).
2. Écrivez : `Utilise DeckHTML. Sujet : … Couleurs : …` (une IA de chat sans outils répond par un bloc compact).
3. Ouvrez le fichier obtenu, ou collez la réponse dans `deckhtml-studio.html` (hors ligne) qui vérifie, répare,
   prépare un message de correction pour l'IA et télécharge la présentation.

| Fichier du kit | Rôle |
|---|---|
| `SKILL.md` | Instructions complètes pour l'IA (règles, design, moteur, recettes, contrats des composants) |
| `deckhtml.py` | Compilateur en un seul fichier (Python 3.9+, sans installation) pour les IA qui exécutent du code |
| `deckhtml-studio.html` | Point d'entrée : prépare le message et la palette vérifiée, contient `SKILL.md` et `deckhtml.py`, vérifie, répare automatiquement, permet de retoucher le texte et l'ordre des diapositives, exporte en PDF, PNG et PowerPoint, sans connexion |
| `deckhtml-skill.zip` | Skill installable (Claude.ai, Claude Code et agents compatibles) |
| `integrations/` | Instructions courtes pour GPT personnalisé, Gem, Projet Claude |
| `TESTER-AVEC-UNE-IA.md` | Protocole pour tester une IA et remonter les résultats |

## Compatibilité testée (décembre 2026)
| IA | Mode | Résultat |
|---|---|---|
| ChatGPT Plus (analyse de données) | `SKILL.md` + `deckhtml.py` | 3/3 présentations valides, chiffres justes, rien d'inventé ; mise en page à varier |
| Gemini | fichiers complets et mode compact + Studio | 3/3 présentations navigables, chiffres justes (3.1) ; en 3.2, parcours complet du Studio : 2 défauts → 0 après un message de correction. Couleurs de marque mal devinées : donnez les codes ou relevez-les sur le logo |
| Claude (agents de test à l'aveugle) | `SKILL.md` seul et `SKILL.md` + `deckhtml.py` | 2/2 présentations valides |
| Mistral Le Chat (gratuit) | `SKILL.md` seul, fichier complet | 1 test : 10 diapositives navigables, sources réelles citées, 1 défaut (libellés de schéma à 13 px) |
| ChatGPT gratuit | `SKILL.md` seul | **non testé** pour de vrai : une simulation (même modèle, scriptée) a servi à corriger 3.2, elle ne compte pas comme test |
| Claude.ai, Copilot | — | **non testés** : protocole dans `TESTER-AVEC-UNE-IA.md`, retours bienvenus |

Qualité visuelle constatée : environ 7/10 en moyenne ; les compositions restent parfois répétitives.
Détails : `docs/AI-TESTS.md`.

## Exemples (dans `examples/html/`)
| Fichier | Genre | Langue | Style · couleurs |
|---|---|---|---|
| `00-brief-minimal-banques.html` | Brief minimal des spécifications | FR | conseil · bleu nuit et blanc |
| `01-analytics-decrochage.html` | Étude analytique (données synthétiques) | FR | conseil · bleu nuit et corail |
| `02-process-parcel.html` | Processus informatique + base de données | EN | technique · deep teal and amber |
| `03-soutenance-teletravail.html` | Soutenance (protocole, sans résultats) | FR | académique · ivoire et bordeaux |
| `04-finance-festival.html` | Revue budgétaire et décision | FR | finance · bordeaux et sable |
| `05-pitch-tandem.html` | Pitch produit (concept fictif) | EN | produit · indigo and mint |
| `06-qualitatif-droit-oubli.html` | Sujet qualitatif (droit) | FR | éditorial · bleu ardoise et ocre |
| `gallery.html` | Galerie : chaque composant et variante | FR | conseil · rouge, noir |
| `gallery-stress-en-yellow.html` | Galerie de stress : anglais, palette difficile | EN | académique · jaune |

Toutes les données chiffrées des exemples sont fictives ou synthétiques et signalées comme telles sur les diapositives.

## Développer
Python ≥ 3.9, aucune dépendance pour compiler. Dépendances de QA : `pip install -r requirements-dev.txt && python -m playwright install chromium firefox webkit`.

```bash
python -m deckhtml compile examples/specs/01-analytics-decrochage.json -o presentation.html
python -m deckhtml check brief.json                     # validation du DeckSpec seule (chemins JSON)
python -m deckhtml validate presentation.html --out qa/run   # QA navigateur : PASS/FAIL/BLOCKED/NOT RUN
python -m deckhtml render presentation.html --out shots      # captures + planches contact
python -m deckhtml components                           # catalogue : 26 composants, 53 variantes
python -m deckhtml build-examples                       # recompile examples/specs/*.json + galerie
python -m deckhtml build-skill                          # régénère SKILL.md, skill/deckhtml/, schemas/
python -m unittest tests.test_compiler                  # tests unitaires (sans navigateur)
python scripts/qa_all.py                                # QA complète, écrit qa-reports/QA-REPORT.md
python scripts/package.py                               # kit, skill et sources dans dist/
```

Documentation : `docs/ARCHITECTURE.md` (contrat, compilateur, choix), `docs/COMPONENTS.md` (contrats des composants),
`docs/VISUAL-REVIEW.md` (revue graphique et scores), `docs/BLIND-TESTS.md` (tests à l'aveugle), `docs/BASELINE-V24.md`, `CHANGELOG.md`, `LIMITS.md`,
`BENCHMARK.md`, `qa-reports/QA-REPORT.md`.

`SKILL.md` est **généré** : modifier `skill-src/SKILL.template.md` ou le code, jamais le fichier produit.

## Licence
MIT (voir `LICENSE`).
