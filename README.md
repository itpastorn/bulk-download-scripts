# bulk-download-scripts

## Syfte

Samling skript för att ladda ner webbsidor, PDF:er, transkript och metadata från olika källor — YouTube, webb, RSS och speciallösningar — som underlag för forskning.

---

## Skript

| Skript | Syfte | Status |
| --- | --- | --- |
| `dl-youtube-data.py` | Ladda ner metadata och transkript från YouTube-kanaler/-spellistor till DOCX | Klar |
| `dl-files-from-list-page.py` | Ladda ner alla PDF:er länkade från en webbsida; sparar manifest i JSON | Klar |

---

## Installation

```bash
python -m venv .venv
source .venv/Scripts/activate  # Git Bash på Windows
pip install -r requirements.txt
```

---

## Användning

### dl-youtube-data.py

Laddar ner metadata och transkript (ej videofiler) från en YouTube-kanal eller spellista och sparar varje video som ett Word-dokument.

```bash
# En kanal eller spellista
python dl-youtube-data.py <url>

# Bygg om redan nedladdade filer
python dl-youtube-data.py <url> --rebuild

# Visa vad som skulle laddas ner utan att ladda ner
python dl-youtube-data.py <url> --dry-run

# Hoppa över videos utan transkript
python dl-youtube-data.py <url> --require-transcripts

# Bara ett specifikt år
python dl-youtube-data.py <url> --date 2023

# Ett intervall av år (från och med, till och med)
python dl-youtube-data.py <url> --date 2020-2023
```

Utdatafilerna namnges `kanal-ÅÅÅÅ-MM-DD-titel.docx` och sparas i `output/`.

---

### dl-files-from-list-page.py

Hämtar en webbsida, extraherar alla PDF-länkar och laddar ner dem. Organiserar filer i undermappar per år och skriver ett `manifest.json` med resultat.

```bash
# Standardkälla (New Wine Magazine)
python dl-files-from-list-page.py

# Annan sida
python dl-files-from-list-page.py --base-url <url>

# Ange utdatakatalog och paus mellan nedladdningar
python dl-files-from-list-page.py --out mina-pdfer --sleep 0.5

# Visa vad som skulle laddas ner utan att ladda ner
python dl-files-from-list-page.py --dry-run
```

Utdatafilerna sparas i `<out>/<år>/` med originalfilnamn från URL:en.

---

## Beroenden

- [`yt-dlp`](https://github.com/yt-dlp/yt-dlp) – YouTube-metadata och transkript
- [`python-docx`](https://python-docx.readthedocs.io/) – Word-dokumentgenerering
- [`requests`](https://docs.python-requests.org/) – HTTP-nedladdningar
- [`beautifulsoup4`](https://www.crummy.com/software/BeautifulSoup/) – HTML-parsning
