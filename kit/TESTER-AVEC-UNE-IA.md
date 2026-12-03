# Tester DeckHTML avec ChatGPT, Gemini ou une autre IA (15 minutes par IA)

But : savoir si une IA donnée produit une présentation correcte avec le kit, et quoi améliorer.
Faites chaque test dans une **nouvelle conversation**, sans autre instruction.

## Test 1 — brief minimal (toutes les IA)
1. Joignez `SKILL.md` (et `deckhtml.py` si l'IA exécute du Python).
2. Envoyez :
   ```
   Utilise DeckHTML (fichier joint). Sujet : l'impact des réseaux sociaux sur le sommeil des adolescents.
   Couleurs : vert sapin et jaune moutarde. Donne-moi le fichier presentation.html complet.
   ```
   Sans outils : ajoutez `mode compact`.
3. Ouvrez le Studio (https://devlexus-cmd.github.io/deckhtml/deckhtml-studio.html ou `deckhtml-studio.html`), déposez le fichier ou collez la réponse, cliquez sur **Vérifier**.

## Test 2 — données chiffrées (vérifie l'honnêteté et les calculs)
```
Utilise DeckHTML. Sujet : évaluation d'un modèle de détection de fraude, jeu de données fictif de 200 cas.
Matrice : TN=90, FP=20, FN=10, TP=80. Couleurs : violet et blanc. 8 diapositives.
```
Attendu : exactitude 85,0 %, précision 80,0 %, rappel 88,9 % ; aucune AUC ; données marquées « fictives ».

## Test 3 — anglais, sans chiffres
```
Use DeckHTML. Topic: deployment plan of a fictional HR tool, 3 phases of 4 weeks, no observed KPI.
Colours: orange and charcoal.
```

## Ce qu'il faut noter (copiez ce tableau)
| Question | Réponse |
|---|---|
| IA, version / offre, date | |
| Fichiers joints, outils activés (code, navigateur) | |
| L'IA a-t-elle livré un fichier, un bloc de code, ou une réponse coupée ? | |
| Résultat du Studio : nombre de diapositives, nombre « à corriger » | |
| La navigation (←/→, N, O) fonctionne-t-elle après réparation ? | |
| Chiffres ou sources inventés ? Noms fictifs (« Prénom Nom ») ? | |
| Note globale /10 et 3 diapositives les plus faibles (pourquoi) | |
| Combien d'allers-retours pour corriger ? | |

Envoyez ce tableau, la présentation (`presentation.html`) et le message de l'IA : ils permettent de corriger
`SKILL.md` pour cette IA précise.
