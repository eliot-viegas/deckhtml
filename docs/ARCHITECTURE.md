# DeckHTML 3.0 — architecture et choix techniques

## Vue d'ensemble
```
brief (sujet + couleurs)
   │  l'IA : stratégie de contenu, concept visuel, storyboard, direction artistique
   ▼
DeckSpec JSON ──► schema.py (normalisation, alias, validation sémantique avec chemins JSON)
   │
   ├─► theme.py      couleurs libres → rôles sémantiques contrôlés en contraste, grammaire de style
   ├─► layouts.py    zones (chrome, titre, corps, pied), grilles, groupes imbriqués, couvertures
   ├─► components/   26 fonctions de rendu déterministes (HTML + SVG), validateurs propres
   └─► compiler.py   assemblage autonome : shell + runtime CSS/JS + diapositives
                               │
                               ▼
                    presentation.html (aucune dépendance au visionnage)
                               │
                               ▼
   qa/validate.py + qa/geometry.js : technique, navigation, géométrie, collisions HTML/SVG/mixtes,
   masquage, contraste, tailles, animation, mouvement réduit, impression, PDF, formats, polices
```

## Arborescence
| Chemin | Rôle |
|---|---|
| `deckhtml/util.py` | échappement, balisage minimal `**accent**`, nombres localisés (identiques à `Intl.NumberFormat`, arrondi demi-supérieur), plus forts restes, PRNG déterministe, fusion d'attributs |
| `deckhtml/theme.py` | noms de couleurs FR/EN (+ modificateurs « foncé », « deep »…), dérivation des rôles, ajustement de contraste, 6 grammaires |
| `deckhtml/schema.py` | normalisation (blocs plats ou `data`, alias, contrat illustratif `chart-with-insight`), validation |
| `deckhtml/components/` | `charts.py`, `population.py`, `diagrams.py`, `content.py` ; registre et API dans `base.py` |
| `deckhtml/layouts.py` | compositions `cover`, `closing`, `section`, `statement`, `content`, `references` |
| `deckhtml/runtime/` | `engine.css`, `engine.js`, `shell.html` — **source unique** du moteur (embarqué dans SKILL.md) |
| `deckhtml/qa/` | validateur navigateur, sonde géométrique, rendu des captures |
| `deckhtml/skillbuild.py` | génère SKILL.md, `skill/deckhtml/`, `schemas/deck.schema.json` |
| `skill-src/SKILL.template.md` | instructions du skill (seul texte édité à la main) |
| `examples/specs/*.json` | DeckSpecs des démonstrations ; `examples/html/` = sorties compilées |
| `tests/` | `test_compiler.py` (sans navigateur), `test_qa_regressions.py` (Playwright) |
| `scripts/` | `qa_all.py`, `check_standalone_skill.py`, `package.py` |

## API de composant
`render(data, ctx) -> Rendered(markup, warnings, metrics)` où `ctx` porte `slide_id`, `w`, `h` (zone accordée
par la mise en page, en pixels du canevas), `variant`, `theme`, `lang`, `delay`. Chaque composant déclare un
`Spec` (famille, variantes, documentation, limites, exemple, `numeric`) et un validateur
`check(data, path) -> [Issue]`. Les SVG utilisent des unités = pixels du canevas, des identifiants préfixés par
diapositive/bloc et des primitives de mouvement connues (`m-rev`, `m-fade`, `m-pop`, `m-gx`, `m-gy`, `m-draw`,
`m-state`). Aucune position au pixel n'est fournie par le modèle : les diagrammes utilisent une grille logique
(`col`/`row`) ou une disposition automatique en couches ; les arêtes sont routées orthogonalement en évitant les nœuds.

## Contrat d'exécution conservé depuis la V2.4
`#stage > .slide`, `.active`, `aria-label`, `.speaker-notes`, contrôles `#prev #next #counter #overviewBtn
#notesBtn #full #hide #recover`, panneaux `#notesPanel #overview`, marqueurs `<!-- DECK_SLIDES -->`,
`window.DeckHTML.{show, fit, index, count}`. Ajouts : `finish()`, `restart()`, `version`, compteurs `data-to`,
`?slide=`, `#/n`, `?clean=1`, `?motion=0`, masquage automatique des commandes après inactivité.

## Choix documentés (écarts par rapport aux propositions)
- **Python stdlib pour le compilateur** (proposé dans 03) : zéro installation pour compiler, compatible 3.9–3.14
  (testé). Playwright, PyMuPDF, Pillow et jsonschema ne servent qu'à la QA.
- **Validation sémantique en Python + JSON Schema exporté** : le schéma décrit la structure pour les outils
  externes ; les règles inexprimables en schéma (sommes, références, statut de preuve, cardinalités) sont dans
  `schema.py` et les validateurs de composants. Les deux sont testés sur tous les exemples.
- **Mise en page fluide** : le corps suit la hauteur réelle du titre (flexbox) ; l'estimation de lignes ne sert
  qu'à dimensionner les SVG, qui s'adaptent ensuite (`preserveAspectRatio`). Aucune collision possible titre/corps
  selon la police.
- **Polices système** (Inter si installée, sinon SF/Segoe/Roboto) : aucune police téléchargée ni redistribuée.
  La variation est contrôlée par le stress test de polices du validateur.
- **Mode autonome par recettes compilées** : SKILL.md embarque le runtime exact et des recettes produites par
  le compilateur (et non un second moteur JavaScript), pour éviter deux implémentations divergentes. Un test
  reconstruit un deck uniquement depuis SKILL.md et le valide dans un navigateur.
- **Taille minimale du texte** : 14 px échoue, 14–16 px est signalé hors rôles autorisés (chrome, sources,
  libellés de pastilles). Les légendes de 10–12 px des références n'ont pas été reproduites.
- **Arrondi** : demi-supérieur (comme `Intl.NumberFormat`), pour que les métriques recalculées et les valeurs
  saisies coïncident (ex. 88,25 → 88,3).
