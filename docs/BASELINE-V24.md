# Étape 0 — baseline V2.4 rejouée (2026-12-03)

Environnement : macOS 26.2 arm64, Python 3.14.5, Playwright 1.65.3, Chromium 159.0.8154.6, Firefox 159.0,
WebKit 27.2. Fichiers ouverts en `file://` hors ligne (le repli `set_content` n'a pas été nécessaire).
Commande : `python validate.py <deck> --browser <b> --expected <n> --out baseline/<deck>-<b>` (validateur V2.4 inchangé).

| Deck V2.4 | Chromium | Firefox | WebKit |
|---|---|---|---|
| demo.html (9) | PASS 45 / 0 échec | PASS 44 / 0 | PASS 44 / 0 |
| examples/soutenance.html (5) | PASS 41 / 0 | PASS 40 / 0 | PASS 40 / 0 |
| examples/pitch.html (5) | PASS 41 / 0 | PASS 40 / 0 | PASS 40 / 0 |

Régressions `test_validator.py` : 5/5 (base saine, collision HTML, hors cadre, clipping, collision SVG).
PDF Firefox/WebKit : NOT RUN (API Chromium uniquement), comme dans le rapport historique.

Différences avec le rapport historique (Linux) : Firefox, WebKit et `file://` étaient bloqués en 2.4 ; ils ont pu
être exécutés ici. Les résultats ci-dessus sont **nouveaux** et ne reprennent pas les chiffres historiques.

## Constat qualitatif (captures `gallery.png` V2.4 et rendus des références)
La V2.4 est techniquement saine mais visuellement en retrait des deux présentations de référence (privées) : beaucoup de
diapositives de texte, des graphiques rares et petits, de grandes zones vides, un seul moteur de mise en page
sans composants de preuve (pas de population, matrice, ERD, validation croisée, maquette…). C'est ce qui a
motivé le remplacement des exemples codés à la main par un compilateur à composants.
