# Gate 3 — revue graphique sur captures (2026-12-03)

**Nature de la revue.** Deux passes de critique ont été confiées à un agent séparé qui n'avait reçu que le
brief, le barème de la spec 05 et les captures (planches + slides en taille réelle), sans le raisonnement du
générateur. Il s'agit du **même modèle** (Claude) : ce n'est donc **pas** une évaluation indépendante au sens
de la spec, ni une évaluation humaine. Les scores ci-dessous sont un signal interne, pas une certification.

## Scores mesurés (/100, barème spec 05)
| Deck | Passe 1 | Passe 2 | Écart |
|---|---:|---:|---:|
| 00 brief minimal — banques | 66 | 72 | +6 |
| 01 analytics — décrochage | 80 | 80 | 0 |
| 02 processus — colis (EN) | 75 | 74 | −1 |
| 03 soutenance — télétravail | 69 | 67 | −2 |
| 04 finance — festival | 75 | 77 | +2 |
| 05 pitch — Tandem (EN) | 64 | 69 | +5 |
| 06 qualitatif — droit à l'oubli | 65 | 74 | +9 |
| **Moyenne** | **70,6** | **73,3** | **+2,7** |

Cible de la spec : 85/100 par deck. **Non atteinte** (aucun deck ≥ 85 selon ce critique). Après la passe 2,
une troisième série de corrections a été appliquée (liste ci-dessous) **sans nouvelle notation** : son effet
n'est pas mesuré.

## Corrections issues de la passe 1 (moteur, bénéfice pour tout deck)
- Contenu ancré sous le titre au lieu d'être centré ; panneaux sombres à la hauteur de leur contenu.
- Échelle typographique « aérée » automatique quand le contenu est court ; avertissement `empty-space` du
  compilateur ; composition `statement` + blocs qui remplit la hauteur.
- Routage ERD évitant les entités et sans tronc partagé ; nœuds d'une même rangée à hauteur égale ;
  losange de décision « ? » au lieu du « × » BPMN.
- Frises à espacement proportionnel au temps (repli régulier si collision) ; matrice 2×2 homogène, mention
  « qualitatif » sous l'axe ; KPI alignés sur une même ligne de base même avec étiquette « Estimation ».
- Couleur « positive » reprise de la palette utilisateur (menthe, vert) ; libellés des références traduits.
- Écrans de téléphone dimensionnés à leur contenu.

## Corrections issues de la passe 2 (non re-notées)
- Sous-titres de nœuds sur 2 lignes (plus de troncature) ; libellés de concepts et du cercle central ajustés
  au mot le plus long.
- Piste de barre affichant son échelle ; couleurs par signe (`colorBySign`: `accent` ou `semantic`).
- Meilleur score d'un scorecard en couleur « positive » + marqueur ▲ (plus en couleur d'accent, qui pouvait
  signifier « négatif »).
- Contenus : nombre de systèmes cohérent avec le schéma (02), flux fintech/paiements via la couche d'API (00),
  formulation de H1 (03), maquette « résultat retiré » cohérente avec la légende (06), barres du deck 04
  colorées par signe.

## Problèmes connus restants (signalés par la passe 2, non traités)
- Composition encore répétitive (barre de sections, pastille, titre, cartes) : impression de gabarit commun.
- Pitch 05 sans slide marché/concurrence/équipe (choix délibéré : aucune donnée sourcée disponible).
- Soutenance 03 : échantillon (slide 7) et tableau (slide 6) sans visuel dédié.
- Branches « non » absentes du swimlane 02 (mentionnées dans les notes seulement).
- Planche comparative avec les références : `qa-reports/private/` (privée, exclue du ZIP).
