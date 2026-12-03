# DeckHTML skill folder

Install this folder where your agent loads skills (e.g. `.claude/skills/deckhtml/`).
`SKILL.md` is identical to the standalone file. From this folder:

```
python -m deckhtml compile brief.json -o presentation.html
python -m deckhtml validate presentation.html --out qa   # optional, needs Playwright
```
