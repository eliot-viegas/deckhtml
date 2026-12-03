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

## En attente
ChatGPT gratuit, Gemini, Claude.ai, Mistral ou Copilot.
