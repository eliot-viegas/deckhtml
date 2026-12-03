# DeckHTML — commencer ici

Des présentations professionnelles et animées à partir d'un **sujet** et de **couleurs**, avec l'IA que vous
utilisez déjà. Le résultat est un fichier `presentation.html` qui s'ouvre par double-clic sur n'importe quel
ordinateur (Windows, Mac, Linux, Chromebook) sans logiciel ni connexion.

## En 3 étapes
1. **Joignez `SKILL.md`** à votre IA (bouton trombone / « Ajouter un fichier »).
   Si votre IA sait exécuter du Python (ChatGPT, Claude, Gemini avec exécution de code), joignez aussi **`deckhtml.py`** :
   la qualité est meilleure.
2. **Copiez ce message**, en remplaçant le sujet et les couleurs :
   ```
   Utilise DeckHTML (fichier joint). Sujet : … Couleurs : …
   Donne-moi le fichier presentation.html complet.
   ```
   Avec une IA de discussion sans outils (Gemini, Mistral, Copilot, ChatGPT gratuit…), ajoutez **`mode compact`** :
   la réponse est deux fois plus courte et ne risque pas d'être coupée.
3. **Ouvrez le fichier** obtenu (double-clic). Si l'IA vous a donné du code au lieu d'un fichier, ou si quelque chose
   s'affiche mal : ouvrez le **Studio** (https://devlexus-cmd.github.io/deckhtml/deckhtml-studio.html, ou `deckhtml-studio.html` hors ligne), collez le code ou déposez le fichier, puis cliquez sur
   « Télécharger presentation.html ». Le Studio vérifie chaque diapositive et répare le moteur de navigation.

Facultatif dans le message : public, durée, langue, nombre de diapositives, documents sources (joignez-les).

## Pendant la présentation
`→` / `espace` suivante · `←` précédente · `N` notes de l'orateur · `O` sommaire · `F` plein écran · `H` masquer les commandes.
PDF : Imprimer → Enregistrer en PDF, marges « Aucune », « Graphiques d'arrière-plan » cochés.

## Selon votre IA
| IA | Fichiers à joindre | Ce qu'il faut savoir |
|---|---|---|
| ChatGPT (avec analyse de données) | `SKILL.md` + `deckhtml.py` | Elle compile et vous donne un lien de téléchargement. |
| ChatGPT gratuit ou sans outils | `SKILL.md` | Ajoutez « mode compact » et collez la réponse dans le Studio. |
| Gemini (application) | `SKILL.md` | Ajoutez « mode compact ». Collez la réponse dans le Studio pour obtenir le fichier. |
| Claude (claude.ai) | `SKILL.md` + `deckhtml.py` | Avec l'exécution de code activée, Claude crée le fichier. Vous pouvez aussi installer le skill (`deckhtml-skill.zip`). |
| Mistral Le Chat, Copilot, DeepSeek, Perplexity, modèles locaux | `SKILL.md` | Ajoutez « mode compact » ; passez toujours par le Studio. |
| Agents de code (Claude Code, Cursor, Codex…) | dossier `deckhtml-skill/` | L'agent compile, vérifie dans un navigateur et corrige. |

Pour un usage répété, créez un **GPT personnalisé** ou un **Gem** : instructions dans `integrations/INSTRUCTIONS-COURTES.md`,
fichiers `SKILL.md` (+ `deckhtml.py`) en connaissances.

## Bon à savoir
- L'IA n'invente pas de chiffres : sans source, elle utilise des schémas, frises et exemples marqués « illustratifs ».
  Joignez vos données ou documents pour des graphiques réels.
- Les IA n'ont pas toutes la même qualité de mise en page : le Studio indique les diapositives à corriger ;
  recopiez la remarque à l'IA (« Corrige la diapositive 4 : texte hors du cadre »).
- Rien n'est envoyé sur Internet par DeckHTML : le Studio et les présentations fonctionnent hors ligne.
