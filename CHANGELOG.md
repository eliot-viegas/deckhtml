# Changelog

## 3.1.0 — 2026-12-03
Version issue des premiers tests réels dans ChatGPT Plus et Gemini (`docs/AI-TESTS.md`).

### Ajouté
- `deckhtml.py` : compilateur en un seul fichier (Python 3.9+, sans installation) pour les IA qui exécutent du code.
- `deckhtml-studio.html` : vérification et réparation hors ligne d'une présentation produite par n'importe quelle IA.
- Mode compact (palette + diapositives seulement, assemblées par le Studio).
- Kit public : guides FR/EN, instructions pour GPT personnalisé / Gem, protocole de test par IA, skill installable.
- Champs déclarés pour chaque composant : type vérifié, champ inconnu signalé, référence complète dans `SKILL.md`.
- Validateur : mesure du remplissage réel de la zone de contenu ; avertissement de composition répétée.
- 4 recettes qualitatives (frise, schéma conceptuel, matrice 2×2, déclaration + cartes).

### Corrigé
- Validateur : repli quand l'ouverture `file://` est bloquée (bug trouvé par ChatGPT).
- Contrastes : cartes sombres en variante `flat`/`top`, texte grisé des lignes de tableau surlignées (trouvés par Gemini).
- Libellé « bas » de l'axe vertical de la matrice 2×2 ; grands titres collés au bord ; libellés secondaires agrandis.

## 3.0.0 — 2026-12-03
Refonte complète depuis la V2.4 (moteur unique + recettes Markdown) vers un compilateur à composants.

### Ajouté
- **Contrat DeckSpec 1.0** (`schemas/deck.schema.json` généré) et validation sémantique avec chemins JSON,
  identifiant de diapositive, type, sévérité et suggestion : cardinalités, nombres non finis, références de
  sources, IDs dupliqués, HTML hostile, statut de preuve des données chiffrées, densité, rythme du deck.
- **Compilateur stdlib** `python -m deckhtml` : `compile`, `check`, `validate`, `render`, `components`,
  `gallery`, `build-examples`, `build-skill`. Sortie déterministe (octet pour octet).
- **Bibliothèque de 26 composants / 53 variantes**, dont les 12 familles P0 (couverture et clôture narratives
  en layouts ; KPI, barres, comparaison de modèles, population/waffle, matrice de confusion, validation croisée,
  architecture/flux, ERD, tableau analytique, recommandations) et des extensions P1 : courbe, waterfall,
  entonnoir, frise, matrice 2×2, schéma conceptuel, Gantt, parcours, insight, cartes, points, texte, citation,
  maquettes téléphone/navigateur, image sourcée, SVG libre assaini.
- **Système de direction artistique** : couleurs en langage naturel FR/EN (+ « foncé », « deep »…), rôles
  sémantiques ajustés en contraste, identité de la couleur profonde, accent lisible, 6 grammaires
  (conseil, académique, technique, produit, finance, éditorial).
- **Motion** : primitives `reveal/fade/pop/grow-x/grow-y/draw/count-up/population-state`, délais bornés,
  redémarrage à la revisite, état final immédiat en mouvement réduit et en impression, compteurs qui finissent
  sur la valeur formatée exacte.
- **Runtime** : commandes masquées automatiquement après inactivité, `#/n`, `?motion=0`, `finish()`,
  `restart()`, sommaire par sections, touches 1–9 et R.
- **QA navigateur** : géométrie, collisions HTML/SVG/mixtes, texte masqué, contraste calculé, tailles
  minimales, débordements, compteurs, durée des animations, revisite, mouvement réduit, impression, PDF
  (pages, pages blanches, titres), 8 formats, stress de polices, réseau, erreurs JS ; rapport JSON + Markdown.
- **Régressions** : 12 défauts négatifs (dont texte masqué, contraste, compteur faux, dépendance réseau,
  impression incomplète, payload hostile) avec cas sains de contrôle.
- **SKILL.md généré** + dossier `skill/deckhtml/` identiques ; preuve automatisée du mode « SKILL.md seul ».
- **8 HTML de démonstration** : brief minimal, analytics, processus/ERD, soutenance, finance, pitch, droit, galerie.

- Revue graphique sur captures en deux passes et corrections : contenu ancré sous le titre, échelle
  « aérée », avertissement `empty-space`, frises proportionnelles, routage ERD sans chevauchement,
  `colorBySign`, couleur positive issue de la palette (voir `docs/VISUAL-REVIEW.md`).

### Modifié
- Canvas, contrôles et API `window.DeckHTML` conservés ; CSS et JS réécrits.
- Corps des diapositives en flux sous le titre réel (plus de chevauchement selon la police).
- Arrondi demi-supérieur aligné sur `Intl.NumberFormat`.

### Retiré
- `make_demo.py`, `make_examples.py` (exemples codés à la main) : remplacés par des DeckSpecs compilés.
