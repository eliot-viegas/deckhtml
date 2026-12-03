# DeckHTML — start here

Professional, animated presentations from a **topic** and **colours**, with the AI you already use. You get one
`presentation.html` that opens with a double-click on any computer (Windows, Mac, Linux, Chromebook), offline.

## 3 steps
1. **Attach `SKILL.md`** to your AI. If it can run Python (ChatGPT, Claude, Gemini with code execution), also attach
   **`deckhtml.py`** for the best quality.
2. **Send:**
   ```
   Use DeckHTML (attached). Topic: … Colours: …
   Give me the complete presentation.html file.
   ```
   With a chat AI without tools (Gemini, Le Chat, Copilot, free ChatGPT…), add **`compact mode`**: the answer is half
   as long and will not be cut.
3. **Open the file.** If you got code instead of a file, or something looks wrong, open the **Studio** (https://devlexus-cmd.github.io/deckhtml/deckhtml-studio.html, or `deckhtml-studio.html` offline),
   paste the code or drop the file, then click “Télécharger presentation.html” (download). The Studio checks every
   slide and repairs the navigation engine.

Keys: `→`/space next · `←` previous · `N` speaker notes · `O` overview · `F` fullscreen · `H` hide controls.
PDF: Print → Save as PDF, margins “None”, background graphics on.

| AI | Attach | Notes |
|---|---|---|
| ChatGPT with data analysis | `SKILL.md` + `deckhtml.py` | Compiles and returns a download link. |
| ChatGPT free / no tools | `SKILL.md` | Add “compact mode”, paste the answer into the Studio. |
| Gemini app | `SKILL.md` | Add “compact mode”, paste the answer into the Studio. |
| Claude.ai | `SKILL.md` + `deckhtml.py` | With code execution Claude creates the file; or install `deckhtml-skill.zip`. |
| Le Chat, Copilot, DeepSeek, Perplexity, local models | `SKILL.md` | Add “compact mode”; always go through the Studio. |
| Coding agents (Claude Code, Cursor, Codex…) | `deckhtml-skill/` folder | Compiles, checks in a browser, fixes. |

Custom GPT / Gem: instructions in `integrations/INSTRUCTIONS-COURTES.md`, knowledge files `SKILL.md` (+ `deckhtml.py`).
DeckHTML never invents figures and sends nothing over the Internet.
