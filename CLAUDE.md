# CLAUDE.md – bulk-download-scripts

## Projektbeskrivning

En serie skript som laddar ner webbsidor, PDF:er, transkriberingar, ljudklipp från olika källor: Vanlig webb, YouTube, RSS (text och podd) och olika speciallösningar. Dessa ska bli underlag för forskning.

Trellokort: https://trello.com/c/ZfgrZUwE/8-bulk-download-scripts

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

---

## Spec for new file in project: RSS Post Downloader & Merger

### Purpose

A Python command-line script that reads an RSS feed, fetches the full text of each
post (visiting the linked page if the feed only contains a summary), saves each post
as a Markdown file, and merges all posts into a single Markdown document for further
AI processing.

---

### Dependencies

- `feedparser` — RSS/Atom feed parsing
- `requests` — HTTP page fetching
- `beautifulsoup4` — HTML parsing and CSS-selector-based content extraction
- `html2text` — converts HTML to clean Markdown

Install with:

```bash
pip install feedparser requests beautifulsoup4 html2text
```

---

### Usage

```bash
python dl-rss-posts.py <URL> [options]
```

- `<URL>` — URL to the RSS/Atom feed
- `--selector` / `-S` — CSS selector for the main content element on linked pages,
  e.g. `article.post-content`. Optional; see *Content Extraction* below.
- `--rebuild` — re-download and overwrite existing post files; default is to skip
- `--since YYYY-MM-DD` — only fetch posts published on or after this date
- `--count N` / `-n N` — maximum number of posts to fetch (default: `10`)
- `--all` — fetch all posts with no limit; **mutually exclusive** with `--since` and
  `--count`: if combined with either, print an error and exit immediately:
  `ERROR: --all cannot be combined with --since or --count`
- `--out` / `-o` — output directory (default: `out/`)
- `--sleep` / `-s` — delay in seconds between HTTP requests (default: `1`)
- `--dry-run` — print what would be fetched without downloading anything (implies `--verbose`)
- `--verbose` / `-v` — detailed logging
- `--help` / `-h` — show usage and exit

---

### Output Directory Structure

```text
out/
  <feed-slug>/
    posts/
      YYYY-MM-DD-post-title.md   ← one file per post
    merged.md                     ← all posts concatenated
```

`<feed-slug>` is derived from the feed title using the project file naming convention
(lowercase, hyphens only, ASCII). If no feed title is available, derive from the
host name of the feed URL.

---

### Output File Names

**Pattern:** `YYYY-MM-DD-post-title.md`

**Example:** `2024-03-15-what-is-the-kingdom-of-god.md`

Dates are taken from the feed entry's `published` field (preferred) or `updated`
field. If neither is available, use `unknown-date` as the date prefix.

All file names follow the project naming convention (lowercase, hyphens, ASCII only).

---

### Per-Post Markdown Structure

Each `.md` file contains the following, in this order:

```markdown
# Post Title

- **Datum:** YYYY-MM-DD
- **Författare:** Name (omit line if not available)
- **URL:** https://...
- **Kategorier:** tag1, tag2 (omit line if not available)

---

Full post content as plain text / Markdown
```

Use `html2text` to convert HTML to Markdown. Preserve paragraph breaks from the source.
Do not include HTML tags in the output.

---

### Merged Document Structure

`merged.md` concatenates all post files in chronological order (oldest first),
separated by a horizontal rule and a blank line:

```markdown
# <Feed Title>

Källa: <feed URL>
Hämtad: YYYY-MM-DD

---

[post 1 content]

---

[post 2 content]

---
```

Regenerate `merged.md` on every run (even without `--rebuild`), reflecting the
current state of the `posts/` directory (all files, not only those downloaded in
the current run).

**Sorting:** chronological order, oldest first. Posts with `unknown-date` prefix are
placed **first** in the merged document. For each such post, also print a warning:

```text
WARNING: Post has no date and will be placed first in merged.md: <filename>
```

---

### Content Extraction

When the feed entry does not contain full text (i.e. the `content` field is absent
or its length is less than 1000 characters), the script fetches the linked page and
extracts the main content.

**With `--selector`:** use the provided CSS selector via BeautifulSoup's
`select_one()`. If the selector matches nothing, fall back to the auto-detection
logic below and print a warning.

**Without `--selector` (auto-detection):** try these selectors in order and use the
first one that returns a non-empty element:

1. `article`
2. `main`
3. `[role="main"]`
4. `.post-content`
5. `.entry-content`
6. `.article-body`
7. `.content`
8. `#content`

If none match, print an error and skip the post — do not fall back to `body`:

```
ERROR: Could not identify main content for: <URL> — use --selector to specify a CSS selector
```

The post is counted as an error in the summary. Use `--selector` to resolve manually.

---

### Filtering and Limits

- Default behaviour (no flags): fetch at most **10** posts (equivalent to `--count 10`)
- `--since` and `--count` may be used together; the **stricter limit wins** — stop as
  soon as either condition is reached (date boundary OR count reached)
- `--all` disables both limits; it is **not allowed** together with `--since` or
  `--count` — exit with an error if combined (see *Usage* above)
- Filtering is applied to the feed entries in reverse-chronological order (newest
  first, as most feeds provide them); the oldest posts that fall outside the limit
  are simply not downloaded

---

### Skip Logic

- On each run, check whether `posts/YYYY-MM-DD-post-title.md` already exists
- If it exists and `--rebuild` is NOT set: skip the post and print:
  `Skipping: <filename> (already exists)`
- If `--rebuild` IS set: overwrite without asking
- `merged.md` is always regenerated regardless of `--rebuild`

---

### Error Handling

- If a single post fails (network error, HTTP error, parse failure): log the error,
  skip that post, and continue
- Do not abort the entire run on a single failure
- At the end of each run, print a summary:

  ```
  Done. X downloaded, Y skipped, Z warnings, W errors.
  ```

---

### Project File Naming

- `dl-rss-posts.py` — main script
- `requirements.txt`
- `readme.md`
- `CLAUDE.md` — this file

---

### Out of Scope

- Podcast/audio feed handling (possible future extension)
- Authentication / paywalled content
- Output formats other than Markdown (possible future extension)
- Following pagination outside the RSS feed itself
