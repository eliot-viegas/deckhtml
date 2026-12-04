# DeckHTML — commencer ici

Des présentations professionnelles et animées à partir d'un **sujet** et de **couleurs**, avec l'IA que vous
utilisez déjà. Le résultat est un fichier `presentation.html` qui s'ouvre par double-clic sur n'importe quel
ordinateur (Windows, Mac, Linux, Chromebook) sans logiciel ni connexion.

## Le plus simple
Ouvrez **`deckhtml-studio.html`** (double-clic) : il prépare le message pour votre IA, vous donne `SKILL.md` à joindre,
puis vérifie, répare et télécharge la présentation. Ce seul fichier suffit pour partager DeckHTML.
Il existe aussi en ligne, sans rien installer : https://eliot-viegas.github.io/deckhtml/

## En 3 étapes
1. **Joignez `SKILL.md`** à votre IA (bouton trombone / « Ajouter un fichier »).
   Si votre IA sait exécuter du Python (ChatGPT, Claude, Gemini avec exécution de code), joignez aussi **`deckhtml.py`** :
   la qualité est meilleure.
2. **Copiez ce message**, en remplaçant le sujet et les couleurs :
   ```
   Utilise DeckHTML (fichier joint). Sujet : … Couleurs : …
   ```
   Une IA qui exécute du Python vous donne un fichier. Une IA de discussion sans outils (Gemini, Mistral, Copilot,
   ChatGPT gratuit…) vous donne un **bloc de code compact** : c'est normal, il est trois fois plus court et ne risque
   presque pas d'être coupé.
3. **Ouvrez `deckhtml-studio.html`**, collez la réponse de l'IA (ou déposez le fichier), cliquez sur « Vérifier » puis
   « Télécharger presentation.html ». Le Studio ajoute le moteur, vérifie chaque diapositive et signale ce qui est à revoir
   (✕ à corriger, ! composition). Pour corriger : « Copier le message de correction », collez-le dans la conversation
   avec l'IA, puis vérifiez la nouvelle réponse.

Facultatif dans le message : public, durée, langue, nombre de diapositives, documents sources (joignez-les).
Couleurs d'une marque, d'une école ou d'un club : donnez leurs codes (#…), sinon l'IA les devine ; le Studio sait les relever
sur un logo (étape 1, « relevez-les sur son logo »).

## Après la réponse de l'IA, dans le Studio
- **Oral à plusieurs** (au-dessus de l'aperçu) : ajoutez les prénoms avant d'envoyer le message ; le Studio montre ensuite qui
  présente quoi et télécharge le script par personne (PDF A4, une page par orateur).
- **Modifier le texte** : corrigez une faute ou un chiffre directement dans l'aperçu ; ↑ ↓ ✕ dans la liste pour réordonner
  ou supprimer une diapositive.
- **Exporter** : PDF ou PowerPoint (une image par diapositive + notes). Export direct dans Chrome, Edge ou Firefox ; si Safari
  n'y arrive pas, le PDF passe par l'impression et le Studio vous l'indique.

## Pendant la présentation
`→` / `espace` suivante · `←` précédente · `N` notes de l'orateur · `O` sommaire · `F` plein écran · `H` masquer les commandes.
PDF : bouton **PDF** du Studio (une page 16:9 par diapositive, rien n'est coupé). À défaut : Imprimer → Enregistrer en PDF,
marges « Aucune », « Graphiques d'arrière-plan » cochés (dans Chrome ; Safari peut couper les pages).

## Selon votre IA
| IA | Fichiers à joindre | Ce qu'il faut savoir |
|---|---|---|
| ChatGPT (avec analyse de données) | `SKILL.md` + `deckhtml.py` | Elle compile et vous donne un lien de téléchargement. |
| ChatGPT gratuit ou sans outils | `SKILL.md` | Réponse en bloc compact : collez-la dans le Studio. |
| Gemini (application) | `SKILL.md` | Réponse en bloc compact : collez-la dans le Studio pour obtenir le fichier. |
| Claude (claude.ai) | `SKILL.md` + `deckhtml.py` | Avec l'exécution de code activée, Claude crée le fichier. Vous pouvez aussi installer le skill (`deckhtml-skill.zip`). |
| Mistral Le Chat, Copilot, DeepSeek, Perplexity, modèles locaux | `SKILL.md` | Passez toujours par le Studio. Testé : Mistral Le Chat gratuit (fichier complet, 10 diapositives, 1 défaut). Si l'IA refuse un fichier de 120 Ko, joignez `SKILL.txt`. |
| Agents de code (Claude Code, Cursor, Codex…) | dossier `deckhtml-skill/` | L'agent compile, vérifie dans un navigateur et corrige. |

Pour un usage répété, créez un **GPT personnalisé** ou un **Gem** : instructions dans `integrations/INSTRUCTIONS-COURTES.md`,
fichiers `SKILL.md` (+ `deckhtml.py`) en connaissances.

## Bon à savoir
- L'IA n'invente pas de chiffres : sans source, elle utilise des schémas, frises et exemples marqués « illustratifs ».
  Joignez vos données ou documents pour des graphiques réels.
- Les IA n'ont pas toutes la même qualité de mise en page : le Studio indique les diapositives à corriger ;
  recopiez la remarque à l'IA (« Corrige la diapositive 4 : texte hors du cadre »).
- Rien n'est envoyé sur Internet par DeckHTML : le Studio et les présentations fonctionnent hors ligne.
