# Limites connues et travaux non réalisés

## Non vérifié dans cet environnement (macOS arm64)
- **Windows, Linux, iOS, Android, Safari natif** : aucun appareil réel. WebKit de Playwright n'est pas Safari.
  La CI (`.github/workflows/qa.yml`) couvre Linux/Windows/macOS × Chromium/Firefox/WebKit mais **n'a pas été
  exécutée** ici.
- **Benchmark multi-IA** (Claude, GPT, Gemini) : aucun accès autorisé aux autres modèles depuis cette session ;
  aucun score n'est publié. Voir `BENCHMARK.md` (protocole prêt, 10 briefs dont 5 tenus hors galerie).
- **Évaluation humaine en aveugle** : non réalisée. Les décisions esthétiques ont été prises sur captures par
  l'agent qui a produit les decks ; ce n'est pas une évaluation indépendante.
- **Impression depuis Firefox/WebKit** : la génération PDF automatique n'existe que dans Chromium.
- **Visionneuses de fichiers** (aperçu macOS, messageries) qui n'exécutent pas JavaScript : la première
  diapositive s'affiche, la navigation non ; l'impression montre tout.

## Qualité graphique : cible non atteinte
La revue sur captures (même modèle, non indépendante) donne 67–80/100 par deck (moyenne 73,3) contre une
cible de 85. Détails, corrections appliquées et défauts restants : `docs/VISUAL-REVIEW.md`.

## Limites du produit
- La qualité subjective n'est garantie ni par le compilateur ni par SKILL.md : le modèle choisit le récit et
  les compositions. Les contrôles détectent des défauts mesurables, pas un manque de pertinence.
- Heuristiques du validateur : les collisions sont calculées sur des rectangles ; le contraste sur image ou
  dégradé est renvoyé en revue manuelle ; des faux positifs restent possibles (annoter `data-overlap-reason`).
- Le mode « SKILL.md seul » dépend de la capacité du modèle à recopier fidèlement ~30 Ko de runtime ; un modèle
  à sortie limitée peut tronquer le fichier. Le mode agent (compilateur) est recommandé.
- Disposition des diagrammes : grille logique et routage orthogonal ; pas de solveur de croisements optimal.
  Au-delà de ~16 nœuds, scinder (vue d'ensemble + zoom). Le routage avertit quand une arête traverse un nœud.
- Polices système : métriques différentes selon l'OS. Aucune police n'est embarquée (pas de fichier sous licence
  fourni) ; `theme.font` n'accepte que `sans`/`serif`.
- Pas d'éditeur WYSIWYG, pas d'export PPTX, pas d'application web (P2 non commencé, conformément aux priorités).
- Le texte des démonstrations est rédigé par l'agent ; les chiffres sont fictifs ou synthétiques et étiquetés.
  Les seules références réelles (textes juridiques européens et français) sont citées avec leur numéro.

## Références privées
Les deux présentations de référence fournies contiennent des données nominatives : elles ne sont ni copiées dans le dépôt,
ni dans le ZIP, ni dans SKILL.md. La planche comparative interne est générée hors distribution
(`qa-reports/private/`, exclu du packaging).
