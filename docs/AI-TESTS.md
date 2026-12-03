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

## Mistral Le Chat (gratuit) — kit 3.1.0, 2026-12-03 — test réel
Test 1 (sommeil des adolescents), `SKILL.md` envoyé seul puis message de test. Le Chat a d'abord demandé quoi faire
(fichier envoyé sans message), puis a rendu un **fichier complet** de 75 Ko (moteur 3.1.0 intact, 10 diapositives).
Fichier d'origine conservé : `docs/ai-tests/2026-12-03-mistral-le-chat-gratuit/`. Message de l'IA et note utilisateur
non fournis.

| Contrôle | Résultat |
|---|---|
| Navigation, notes, sommaire, réseau, erreurs JS | OK (Chromium) ; aucune requête réseau |
| Géométrie | 1 diapositive en échec : frise « soirée type » (diapo 4), libellés SVG à 13 px dans une grande carte presque vide |
| Composition | diapo 3 : moitié droite vide (colonne vide 60 %) ; le reste est riche (KPI, barres, tableau, schéma de mécanismes, références) |
| Exactitude | sources réelles et datées (S1–S8). Vérifié : HBSC 2010, 9 251 collégiens, 9 h 26 → 7 h 55 (Santé publique France / PLoS One 2012) ; étude Arcom « Mineurs en ligne » sept. 2025 et 44 % avant 13 ans ; étude ORS Île-de-France 2020 (réseau Morphée). **Non retrouvés** dans une recherche rapide : 3 h 53 par jour (Arcom) et OR 1,60 (ORS) — à vérifier dans les rapports. Clôture « 8 endormis / 2 connectés » : état illustratif non étiqueté comme tel. |

**Constat** : meilleur résultat « sans outils » obtenu jusqu'ici (environ 7,5/10 à l'œil) : narration claire, sources,
compositions variées, motif de couverture repris en clôture. Défauts : un SVG dessiné trop large pour son bloc, une
demi-diapositive vide, un état illustratif non signalé.

## ChatGPT gratuit — SIMULATION (pas un test réel), 2026-12-03
Un parcours « sans compilateur » a été **simulé** avec un autre modèle, un script ayant assemblé les fragments : cela
ne mesure ni la limite de sortie de ChatGPT gratuit ni sa capacité à recopier le moteur. Fichiers et rapport d'origine
conservés : `docs/ai-tests/2026-12-03-chatgpt-gratuit-SIMULATION/` (`resultats.md`, captures, HTML). Ces résultats
n'entrent dans aucun tableau de compatibilité.

Ce que la simulation a révélé, puis vérifié sur les captures :
- **Réel** : libellés de schémas dessinés à la main rendus à 12–15 px (viewBox trop large pour le bloc) ; « 200 » qui
  mord sur la barre de couverture ; diapositives à moitié vides (schéma de 3 étapes dans un coin, 2–3 cartes courtes) ;
  commandes du moteur en français dans un deck anglais ; avertissements de composition calculés mais invisibles dans le Studio.
- **Faux positifs** du contrôle 3.1.0 : « 84,2 % / Score F1 », « Observer / avant de conclure », « À tester / … » —
  les boîtes typographiques se chevauchaient, pas les lettres.

**Corrections 3.2.0** : voir `CHANGELOG.md`. Rejoués sur les fichiers d'origine (`tests/test_qa_regressions.py`,
classe `TestAiTrials`) : les fausses collisions disparaissent, le « 200 » est détecté, les diapositives clairsemées
sont signalées, le Studio rédige le message de correction.

## Gemini — kit 3.2.0 (Studio tout-en-un), 2026-12-03 — test réel par l'utilisateur
Parcours complet du Studio : message préparé à l'étape 1, `SKILL.md` joint, réponse en bloc compact collée à l'étape 2.
Sujet choisi par l'utilisateur : modèle économique et rentabilité de l'EdTech Grimp, avec « leurs couleurs ».
Premier essai : 2 défauts signalés par le Studio ; message de correction recollé à Gemini ; deuxième version : aucun
défaut. Version corrigée conservée : `docs/ai-tests/2026-12-03-gemini-studio-3.2/` (premier essai non fourni).

| Contrôle | Résultat |
|---|---|
| Studio / validateur (Chromium, Firefox, WebKit) | 0 défaut sur 8 diapositives ; remplissage 53–97 %, aucune bande ou colonne vide signalée |
| Boucle de correction | 2 défauts → 0 en un aller-retour, sans aide manuelle |
| Exactitude | sources datées sur chaque diapositive ; postes non publics affichés « NC » avec explication ; données marquées « Déclaré 2026 », « Étude Grimp », « Données publiques partielles ». Vérifié : levée de 1 M€ en seed (oct. 2023, Bpifrance, Premier Étage) ; non retrouvé : participation de Sodero. |
| Couleurs | **défaut** : « leurs couleurs » demandé sans codes ; Gemini a choisi une palette indigo qui n'est pas celle de la marque |
| Avis utilisateur | « ça marche super bien », rendu très apprécié ; seul problème : les couleurs |

**Corrections** : `SKILL.md` interdit de reconstituer une charte de marque de mémoire (codes donnés ou lus sur une source
réelle, sinon palette neutre et question) ; le Studio relève les couleurs exactes sur un logo (PNG, JPG, SVG, analysé
localement) ou via un sélecteur, et précise à l'IA d'utiliser les codes tels quels.

## Claude Sonnet sans outils (agent à l'aveugle) — kit 3.2.0 en cours, 2026-12-03
Test interne du **mode compact par défaut** : un agent qui ne reçoit que `SKILL.md`, sans exécution de code ni web,
répond au message préparé par le Studio (« l'histoire du vélo en ville », bleu canard et corail). Ce n'est pas un test
utilisateur : l'agent est un modèle Anthropic, comme le développeur du kit. Fichiers : `docs/ai-tests/2026-12-03-claude-sonnet-aveugle-sans-outils/`.

| Contrôle | Résultat |
|---|---|
| Mode choisi | compact, seul (37 Ko pour 10 diapositives), message court + bloc + étapes suivantes |
| Studio | assemblé sans intervention ; 1 diapositive à corriger (contraste 4,0 des surtitres corail sur cartes sombres : palette écrite par l'IA), 2 à revoir (remplissage 25–35 %) |
| Honnêteté | aucune statistique ; dates historiques signalées « à vérifier » sur chaque diapositive concernée ; typologie présentée comme hypothèse |
| Qualité | environ 8/10 à l'œil : roue de draisienne reprise en clôture, chronologie verticale, avant/après, tableau annoté |

Ambiguïtés relevées par l'agent et corrigées dans `SKILL.md` : liste des sections du suivi à remplacer, clôture qui reprend
le motif de couverture, `accentOn`/`accentDark` à contrôler sur les surfaces sombres, variables `:root` à recopier en entier,
notes visibles dans l'exemple compact, ordre de la réponse.

## En attente
ChatGPT gratuit (test réel), Claude.ai, Copilot ; Mistral tests 2 et 3.
