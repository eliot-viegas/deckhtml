# DeckHTML 3.1.0 — Simulation du parcours ChatGPT gratuit

**Statut : simulation, pas une exécution réelle sur ChatGPT Free.** Le modèle et le compte utilisés n’ont pas été changés. Les contenus HTML ont été rédigés selon le mode B du SKILL.md, sans deckhtml.py, sans DeckSpec, sans recherche externe. Un script a enregistré les fragments, copié le shell §8 et collecté les résultats en Chromium. Ce procédé évite de reproduire manuellement 36 Ko de moteur dans le chat : il ne teste donc ni la limite de sortie réelle, ni la capacité du modèle gratuit à recopier intégralement le moteur. Les tests sont réalisés dans la même conversation ; le test 1b reprend délibérément le storyboard du test 1 pour isoler l’assemblage Studio. Aucun essai indépendant sur le plan gratuit ni benchmark de modèles n’est revendiqué. Les messages sont des simulations et les codes correspondants sont conservés séparément.

| IA | Test | Fichier / code / coupé | S’ouvre et se navigue (←/→, N, O) ? | Chiffres ou noms inventés ? | Note /10 | Remarque |
|---|---|---|---|---|---|---|
| chatgpt-gratuit (simulé) | 1 | code complet | oui en Chromium (chargement en mémoire) | aucun chiffre ni nom inventé identifié | 6 | 1 slide signalée, couverture cohérente, diagrammes petits et espace vide. |
| chatgpt-gratuit (simulé) | 1b | code compact | oui en Chromium (chargement en mémoire) | aucun chiffre ni nom inventé identifié | 6 | 1 slide signalée, Studio assemble le fragment sans intervention manuelle; même storyboard que test 1. |
| chatgpt-gratuit (simulé) | 2 | code complet | oui en Chromium (chargement en mémoire) | aucun chiffre ni nom inventé identifié | 6,5 | 3 slides signalées, calculs corrects, couverture trop serrée et compositions aérées. |
| chatgpt-gratuit (simulé) | 3 | code complet | oui en Chromium (chargement en mémoire) | aucun chiffre ni nom inventé identifié | 6 | 2 slides signalées, petits libellés, répétitions et commandes du moteur en français. |

## Résultats techniques

32 diapositives rendues, 7 signalées par le Studio (25 non signalées), 4/4 navigation, notes et sommaire réussis. Aucun incident JavaScript ni requête HTTP(S) observé par le contrôle. Le Studio remplace le moteur pour son propre diagnostic ; la navigation et les captures des trois HTML complets ont été testées sur les originaux, et celles du test compact sur le HTML assemblé. Chromium 1600×900, animations réduites, HTML chargé en mémoire. Les tests de plein écran, PDF, animation dynamique, ouverture locale, autres navigateurs et appareils ne sont pas effectués. Notes graphiques subjectives après observation, non indépendantes. Les affirmations qualitatives du test sommeil ne sont pas sourcées ni vérifiées extérieurement.

### Détail des alertes du Studio (premiers essais conservés)

**Test 1 — 8 diapositives · 1 à corriger**
- Moteur remplacé par la version officielle 3.1.0.
- Slide 2 : Small SVG text 14.9px: Échanges; Small SVG text 14.9px: Temps repoussé; Small SVG text 14.9px: Horaire contraint
- Slide 5 : Text collision: Observer / avant de conclure; Small text 15px: Dimension; Small text 15px: Mesure envisageable; Small text 15px: Limite
- Slide 6 : Small SVG text 15.3px: SOIRÉE; Small SVG text 15.3px: Écran rangé
- Slide 8 : Small SVG text 14.9px: SOIRÉE; Small SVG text 14.9px: Écran rangé

**Test 1b — 8 diapositives · 1 à corriger**
- Moteur de navigation absent ou incomplet : moteur officiel ajouté.
- Slide 2 : Small SVG text 14.9px: Échanges; Small SVG text 14.9px: Temps repoussé; Small SVG text 14.9px: Horaire contraint
- Slide 5 : Text collision: Observer / avant de conclure; Small text 15px: Dimension; Small text 15px: Mesure envisageable; Small text 15px: Limite
- Slide 6 : Small SVG text 15.3px: SOIRÉE; Small SVG text 15.3px: Écran rangé
- Slide 8 : Small SVG text 14.9px: SOIRÉE; Small SVG text 14.9px: Écran rangé

**Test 2 — 8 diapositives · 3 à corriger**
- Moteur remplacé par la version officielle 3.1.0.
- Slide 1 : SVG label collision: 200 / cas fictifs à classifier
- Slide 4 : Text collision: 84,2 % / Score F1
- Slide 7 : Text collision: À tester / en conditions réelles

**Test 3 — 8 diapositives · 2 à corriger**
- Moteur remplacé par la version officielle 3.1.0.
- Slide 1 : SVG text below 14px (11.9px): Weeks 1–4; SVG text below 14px (11.9px): Weeks 5–8; SVG text below 14px (11.9px): Weeks 9–12; Small SVG text 14.5px: 01; Small SVG text 14.5px: 02; Small SVG text 14.5px: 03; Small SVG text 14.5px: Proposed schedule
- Slide 5 : Text collision: Gate / Go / hold
- Slide 6 : Small text 15px: Role; Small text 15px: Responsibility; Small text 15px: Decision

## Calculs du test 2
TN=90, FP=20, FN=10, TP=80, total=200. Exactitude=170/200=85 % ; précision=80/100=80 % ; rappel=80/90=88,89 % ; F1=160/190=84,21 % ; spécificité=90/110=81,82 %. Aucune AUC ou économie inventée. Test 3 : 3 × 4 = 12 semaines, pas de KPI observé.

## Recommandations à Claude
1. P0 : rendre le mode compact recommandé par défaut sur les IA sans outils. Le fragment fait environ 17 Ko contre 51 Ko pour le HTML complet ; le moteur est ajouté correctement. Ne pas promettre que la sortie ne sera jamais tronquée.
2. P0 : intégrer des marges entre les KPI et leur libellé dans la recette insight ; les collisions signalées doivent être vérifiées sur les captures (certaines peuvent être des faux positifs de boîtes typographiques).
3. P0 : dimensionner les textes SVG selon la taille finale du viewBox affiché, particulièrement en couverture.
4. P1 : utiliser réellement le champ coverage et exposer les warnings dans Studio. Le code calcule les warnings et la couverture mais l’interface affiche essentiellement les bad ; les espaces vides visibles passent donc souvent sans alerte. Évaluer aussi la surface occupée par les contenus, pas seulement la carte.
5. P1 : proposer des recettes qualitatives plus originales et denses, sans ajouter de chiffres inventés : frises verticales, situations avant/après, illustrations conceptuelles plus grandes, tableaux annotés, compositions éditoriales.
6. P1 : localisation de la coque en anglais dans le mode B direct. Le shell de la section 8 est en français même si lang est changé. En mode compact, permettre un paramètre explicite de langue et de grammaire au lieu de heuristiques.
7. P1 : vérifier l’auto-assemblage Studio en mode compact réel via le texte brut Markdown ; ici le fragment HTML a été collé sans les délimiteurs Markdown.
8. P0 pour la validation finale : réaliser les tests réels en conversations neuves sur ChatGPT Free et Gemini, sans aide ni script de reconstruction du moteur, enregistrer les messages exacts.

## Verdict
Moyenne indicative : 6,125/10, soit 6,1/10. Objectif de 7/10 et zéro défaut bloquant non atteint dans cette simulation. Les alertes ne sont pas nécessairement toutes des défauts visuellement confirmés. Ne pas publier cette simulation comme un résultat officiel du modèle gratuit.
