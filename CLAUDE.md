# CLAUDE.md – bulk-download-scripts

## Projektbeskrivning

En serie skript som laddar ner webbsidor, PDF:er, transkriberingar, ljudklipp från olika källor: Vanlig webb, YouTube, RSS (text och podd) och olika speciallösningar. Dessa ska bli underlag för forskning.

## Instruktioner för AI-assistenten

### Gemensamt för alla skript

Alla skript ska ha gemensamma argument  om de betyder samma sak.

Alla bör ha dessa  alternativ:
--verbose -v
--dry-run  (implicit verbose)
--sleep -s (med lämplig default)
--out -o (default = out as a subdirectory from where the script is run)
--help -h (Förklara användning/flaggor)

### Target Environment for all scripts

- **Primary:** Windows, run via Git Bash
- **Secondary (future):** Linux (WSL or native) — code must be cross-platform
- Python 3.10+
- Dependencies managed via `requirements.txt`

Sensiitive data in shared .env
Configuration and in shared config.yaml (with sections if needed)
Same defaults when they are doing the same job - changed by user when needed = do not change back

---

## File Naming Convention

All output files must follow these normalization rules:

1. Lowercase everything
2. Convert spaces and underscores to hyphens
3. Transliterate non-ASCII characters to ASCII equivalents (e.g. å→a, ä→a, ö→o,
   accented letters → base letter)
4. Remove all characters that are not `a-z`, `0-9`, or `-`
5. Collapse consecutive hyphens into one
6. Strip leading and trailing hyphens

Never use underscores anywhere in filenames or project filenames.

---

## Special instructions for the development processes

While developing the user wishes to learn and have a measure of control. Build and test in incremental steps.

---

## Spec for new file in project: YouTube Metadata & Transcript Downloader

### Purpose

A Python command-line script that downloads metadata, descriptions, and transcripts
from a YouTube channel or playlist — without downloading video files — and saves each
video as a formatted Word document (.docx).

---

### Dependencies

- `yt-dlp` — metadata and transcript extraction
- `python-docx` — Word document generation
- No other third-party libraries unless strictly necessary

Install with:

```Bash
pip install yt-dlp python-docx
```

---

### Usage

```Bash
python yt-fetch.py <URL> [--rebuild]
```

- `<URL>` — a YouTube channel URL or playlist URL
- `--rebuild` — if set, re-download and overwrite existing files; default is to skip

---

### Output file names (in addition to the general naming  convention)

**Pattern:** `channel-name-YYYY-MM-DD-video-title.docx`

**Example:** `the-remnant-radio-2023-11-04-what-is-the-kingdom-of-god.docx`

---

### Output Directory

All `.docx` files are written to an `output/` subdirectory relative to where the
script is run. Create it if it does not exist.

---

### Word Document Structure (per video)

Each `.docx` file contains the following sections in this order:

1. **Title** — styled as Heading 1
2. **Metadata block** — plain table or labeled paragraphs:
   - Channel name
   - Upload date (YYYY-MM-DD)
   - Duration (HH:MM:SS)
   - View count
   - Tags (comma-separated)
   - Video URL
3. **Description** — preceded by a "Description" heading (Heading 2); preserve
   line breaks from the original
4. **Transcript** — preceded by a "Transcript" heading (Heading 2); each entry
   on its own line in the format:
   `[HH:MM:SS] Text of the spoken segment`

---

### Skip Logic

- On each run, check whether the output file for a given video already exists
- If it exists and `--rebuild` is NOT set: skip the video, print a message:
  `Skipping: <filename> (already exists)`
- If `--rebuild` IS set: overwrite without asking

---

### Missing Transcript Handling

If YouTube has no transcript (auto-generated or manual) for a video:

- Still create the `.docx` file with all available metadata and description
- In place of transcript content, insert this notice under the Transcript heading:

  > **WARNING: No transcript available for this video.**

- Print to terminal:
  `WARNING: No transcript found for: <video title> (<video URL>)`

---

### Error Handling

- If a single video fails (network error, private video, etc.): log the error to
  terminal, skip that video, continue with the rest
- Do not abort the entire run on a single failure
- At the end of each run, print a summary:

  ```Bash
  Done. X downloaded, Y skipped, Z warnings, W errors.
  ```

---

### Project File Naming

All files in the project follow the same hyphen-only, lowercase convention:

- `yt-fetch.py` — main script
- `requirements.txt`
- `readme.md`
- `CLAUDE.md` — this file

---

### Out of Scope

- Downloading video or audio files
- Any GUI
- Authentication / private videos
- Database storage (possible future extension, not now)
- Any output format other than .docx (possible future extension)
