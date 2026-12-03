# Tests du kit public dans les IA

Protocole : `kit/TESTER-AVEC-UNE-IA.md`. Analyse : validateur DeckHTML (Chromium complet, Firefox et WebKit en mode
rapide), captures, vérification manuelle des chiffres. Les notes /10 sont celles de l'utilisateur ou de l'IA testée,
pas une évaluation humaine indépendante.

## ChatGPT Plus (analyse de données) — kit 3.1.0-rc1, 2026-12-03
Mode A : `SKILL.md` + `deckhtml.py`. Les trois tests ont été faits **dans la même conversation** (écart au
protocole : l'IA a pu apprendre d'un test à l'autre).

| Test | Résultat | Contrôle DeckHTML (Chromium / Firefox / WebKit) | Exactitude | Note |
|---|---|---|---|---|
| 1 — sommeil des adolescents | fichier complet, 9 diapositives, 1 recompilation (avertissement `empty-space`) | 0 échec / 0 / 0 | 3 sources réelles citées avec URL ; aucun chiffre inventé | 7 |
| 2 — détection de fraude | fichier complet, 8 diapositives | 0 échec / 0 / 0 | exactitude 85,0 %, précision 80,0 %, rappel 88,9 %, spécificité 81,8 %, F1 84,2 % : **tous justes** ; pas d'AUC, avec explication | 8 |
| 3 — plan RH (anglais) | fichier complet, 8 diapositives, 1 recompilation (avertissement `rhythm`) | 0 échec / 0 / 0 | 3 × 4 semaines exact ; aucun KPI observé inventé | 7 |

**Constats** : technique et honnêteté irréprochables ; mise en page trop prévisible (schéma conceptuel ou flux de
3–4 nœuds + deux puces, répété) ; contenu qui ne remplit que 13–37 % de la zone utile sur la plupart des slides
(contre 60–100 % sur les exemples de référence) ; plusieurs libellés à 14–16 px.

**Bug trouvé par ChatGPT** : dans son bac à sable, l'ouverture `file://` est bloquée et le repli du validateur
réutilisait la page en échec (« execution context was destroyed »). Corrigé (`open_deck`, nouvelle page) et couvert
par un test de non-régression.

**Corrections 3.1.0-rc2** : mesure du remplissage réel de la zone de contenu (WARN < 38 %, étalonnée sur les
exemples) ; avertissement quand une même composition couvre ≥ 40 % des slides de contenu ; nœuds et textes plus
grands pour les petits schémas ; libellés SVG secondaires portés de 15 à 16–17 px ; règles de composition ajoutées
à `SKILL.md` ; protocole précisé (une conversation par test).

## Gemini — kit 3.1.0-rc1, 2026-12-03
Fichiers HTML complets pour les tests 1 à 3 et réponse brute en mode compact (test 1b). Les fichiers portent les
marques du compilateur rc1 (moteur identique à l'original, identifiants de composants) : Gemini a vraisemblablement
exécuté `deckhtml.py`. Message de l'IA et notes utilisateur non fournis.

| Test | Résultat | Contrôle DeckHTML (Chromium / Firefox / WebKit) | Exactitude |
|---|---|---|---|
| 1 — sommeil des adolescents | 8 diapositives, fichier complet | 1 échec ×3 : contrastes 3,99–4,39 (carte sombre « à plat ») ; titre de déclaration à 3 px du bord | aucun chiffre, aucune source inventée |
| 1b — mode compact | 30 Ko (au lieu de 65 Ko), réparé par le Studio | mêmes résultats que le test 1 : le Studio produit un fichier équivalent | idem |
| 2 — détection de fraude | 8 diapositives | 1 échec ×3 : contraste 4,12 (ligne de tableau surlignée) ; libellé d'échelle 13,2 px | 85,0 / 80,0 / 88,9 / 81,8 / 84,2 %, erreurs 15,0 %, FP 18,2 %, FN 11,1 %, VPN 90,0 % : **tous justes** ; AUC refusée avec explication |
| 3 — plan RH (anglais) | 8 diapositives | 1 échec ×3 : contrastes 3,80–4,45 (carte sombre, ligne surlignée) | aucun KPI inventé |

**Constat** : les défauts bloquants venaient **du moteur**, pas de Gemini (combinaisons non couvertes par les
exemples : carte sombre en variante `flat`/`top`, texte grisé dans une ligne de tableau mise en avant, grand titre
collé au bord). Navigation et moteur intacts dans les 4 fichiers. Mise en page du même niveau que ChatGPT : propre,
plus variée (déclaration + cartes, matrice 2×2, cycle), quelques schémas encore petits.

**Corrections 3.1.0-rc3** : fond sombre garanti pour les cartes sombres quelle que soit la variante, texte des
lignes surlignées au contraste du texte principal, marge haute des grands titres, libellé d'échelle à 16 px et sans
décimale inutile. Nouveau test de non-régression `tests/fixtures/edge_cases.json` (échoue sur rc2, passe sur rc3).

## En attente
ChatGPT gratuit (sans outils), Claude.ai, Mistral ou Copilot.
