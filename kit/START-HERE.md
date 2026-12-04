# DeckHTML — start here

Professional, animated presentations from a **topic** and **colours**, with the AI you already use. You get one
`presentation.html` that opens with a double-click on any computer (Windows, Mac, Linux, Chromebook), offline.

## The simplest way
Open **`deckhtml-studio.html`** (double-click): it writes the message for your AI, gives you `SKILL.md` to attach,
then checks, repairs and downloads the presentation. This one file is enough to share DeckHTML.
Also online, nothing to install: https://eliot-viegas.github.io/deckhtml/?lang=en

## 3 steps
1. **Attach `SKILL.md`** to your AI. If it can run Python (ChatGPT, Claude, Gemini with code execution), also attach
   **`deckhtml.py`** for the best quality.
2. **Send:**
   ```
   Use DeckHTML (attached). Topic: … Colours: …
   ```
   An AI that runs Python gives you a file. A chat AI without tools (Gemini, Le Chat, Copilot, free ChatGPT…) gives you a
   **compact code block**: that is expected — it is three times shorter and rarely cut.
3. **Open `deckhtml-studio.html`**, paste the AI's answer (or drop the file), click “Vérifier” (check) then “Télécharger
   presentation.html” (download). The Studio adds the engine, checks every slide and lists what to review (✕ defect,
   ! composition). To fix: “Copier le message de correction” (copy the correction message), paste it to the AI, check again.

Several presenters? Add their first names in the box above the preview before sending the message: the AI splits the
slides and writes each person's spoken text in the notes; the Studio then shows who presents what and downloads each script.
After the AI's answer, in the Studio: **Edit text** in the preview, ↑ ↓ ✕ to reorder or delete slides, **Export** to PDF or
PowerPoint (direct export in Chrome, Edge or Firefox; if Safari cannot, the PDF goes through printing and the Studio says so).

Keys: `→`/space next · `←` previous · `N` speaker notes · `O` overview · `F` fullscreen · `H` hide controls.
PDF: the Studio's **PDF** button (one 16:9 page per slide, nothing cut). Otherwise Print → Save as PDF, margins “None”,
background graphics on (in Chrome; Safari may cut pages).

| AI | Attach | Notes |
|---|---|---|
| ChatGPT with data analysis | `SKILL.md` + `deckhtml.py` | Compiles and returns a download link. |
| ChatGPT free / no tools | `SKILL.md` | Compact block: paste it into the Studio. |
| Gemini app | `SKILL.md` | Compact block: paste it into the Studio. |
| Claude.ai | `SKILL.md` + `deckhtml.py` | With code execution Claude creates the file; or install `deckhtml-skill.zip`. |
| Le Chat, Copilot, DeepSeek, Perplexity, local models | `SKILL.md` | Always go through the Studio. |
| Coding agents (Claude Code, Cursor, Codex…) | `deckhtml-skill/` folder | Compiles, checks in a browser, fixes. |

Custom GPT / Gem: instructions in `integrations/INSTRUCTIONS-COURTES.md`, knowledge files `SKILL.md` (+ `deckhtml.py`).
DeckHTML never invents figures and sends nothing over the Internet.
