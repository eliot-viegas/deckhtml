# Changelog

## 3.5.1 — 2026-12-04
### Changé
- « Télécharger le script » produit un PDF A4 « script par personne » : une page (ou plus) par orateur, prénom en grand avec
  une barre aux couleurs de la présentation, ligne « Diapositives 1 à 4 · environ 3,2 min · sections », puis pour chaque
  diapositive son numéro, son titre et le texte à dire, séparés par des filets ; libellés dans la langue de la présentation ;
  repli par impression A4 si le navigateur ne dessine pas les pages.

## 3.5.0 — 2026-12-04
### Ajouté (Studio)
- **Oral à plusieurs** (au-dessus de l'aperçu) : prénoms des orateurs et durée totale ; le message demande à l'IA de répartir
  les diapositives en blocs équilibrés et d'écrire le texte oral de chacun dans les notes, en commençant par son prénom.
  Une fois la présentation chargée : qui présente quelles diapositives et pendant combien de temps (environ 130–140 mots/min),
  lecture de la répartition écrite par l'IA ou répartition proposée par le Studio, « Télécharger le script » (texte par
  orateur) et « Écrire les prénoms dans les notes ». Les prénoms restent dans le navigateur, sauf dans le message que vous envoyez.
- `SKILL.md` : convention des notes pour plusieurs orateurs (`Prénom — texte oral`).

## 3.4.7 — 2026-12-04
### Corrigé (Studio)
- Notes de l'orateur absentes : une seule ligne neutre (« N diapositives sans notes… ce n'est pas un défaut ») au lieu d'une
  ligne rouge par diapositive, qui laissait croire à des erreurs alors que le résumé disait « aucun défaut ».
- Présentation sans titres balisés : la liste nomme chaque diapositive par son titre visible (et non « Slide 1, Slide 2… »).
- « Aucune palette trouvée » reformulé : le style propre de la présentation est conservé.

## 3.4.6 — 2026-12-03
### Corrigé (glisser-déposer : « la zone devient rouge, je relâche, et rien »)
- L'état s'affiche juste sous la zone : « Lecture de … », puis « chargé » ou l'erreur exacte (avant, l'erreur n'apparaissait que
  plus bas, dans la carte Résultat, hors de vue).
- Si Safari ne transmet aucun fichier lisible (fichier « promis » depuis la liste des téléchargements), le Studio l'explique et
  propose de cliquer dans la zone ou de glisser depuis le Finder, au lieu de ne rien faire.
- Deuxième méthode de lecture du fichier (FileReader) si la première est refusée.

## 3.4.5 — 2026-12-03
### Corrigé (glisser-déposer, signalé dans Safari)
- Un fichier déposé à côté de la zone n'ouvre plus la présentation à la place du Studio : il est pris partout sur la page.
- Lien envoyé au lieu du fichier (liste des téléchargements de Safari), archive Web, PDF ou zip : message clair au lieu de rien.
- Plusieurs fichiers déposés : le .html est choisi ; le même fichier peut être choisi deux fois de suite ; erreurs de lecture signalées.

## 3.4.4 — 2026-12-03
### Corrigé
- Contrôle « diapositive réellement dessinée » de l'export PDF / PowerPoint : une page unie était prise pour une page dessinée
  (valeur de départ erronée), ce qui empêchait le repli vers l'impression ; publié par erreur en 3.4.3 alors qu'un test échouait.

## 3.4.3 — 2026-12-03
### Corrigé
- Export PDF / PowerPoint dans Safari (PDF vide signalé) : les variables de couleur du thème et le fond de chaque diapositive
  sont écrits directement sur l'image dessinée (Safari ne les transmettait pas), le fond est peint avant le dessin ; le repli
  par impression tient sur une page portrait comme paysage.

## 3.4.2 — 2026-12-03
### Corrigé
- PDF vide signalé par l'utilisateur : le Studio vérifie maintenant que chaque diapositive est réellement dessinée (Safari peut
  produire une image blanche sans erreur), réessaie, et sinon passe par l'impression en format paysage sans couper les
  diapositives, avec un message qui conseille Chrome, Edge ou Firefox pour un PDF direct. Même contrôle pour PowerPoint.
### Retiré (à la demande de l'utilisateur)
- Bouton « Réparer automatiquement » et export en images PNG ; restent les exports PDF et PowerPoint.

## 3.4.1 — 2026-12-03
### Corrigé
- Export PDF du Studio : fichier PDF construit directement (une page 16:9 par diapositive, 2400×1350), téléchargé sans boîte
  d'impression ; l'impression du navigateur pouvait couper des diapositives selon le format de papier. L'ancienne voie
  (impression) ne sert plus qu'en secours si le navigateur refuse le rendu en image.

## 3.4.0 — 2026-12-03
### Ajouté (Studio)
- **Palette vérifiée** : les couleurs saisies, choisies ou relevées sur un logo sont transformées par le Studio en thème complet
  (fond, texte, accent lisible, surfaces sombres…) avec les mêmes calculs de contraste que le compilateur (portage JavaScript
  testé à l'identique sur 30 palettes) ; le thème est joint au message pour l'IA, avec un aperçu « Aa ».
- **Réparer automatiquement** : libellés de schéma agrandis jusqu'à 16 px et contrastes renforcés, diapositive par diapositive ;
  un libellé qui déborderait est seulement remonté au-dessus de 14 px ou laissé tel quel : la réparation n'ajoute jamais de défaut.
- **Retouche** : modifier les textes directement dans l'aperçu (libellés de schéma par une petite fenêtre), monter, descendre
  ou supprimer une diapositive ; le fichier est reconstruit et revérifié.
- **Exports** : PDF (impression du navigateur), images PNG (2400×1350, archive .zip) et PowerPoint (.pptx : une image par
  diapositive + notes de l'orateur ; texte non modifiable dans PowerPoint). PNG et PowerPoint : Chrome, Edge, Firefox ;
  Safari bloque l'export d'images (message explicatif, l'export PDF reste disponible).

## 3.3.0 — 2026-12-03
### Ajouté
- **Transitions entre diapositives** : `<body data-transition="slide|zoom|rise|fade|none">` (DeckSpec : `options.transition`),
  surcharge par diapositive (`data-transition` / `transition`). Glissement latéral avec la diapositive sortante qui part dans le
  bon sens, zoom, montée ; jouées seulement avec le mouvement activé (jamais en mouvement réduit ni à l'impression) ; aucune
  animation au chargement ; le contrôle géométrique attend la fin de la transition.
- Studio : case « Avec transitions animées entre les diapositives » (6 langues) qui l'ajoute au message pour l'IA ; la
  transition choisie par l'IA est conservée quand le Studio répare le fichier.

## 3.2.1 — 2026-12-03
### Ajouté
- Studio en 6 langues (français, anglais, espagnol, allemand, italien, portugais) : sélecteur en haut à droite, langue du
  navigateur par défaut, `?lang=xx` dans l'adresse, choix mémorisé. Résultats, conseils et message de correction pour
  l'IA sont traduits ; la langue de la présentation reste un choix séparé.
- Studio en ligne (GitHub Pages, mis à jour à chaque version) : https://eliot-viegas.github.io/deckhtml/ ; la page ne fait aucune
  requête réseau, fichiers et logos restent dans le navigateur.

## 3.2.0 — 2026-12-03
Version issue du premier test réel dans Mistral Le Chat (gratuit) et d'une **simulation** du parcours ChatGPT gratuit
(`docs/ai-tests/`, premiers essais conservés tels quels ; la simulation n'est pas un test réel).

### Ajouté
- Moteur : les listes, rangées de cartes, tableaux et textes courts qui laissent une bande vide dans leur cellule sont
  agrandis (échelle de texte progressive) puis étirés à la cellule ; annulé si quelque chose déborde ; une carte seule
  (panneau sombre) n'est jamais étirée ; `data-fill="off"` pour désactiver.
- Moteur : les commandes du shell français sont renommées en anglais quand `lang` n'est pas le français (mode B).
- Contrôle : bandes vides et colonnes vides (> 30 %) en plus du remplissage (< 38 %), calculés dans la sonde et donc
  identiques dans le Studio et le validateur ; libellé SVG à cheval sur le bord d'une forme ; boîtes typographiques
  réduites à l'encre (fin des fausses collisions « grand chiffre / libellé »).
- Couleurs de marque : le Studio relève les codes exacts sur un logo (PNG, JPG, SVG, analysé localement) ou via un
  sélecteur ; `SKILL.md` interdit de deviner une charte de mémoire (constat du test Gemini 3.2).
- **Studio tout-en-un** : étape 1 qui rédige le message pour l'IA (sujet, couleurs, langue, précisions) et contient
  `SKILL.md`, `SKILL.txt` et `deckhtml.py` à télécharger ; ce seul fichier suffit pour partager DeckHTML.
- Frise horizontale et parcours (`stepper`) : échelle de texte adaptée à la place disponible ; exemple 03 recomposé
  (objectifs + parcours de recrutement) ; dossier « IA gratuites » produit par `scripts/package.py`.
- Studio : avertissements de composition visibles (« ! à revoir »), bouton « Copier le message de correction » qui
  rédige pour l'IA la liste des défauts avec le conseil adapté ; réponse Markdown brute acceptée (blocs ```html) ;
  langue et grammaire lues sur `<body lang class>` en mode compact.
- `SKILL.md` : mode compact par défaut sans exécution de code, format compact exact (`<title>`, `<style>`, `<body>`),
  règles de taille des SVG dessinés à la main (tableau des largeurs de blocs), règles de remplissage ; 3 nouvelles
  recettes (chronologie verticale, avant/après avec parcours, tableau annoté).

### Corrigé
- Les recettes r10–r12 (schéma conceptuel, matrice 2×2, déclaration + cartes) n'étaient pas incluses dans `SKILL.md`
  3.1.0 (expression régulière limitée à un chiffre) ; test ajouté.
- Insight : espacement valeur / libellé porté par la feuille de style (les IA retirent souvent le style en ligne).
- Frise verticale : taille de texte adaptée à la place disponible.
- En-têtes de tableau (14–15 px, capitales) traités comme des libellés, comme les surtitres.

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
