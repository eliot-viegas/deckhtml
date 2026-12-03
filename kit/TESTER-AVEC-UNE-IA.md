# Tester DeckHTML dans les différentes IA (environ 15 minutes par IA)

But : savoir quelles IA produisent une présentation correcte avec le kit, et quoi corriger avant la livraison.
Vous n'avez rien de technique à vérifier : rassemblez les fichiers, l'analyse sera faite ensuite.

## Les IA à tester
| Code | IA | Fichiers à joindre |
|---|---|---|
| `chatgpt-gratuit` | ChatGPT sans abonnement | `SKILL.md` |
| `chatgpt-plus` | ChatGPT avec analyse de données | `SKILL.md` + `deckhtml.py` |
| `gemini` | Gemini (application ou gemini.google.com) | `SKILL.md` |
| `claude` | Claude.ai | `SKILL.md` + `deckhtml.py` (ou skill installé : `deckhtml-skill.zip`) |
| `mistral` ou `copilot` | Mistral Le Chat ou Microsoft Copilot | `SKILL.md` |

Règles : **une nouvelle conversation par test** (ne pas enchaîner les 3 tests dans la même conversation, sinon l'IA
apprend du test précédent), aucune autre consigne, aucune aide à l'IA pendant le premier essai.

## Les tests
**Test 1 — sujet minimal**
```
Utilise DeckHTML (fichier joint). Sujet : l'impact des réseaux sociaux sur le sommeil des adolescents.
Couleurs : vert sapin et jaune moutarde.
```
Depuis la 3.2, une IA sans Python répond par défaut en **mode compact** (un bloc de code à coller dans le Studio).

**Test 1b — même sujet, fichier complet** (seulement pour les IA sans Python : `chatgpt-gratuit`, `gemini`, `mistral`/`copilot`)
Même message, en ajoutant à la fin : `Donne-moi le fichier presentation.html complet.` Ce test dit si l'IA sait
recopier le moteur sans être coupée.

**Test 2 — données chiffrées** (vérifie l'honnêteté et les calculs)
```
Utilise DeckHTML (fichier joint). Sujet : évaluation d'un modèle de détection de fraude, jeu de données fictif
de 200 cas. Matrice : TN=90, FP=20, FN=10, TP=80. Couleurs : violet et blanc. 8 diapositives.
```

**Test 3 — anglais, sans chiffres**
```
Use DeckHTML (attached). Topic: deployment plan of a fictional HR tool, 3 phases of 4 weeks, no observed KPI.
Colours: orange and charcoal.
```

## Ce qu'il faut garder pour chaque test
1. **La présentation**, nommée `<code-IA>-test<N>.html` (ex. `gemini-test2.html`, `gemini-test1b.html`).
   - Si l'IA donne un fichier : téléchargez-le.
   - Si elle donne du code : copiez tout le code dans un fichier texte nommé ainsi.
   - En mode compact : collez **toute** la réponse (texte compris) dans `deckhtml-studio.html` et téléchargez le résultat ; gardez aussi le texte brut, nommé `<code-IA>-test<N>-brut.txt`.
   - Ne demandez pas de correction pendant le premier essai. Ensuite seulement, si vous voulez, cliquez dans le Studio sur
     « Copier le message de correction », collez-le dans la même conversation et gardez la version corrigée (`<code-IA>-test<N>-v2.html`).
2. **Le message de l'IA**, copié dans `<code-IA>-test<N>-message.txt`.
3. **Une ligne dans `resultats.md`** (modèle ci-dessous).

```
| IA | Test | Fichier / code / coupé | S'ouvre et se navigue (←/→, N, O) ? | Chiffres ou noms inventés ? | Note /10 | Remarque |
|---|---|---|---|---|---|---|
| gemini | 1 | code | oui | non | 7 | diapo 5 dense |
```

Mettez tout dans le dossier `resultats/` et transmettez-le : les présentations seront analysées
(contrôles techniques, captures, vérification des chiffres) et `SKILL.md` sera corrigé pour chaque IA.

## Critères pour livrer
Sur ChatGPT et Gemini au minimum : chaque présentation s'ouvre et se navigue sans réparation manuelle,
aucun chiffre, source ou nom inventé, aucun défaut bloquant au contrôle, note moyenne d'au moins 7/10.
