# bulk-download-scripts

## Syfte

Samling skript för att ladda ner webbsidor, PDF:er, transkript och metadata från olika källor — YouTube, webb, RSS och speciallösningar — som underlag för forskning.

---

## Skript

| Skript | Syfte | Status |
| --- | --- | --- |
| `yt-fetch.py` | Ladda ner metadata och transkript från YouTube-kanaler/-spellistor till DOCX | Klar |

---

## Installation

```bash
python -m venv .venv
source .venv/Scripts/activate  # Git Bash på Windows
pip install -r requirements.txt
```

---

## Användning

### yt-fetch.py

Laddar ner metadata och transkript (ej videofiler) från en YouTube-kanal eller spellista och sparar varje video som ett Word-dokument.

```bash
# En kanal eller spellista
python yt-fetch.py <youtube-url-eller-id>

# Bygg om redan nedladdade filer
python yt-fetch.py <youtube-url-eller-id> --rebuild
```

Utdatafilerna namnges `kanal-ÅÅÅÅ-MM-DD-titel.docx` och sparas i aktuell mapp.

---

## Beroenden

- [`yt-dlp`](https://github.com/yt-dlp/yt-dlp) – YouTube-metadata och transkript
- [`python-docx`](https://python-docx.readthedocs.io/) – Word-dokumentgenerering
