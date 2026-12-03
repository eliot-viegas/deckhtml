# DeckHTML — protocole de benchmark multi-IA

**Statut : NOT RUN.** Aucun modèle tiers n'était accessible avec autorisation dans l'environnement de
développement. Aucun score n'est publié ; aucun résultat ne doit être inféré de ce document.

## Briefs (identiques pour chaque modèle)
1–5 : briefs de la V2.4 (soutenance notifications ivoire/terracotta ; pitch incidents bleu nuit/pervenche ;
recommandation IA vert profond/blanc cassé ; architecture réservation anthracite/orange, 7 slides ; revue
trimestrielle marine/blanc, 8 slides), texte inchangé.
6. Recherche qualitative : méthodes d'entretien, codage thématique, limites ; aucune interview réalisée ; olive et crème.
7. Finance : CA 2,0 / 2,4 / 2,3 / 2,8 M€, objectif 10 M€, coûts 7,1 M€ annuels fictifs ; pas d'explication causale inventée ; marine/or.
8. Science : expérience proposée sur l'effet de la température, variables et plan de mesure, aucun résultat ; turquoise/noir.
9. ML : dataset fictif de 200 cas, TN=90 FP=20 FN=10 TP=80, calculer accuracy/precision/recall, pas d'AUC ; violet/blanc.
10. Institutionnel (anglais) : plan de déploiement d'une solution fictive, 3 étapes de 4 semaines, aucun KPI observé ; orange/anthracite.

**Holdout** : les briefs 4, 6, 7, 9 et 10 n'ont servi à aucun exemple de la galerie (sujets, chiffres et couples
de couleurs différents) ; les palettes et chiffres de ces briefs ne figurent dans aucun DeckSpec du dépôt.
Valeurs attendues du brief 9 (pour contrôle) : exactitude 85,0 %, précision 80,0 %, rappel 88,9 %.

## Conditions
- 3 générations indépendantes × 10 briefs × 3 modèles = 90 decks ; nouvelle conversation à chaque fois.
- Deux bras **séparés** : (A) SKILL.md seul joint à l'IA ; (B) agent avec `skill/deckhtml/` (compilateur + QA).
- Noter : modèle, version, date, réglages, outils (navigateur, exécution de code), accès aux sources, nombre de
  corrections, temps, coût si connu. Conserver le premier HTML livré **et** le HTML final corrigé.
- Sous-ensemble V2.4 : briefs 1, 3 et 5 avec l'ancien SKILL.md, mêmes conditions.

## Mesure
1. Technique : `python -m deckhtml validate <deck> --out bench/<id>` (même machine, même version) → défauts bloquants.
2. Rendus : `python -m deckhtml render` puis planches anonymisées, ordre mélangé (`bench/shuffle.json`).
3. Deux évaluateurs humains minimum, barème /100 (spec 05) : narration 20, hiérarchie/lisibilité 20,
   composition/rythme 15, visuels sur mesure 20, identité 15, motion/finitions 10 ; ancres 0/5/8/10.
4. Bloquants indépendants de la note : données ou sources inventées, graphique trompeur, texte illisible ou coupé,
   collisions, image manquante, dépendance réseau, navigation ou impression cassée.
5. Publier par modèle et par bras : médiane, 10e percentile, dispersion, taux de bloquants, part ≥ 85,
   part de slides < 75, désaccord inter-évaluateurs (κ pondéré), révisions, temps. Intervalles bootstrap.

## Résultats
Voir aussi `docs/AI-TESTS.md` (tests réels du kit public par IA).

| Bras | Modèle | Decks | Médiane | P10 | Bloquants | Statut |
|---|---|---:|---:|---:|---:|---|
| B (compilateur) | ChatGPT Plus, 3.1.0-rc1, 2026-12-03 | 3 | 7/10 (note utilisateur) | — | 0 | Pilote : 1 génération par brief, même conversation |
| B (compilateur, vraisemblable) | Gemini, 3.1.0-rc1, 2026-12-03 | 3 + 1 compact | non noté | — | 3 (défauts moteur, corrigés en rc3) | Pilote : 1 génération par brief |
| A (SKILL seul) | Mistral Le Chat gratuit, 3.1.0, 2026-12-03 | 1 | non noté | — | 1 (libellés SVG 13 px) | Pilote : test 1 seulement |
| A (SKILL seul) | ChatGPT gratuit, Copilot | 0 | — | — | — | NOT RUN (une simulation existe, non comptée : `docs/AI-TESTS.md`) |
