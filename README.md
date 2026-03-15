# bulk-download-scripts

## Syfte

Samling skript för att ladda ner webbsidor, PDF:er, transkript och metadata från olika källor — YouTube, webb, RSS och speciallösningar — som underlag för forskning.

---

## Skript

| Skript | Syfte | Status |
| --- | --- | --- |
| `yt-fetch.py` | Ladda ner metadata och transkript från YouTube-kanaler/-spellistor till DOCX | Klar |
| `download-files-from-list-page.py` | Ladda ner alla PDF:er länkade från en webbsida; sparar manifest i JSON | Klar |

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

Utdatafilerna namnges `kanal-ÅÅÅÅ-MM-DD-titel.docx` och sparas i `output/`.

---

### download-files-from-list-page.py

Hämtar en webbsida, extraherar alla PDF-länkar och laddar ner dem. Organiserar filer i undermappar per år och skriver ett `manifest.json` med resultat.

```bash
# Standardkälla (New Wine Magazine)
python download-files-from-list-page.py

# Annan sida
python download-files-from-list-page.py --base-url <url>

# Ange utdatakatalog och paus mellan nedladdningar
python download-files-from-list-page.py --out mina-pdfer --sleep 0.5

# Visa vad som skulle laddas ner utan att ladda ner
python download-files-from-list-page.py --dry-run
```

Utdatafilerna sparas i `<out>/<år>/` med originalfilnamn från URL:en.

---

## Beroenden

- [`yt-dlp`](https://github.com/yt-dlp/yt-dlp) – YouTube-metadata och transkript
- [`python-docx`](https://python-docx.readthedocs.io/) – Word-dokumentgenerering
- [`requests`](https://docs.python-requests.org/) – HTTP-nedladdningar
- [`beautifulsoup4`](https://www.crummy.com/software/BeautifulSoup/) – HTML-parsning
