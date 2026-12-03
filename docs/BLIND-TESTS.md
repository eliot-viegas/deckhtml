# Tests d'utilisabilité à l'aveugle du kit public (2026-12-03)

Deux agents vierges (Claude, même famille de modèle que le développeur : **ce n'est pas un test ChatGPT/Gemini**)
ont reçu uniquement les fichiers publics, dans un dossier isolé, et un brief minimal. Aucun accès au dépôt.

| Test | Fichiers | Brief | Résultat |
|---|---|---|---|
| IA de discussion sans code (mode B) | `SKILL.md` | « réseaux sociaux et sommeil des adolescents ; vert sapin et jaune moutarde » | 10 diapositives, ~77 Ko ; validateur : **0 échec** ; moteur JS recopié **à l'identique** ; ~9 min |
| IA avec Python (mode A) | `SKILL.md` + `deckhtml.py` | « cafés et gaspillage alimentaire ; terracotta et crème ; 8 min » | 9 diapositives ; 2 passes de compilation ; validateur : **0 échec** ; ~3 min |

## Retours des agents et corrections apportées
| Retour | Correction |
|---|---|
| Recopier ~33 Ko de moteur coûte beaucoup de sortie à une IA de chat | **Mode compact** : l'IA ne donne que la palette et les diapositives ; le Studio ajoute le moteur officiel |
| Le Studio n'est pas fourni si l'on ne joint que SKILL.md | Kit public : `SKILL.md` + `deckhtml-studio.html` + `deckhtml.py` + guides |
| Champs inconnus ou mal typés ignorés silencieusement (`active: 0`) | Champs déclarés par composant : type vérifié (erreur), champ inconnu signalé (avertissement) ; liste complète dans SKILL.md |
| Libellé « bas » de l'axe vertical de la matrice 2×2 jamais dessiné | Corrigé |
| Shell avec titre « Recettes » et classe de style figée | Marqueurs explicites `PRESENTATION TITLE` et commentaire des 6 grammaires |
| Pas de recette pour frise, schéma conceptuel, matrice 2×2 | 4 recettes qualitatives ajoutées |
| Nom fictif « Prénom Nom » sur la couverture | Règle : aucun espace réservé ; champ omis si l'auteur est inconnu |
| Citer une référence de mémoire ? | Règle : seulement si certaine, marquée « à vérifier » ; jamais de statistique de mémoire |
| Porte qualité impossible sans navigateur | Livrer avec « rendu non vérifié » et renvoyer vers le Studio, qui fait les contrôles |
| Messages du compilateur en français | Inchangé (lisibles par les IA) ; résumé bilingue « avertissement(s) / warning(s) » |

## Non testé
ChatGPT, Gemini, Mistral, Copilot et les modèles locaux n'ont pas été testés : aucun accès depuis cet environnement.
Protocole prêt : `kit/TESTER-AVEC-UNE-IA.md`.
