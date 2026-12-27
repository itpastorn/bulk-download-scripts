"""
dl-margmowczko.py -- Marg Mowczko Article Downloader
Site-specific script for https://margmowczko.com/margs-articles/

Downloads articles from the paginated archive and saves each as a Markdown
file in the same output directory as dl-rss-posts.py (out/marg-mowczko/posts/).
"""

import argparse
import re
import time
import unicodedata
from datetime import datetime
from pathlib import Path

import html2text
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://margmowczko.com/margs-articles/{page}/"
FEED_SLUG = "marg-mowczko"
HEADERS = {"User-Agent": "dl-margmowczko/1.0"}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def slugify(text):
    text = str(text)
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = text.lower()
    text = re.sub(r"[\s_]+", "-", text)
    text = re.sub(r"[^a-z0-9-]", "", text)
    text = re.sub(r"-{2,}", "-", text)
    return text.strip("-")


def parse_date_text(date_text):
    """Parse 'August 1, 2009' -> ('2009-08-01', False)."""
    if not date_text or date_text.lower() == "unknown":
        return "unknown-date", True
    try:
        dt = datetime.strptime(date_text.strip(), "%B %d, %Y")
        return dt.strftime("%Y-%m-%d"), False
    except ValueError:
        return "unknown-date", True


def make_filename(date_str, title):
    return f"{date_str}-{slugify(title)}.md"


CONVERTER = html2text.HTML2Text()
CONVERTER.ignore_links = False
CONVERTER.ignore_images = True
CONVERTER.body_width = 0


def html_to_markdown(html_fragment):
    return CONVERTER.handle(html_fragment).strip()


# ---------------------------------------------------------------------------
# Listing page
# ---------------------------------------------------------------------------

def get_articles_from_page(page_num):
    """Return list of (title, url, date_text) from one listing page."""
    url = BASE_URL.format(page=page_num)
    resp = requests.get(url, timeout=20, headers=HEADERS)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    articles = []
    for card in soup.select(".elementor-post"):
        title_el = card.select_one(".elementor-post__title a")
        date_el = card.select_one("[class*=date]")
        if not title_el:
            continue
        articles.append((
            title_el.get_text(strip=True),
            title_el["href"],
            date_el.get_text(strip=True) if date_el else "unknown",
        ))
    return articles


# ---------------------------------------------------------------------------
# Article page
# ---------------------------------------------------------------------------

def fetch_article(url):
    """Fetch article page and return metadata dict."""
    resp = requests.get(url, timeout=20, headers=HEADERS)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    title_el = soup.select_one(".elementor-widget-theme-post-title h1, h1")
    title = title_el.get_text(strip=True) if title_el else "(no title)"

    date_el = soup.select_one(".elementor-post-info__item--type-date")
    date_str, is_unknown = parse_date_text(
        date_el.get_text(strip=True) if date_el else "unknown"
    )

    author_el = soup.select_one(".elementor-post-info__item--type-author")
    author = author_el.get_text(strip=True) if author_el else ""

    categories = []
    for el in soup.select(".elementor-post-info__item--type-terms"):
        for term in el.get_text(strip=True).split(","):
            t = term.strip()
            if t:
                categories.append(t)

    content_el = soup.select_one(".elementor-widget-theme-post-content")
    content_md = html_to_markdown(str(content_el)) if content_el else None

    return {
        "title": title,
        "date_str": date_str,
        "is_unknown": is_unknown,
        "author": author,
        "categories": categories,
        "content_md": content_md,
        "url": url,
    }


# ---------------------------------------------------------------------------
# Markdown builder
# ---------------------------------------------------------------------------

def build_post_markdown(data):
    lines = [f"# {data['title']}", ""]
    lines.append(f"- **Datum:** {data['date_str']}")
    if data["author"]:
        lines.append(f"- **Forfattare:** {data['author']}")
    lines.append(f"- **URL:** {data['url']}")
    if data["categories"]:
        lines.append(f"- **Kategorier:** {', '.join(data['categories'])}")
    lines += ["", "---", "", data["content_md"] or ""]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Argument parsing
# ---------------------------------------------------------------------------

def parse_args():
    parser = argparse.ArgumentParser(
        prog="dl-margmowczko.py",
        description=(
            "Download articles from margmowczko.com/margs-articles/ "
            "and save as Markdown files."
        ),
        epilog=(
            "Examples:\n"
            "  python dl-margmowczko.py\n"
            "  python dl-margmowczko.py --start-page 20 --end-page 28\n"
            "  python dl-margmowczko.py --dry-run\n"
            "  python dl-margmowczko.py --rebuild --verbose"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--start-page", type=int, default=3, metavar="N",
        help="First archive page to fetch (default: 3)"
    )
    parser.add_argument(
        "--end-page", type=int, default=28, metavar="N",
        help="Last archive page to fetch, inclusive (default: 28)"
    )
    parser.add_argument(
        "--rebuild", action="store_true",
        help="Re-download and overwrite existing files"
    )
    parser.add_argument(
        "--out", "-o", metavar="DIR", default="out",
        help="Output directory (default: out/)"
    )
    parser.add_argument(
        "--sleep", "-s", metavar="SEC", type=float, default=1.0,
        help="Delay in seconds between HTTP requests (default: 1)"
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Print what would be downloaded without saving anything (implies --verbose)"
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true",
        help="Detailed logging"
    )

    args = parser.parse_args()
    if args.dry_run:
        args.verbose = True
    if args.start_page > args.end_page:
        parser.error(f"--start-page ({args.start_page}) must be <= --end-page ({args.end_page})")
    return args


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    args = parse_args()

    posts_dir = Path(args.out) / FEED_SLUG / "posts"
    if not args.dry_run:
        posts_dir.mkdir(parents=True, exist_ok=True)

    print(f"Archive pages: {args.start_page}-{args.end_page}")
    if args.verbose:
        print(f"Output: {posts_dir}")
    print()

    downloaded = skipped = warnings = errors = 0

    for page_num in range(args.start_page, args.end_page + 1):
        if args.verbose:
            print(f"--- Page {page_num} ---")
        else:
            print(f"Page {page_num}...", end=" ", flush=True)

        try:
            articles = get_articles_from_page(page_num)
        except Exception as e:
            print(f"ERROR fetching listing page {page_num}: {e}")
            errors += 1
            continue

        if not args.verbose:
            print(f"{len(articles)} articles")

        for list_title, article_url, date_text in articles:
            date_str, is_unknown = parse_date_text(date_text)
            filename = make_filename(date_str, list_title)
            out_path = posts_dir / filename

            if is_unknown:
                print(f"WARNING: No date for: {list_title}")
                warnings += 1

            if out_path.exists() and not args.rebuild:
                if args.verbose:
                    print(f"  Skipping: {filename} (already exists)")
                skipped += 1
                continue

            if args.dry_run:
                print(f"  [dry-run] Would download: {filename}")
                continue

            if args.verbose:
                print(f"  Fetching: {filename}")

            time.sleep(args.sleep)
            try:
                data = fetch_article(article_url)
            except Exception as e:
                print(f"  ERROR fetching {article_url}: {e}")
                errors += 1
                continue

            if not data["content_md"]:
                print(f"  ERROR: No content at {article_url}")
                errors += 1
                continue

            # Prefer date from article page; fall back to listing date
            if data["is_unknown"] and not is_unknown:
                data["date_str"] = date_str

            post_md = build_post_markdown(data)
            out_path.write_text(post_md, encoding="utf-8")
            if args.verbose:
                print(f"  Saved:    {filename}")
            downloaded += 1

        if page_num < args.end_page:
            time.sleep(args.sleep)

    print()
    print(f"Done. {downloaded} downloaded, {skipped} skipped, {warnings} warnings, {errors} errors.")


if __name__ == "__main__":
    main()
