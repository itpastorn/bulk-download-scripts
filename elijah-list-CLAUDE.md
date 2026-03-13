# CLAUDE.md for Elijah List

## Project: Elijah List Research Archive

This document describes the purpose, design principles, and technical approach for the **Elijah List Research Archive** project.
It is intended to help an AI assistant (or future developer) understand the complete idea behind the project and reconstruct the environment, goals, and architecture.

---

# 1. Purpose of the Project

The project aims to create a **local research archive** of prophetic messages published on **The Elijah List** website.

Example page:

```
https://www.elijahlist.com/words/display_word.html?ID=16950
```

Each prophetic message is identified by a numeric `ID` parameter.

The highest known ID at the start of the project is approximately:

```
33684
```

The archive is intended for:

* theological research
* sociological analysis of prophetic movements
* documentation of prophetic claims
* historical tracking of NAR-related prophetic content

The dataset should allow future analysis of:

* recurring prophetic themes
* political prophecies
* eschatological patterns
* prophetic language evolution
* prophetic success/failure patterns

The archive is strictly for **research and documentation of publicly available content**.

---

# 2. Ethical and Legal Principles

The project:

* only downloads **publicly accessible pages**
* does **not bypass authentication or protection**
* does **not scrape archive.org automatically**
* records when pages appear missing

Original texts remain the property of their authors.

The project stores:

* metadata
* extracted text
* raw HTML for research reproducibility

---

# 3. Development Environment

- **Primary:** Windows, run via Git Bash
- **Secondary (future):** Linux (WSL or native) — code must be cross-platform
- Python 3.10+
- Dependencies managed via `requirements.txt`

Specifics for WSL :

The repository must be stored in the **native Linux filesystem**, not under `/mnt/c`.

Correct location example:

```Bash
/home/gunther/workspace/elijah-list-research
```

Avoid:

```Bash
/mnt/c/Users/.../Dropbox/.../workspace
```

Reasons:

* Git lock errors
* broken file permissions
* poor performance
* Dropbox conflicts

---

# 4. Python Environment

The project uses a **Python virtual environment**.

Create environment:

```Bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```Bash
pip install requests beautifulsoup4 lxml
```

Minimal dependencies:

```Bash
requests
beautifulsoup4
lxml
```

Dependencies will be pinned later.

---

# 5. Repository Structure

Recommended initial layout:

```
elijah-list-research/

src/
    elijahlist/
        __init__.py
        fetch.py

data/
    raw/
    processed/

logs/

requirements.txt
README.md
CLAUDE.md
```

---

# 6. Core Data Model

For each Elijah List page we store:

```
id
url
http_status
fetch_timestamp
title
publication_date
body_text
raw_html
```

Missing pages must also be recorded.

Possible states:

```
OK
MISSING
HTTP_ERROR
NETWORK_ERROR
PARSE_ERROR
```

---

# 7. Site Behavior Problem

The Elijah List server has poor error handling.

If a page ID does not exist:

```
HTTP status = 200
```

but the page body is **blank or invalid**.

Therefore:

**HTTP status alone cannot determine whether a page exists.**

The scraper must include a **content validation step**.

---

# 8. Fetch Strategy

Initial development approach:

1. Implement fetch for **one page only**
2. Validate response
3. Add HTML parsing
4. Add filesystem storage
5. Add logging
6. Only then implement large loops

This prevents debugging complexity.

---

# 9. Fetch Function

The base URL:

```
https://www.elijahlist.com/words/display_word.html
```

Example request:

```
display_word.html?ID=16950
```

Minimal fetch logic:

```python
BASE_URL = "https://www.elijahlist.com/words/display_word.html"
```

Use `requests`.

Timeout required.

Network errors must be handled.

---

# 10. Content Validation

Because missing pages return HTTP 200, we must validate the page content.

Heuristics include:

1. Minimum HTML length
2. Presence of expected markers
3. Presence of the requested ID in the HTML
4. Absence of blank page patterns

Example validation logic:

```
if len(html) < threshold:
    invalid

if expected marker missing:
    invalid
```

Markers will be refined after inspecting real pages.

---

# 11. Large Scale Fetching Plan

Eventually the scraper will loop through IDs.

Conceptual structure:

```
for batch_start in range(1, max_id, 500):

    open output document

    for id in next 100 ids:

        fetch page

        if page valid:
            extract data
            append to document

        else:
            record missing id
```

Batching allows:

* restartable runs
* smaller output files
* progress tracking

---

# 12. Rate Limiting

The script must avoid stressing the target server.

Recommended:

```
1–2 requests per second
```

Future improvements:

* exponential backoff
* retry on transient errors

---

# 13. Storage Strategy

Each fetched page should be saved as:

```
data/raw/{id}.html
```

Extracted data stored as:

```
data/processed/{id}.json
```

Or optionally aggregated datasets.

Raw HTML is important for:

* re-parsing
* verification
* reproducibility

---

# 14. Logging

Logging should track:

```
timestamp
id
status
notes
```

Example log states:

```
OK
MISSING
HTTP_ERROR
NETWORK_ERROR
PARSE_ERROR
```

---

# 15. Future Analysis Possibilities

Once the archive exists, researchers can analyze:

* prophecy frequency over time
* political alignment patterns
* predictive accuracy
* language evolution
* networks of prophetic figures

Potential techniques:

* NLP topic modeling
* timeline clustering
* prophecy outcome tracking

---

# 16. Development Philosophy

Build the system incrementally:

1. single page fetch
2. validation
3. parsing
4. saving
5. logging
6. looping
7. rate limiting

Each layer must work independently before scaling.

This ensures:

* reliability
* debuggability
* reproducibility

---

# 17. Important Constraints

The scraper must:

* tolerate inconsistent HTML
* tolerate missing pages
* tolerate server quirks
* be restartable
* produce reproducible research data

---

# 18. Author

Lars Gunther
https://github.com/itpastorn

The project is designed to support theological and sociological research into modern prophetic movements.
