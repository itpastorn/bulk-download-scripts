"""
dl-rss-posts.py — RSS Post Downloader & Merger

Downloads posts from an RSS/Atom feed, saves each as a Markdown file,
and merges all posts into a single Markdown document for AI processing.
"""

import argparse
import re
import sys
import time
import unicodedata
from datetime import date
from email.utils import parsedate_to_datetime
from pathlib import Path

import feedparser
import html2text
import requests
from bs4 import BeautifulSoup

AUTO_SELECTORS = [
    ".elementor-widget-theme-post-content",  # Elementor-based WordPress sites
    "article",
    "main",
    "[role='main']",
    ".post-content",
    ".entry-content",
    ".article-body",
    ".content",
    "#content",
]

MIN_CONTENT_LENGTH = 1000


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def slugify(text):
    """Normalize text to lowercase, ASCII, hyphens only."""
    text = str(text)
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = text.lower()
    text = re.sub(r"[\s_]+", "-", text)
    text = re.sub(r"[^a-z0-9-]", "", text)
    text = re.sub(r"-{2,}", "-", text)
    text = text.strip("-")
    return text


def parse_date(entry):
    """Return (date_str YYYY-MM-DD, is_unknown)."""
    for field in ("published", "updated"):
        raw = entry.get(field)
        if raw:
            try:
                dt = parsedate_to_datetime(raw)
                return dt.strftime("%Y-%m-%d"), False
            except Exception:
                pass
    return "unknown-date", True


def make_filename(date_str, title):
    slug = slugify(title)
    return f"{date_str}-{slug}.md"


def make_html2text_converter():
    h = html2text.HTML2Text()
    h.ignore_links = False
    h.ignore_images = True
    h.body_width = 0
    h.protect_links = False
    return h


CONVERTER = make_html2text_converter()


def html_to_markdown(html_fragment):
    return CONVERTER.handle(html_fragment).strip()


# ---------------------------------------------------------------------------
# Content extraction
# ---------------------------------------------------------------------------

def extract_content(url, selector=None, verbose=False):
    """
    Fetch URL and extract main content as Markdown.
    Returns (markdown_text, error_message_or_None).
    """
    resp = requests.get(url, timeout=20, headers={"User-Agent": "dl-rss-posts/1.0"})
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    if selector:
        element = soup.select_one(selector)
        if element:
            if verbose:
                print(f"  Selector '{selector}' matched.")
            return html_to_markdown(str(element)), None
        print(f"  WARNING: --selector '{selector}' matched nothing at {url} -- trying auto-detect")

    for sel in AUTO_SELECTORS:
        element = soup.select_one(sel)
        if element and element.get_text(strip=True):
            if verbose:
                print(f"  Auto-detected selector: {sel}")
            return html_to_markdown(str(element)), None

    return None, (
        f"ERROR: Could not identify main content for: {url} "
        f"-- use --selector to specify a CSS selector"
    )


# ---------------------------------------------------------------------------
# Markdown builders
# ---------------------------------------------------------------------------

def build_post_markdown(title, date_str, url, author, categories, content_md):
    lines = [f"# {title}", ""]
    lines.append(f"- **Datum:** {date_str}")
    if author:
        lines.append(f"- **Forfattare:** {author}")
    lines.append(f"- **URL:** {url}")
    if categories:
        lines.append(f"- **Kategorier:** {', '.join(categories)}")
    lines += ["", "---", "", content_md]
    return "\n".join(lines)


def build_merged_markdown(feed_title, feed_url, posts_dir):
    """
    Read all .md files in posts_dir, sort chronologically (oldest first).
    unknown-date files go first with a warning printed to terminal.
    """
    post_files = sorted(posts_dir.glob("*.md"))

    unknown = [f for f in post_files if f.name.startswith("unknown-date")]
    known = [f for f in post_files if not f.name.startswith("unknown-date")]

    for f in unknown:
        print(f"WARNING: Post has no date and will be placed first in merged.md: {f.name}")

    ordered = unknown + known

    today = date.today().strftime("%Y-%m-%d")
    header = "\n".join([
        f"# {feed_title}",
        "",
        f"Kalla: {feed_url}",
        f"Hamtad: {today}",
    ])

    sections = [header]
    for post_file in ordered:
        content = post_file.read_text(encoding="utf-8")
        sections.append(content)

    return "\n\n---\n\n".join(sections) + "\n\n---\n"


# ---------------------------------------------------------------------------
# Feed processing
# ---------------------------------------------------------------------------

def parse_feed(url, verbose=False):
    if verbose:
        print(f"Fetching feed: {url}")
    feed = feedparser.parse(url)

    if feed.bozo:
        print(f"WARNING: Feed may be malformed: {feed.bozo_exception}")

    feed_title = feed.feed.get("title", "")
    if verbose:
        print(f"Feed title:    {feed_title}")
        print(f"Total entries: {len(feed.entries)}")
        print()
    return feed


def filter_entries(entries, since_date, max_count, fetch_all, verbose=False):
    """
    Filter feed entries (assumed newest-first) by --since and --count.
    Returns list to process.
    """
    result = []
    for entry in entries:
        date_str, _ = parse_date(entry)

        if since_date and date_str != "unknown-date" and date_str < since_date:
            if verbose:
                print(f"  Stopping: reached date boundary ({date_str} < {since_date})")
            break

        result.append(entry)

        if not fetch_all and len(result) >= max_count:
            break

    return result


def process_entries(entries, posts_dir, selector, sleep_sec, rebuild, dry_run, verbose):
    downloaded = skipped = warnings = errors = 0

    for i, entry in enumerate(entries, 1):
        title = entry.get("title", "(no title)")
        link = entry.get("link", "")
        date_str, is_unknown = parse_date(entry)
        filename = make_filename(date_str, title)
        out_path = posts_dir / filename

        if is_unknown:
            print(f"WARNING: No date found for: {title}")
            warnings += 1

        print(f"[{i}/{len(entries)}] {title}")
        if verbose:
            print(f"  File: {filename}")

        # Skip logic
        if out_path.exists() and not rebuild:
            print(f"  Skipping: {filename} (already exists)")
            skipped += 1
            print()
            continue

        if dry_run:
            print(f"  [dry-run] Would download: {filename}")
            print()
            continue

        # Get content from feed or page
        content_html = None
        if entry.get("content"):
            raw = entry["content"][0].get("value", "")
            if len(raw) >= MIN_CONTENT_LENGTH:
                content_html = raw
        if not content_html:
            summary = entry.get("summary", "")
            if len(summary) >= MIN_CONTENT_LENGTH:
                content_html = summary

        if content_html:
            content_md = html_to_markdown(content_html)
            if verbose:
                print(f"  Source:  feed ({len(content_md)} chars)")
        else:
            if verbose:
                print(f"  Source:  fetching page...")
            if i > 1:
                time.sleep(sleep_sec)
            try:
                content_md, error = extract_content(link, selector, verbose)
                if error or content_md is None:
                    print(f"  {error}")
                    errors += 1
                    print()
                    continue
                if verbose:
                    print(f"  Fetched: {len(content_md)} chars")
            except Exception as e:
                print(f"  ERROR fetching {link}: {e}")
                errors += 1
                print()
                continue

        # Build metadata
        author = entry.get("author", "")
        categories = [t.get("term", "") for t in entry.get("tags", [])]
        post_md = build_post_markdown(title, date_str, link, author, categories, content_md)

        out_path.write_text(post_md, encoding="utf-8")
        if verbose:
            print(f"  Saved:   {out_path}")
        downloaded += 1
        print()

    return downloaded, skipped, warnings, errors


# ---------------------------------------------------------------------------
# Argument parsing
# ---------------------------------------------------------------------------

def parse_args():
    parser = argparse.ArgumentParser(
        prog="dl-rss-posts.py",
        description="Download posts from an RSS/Atom feed and save as Markdown.",
        epilog=(
            "Examples:\n"
            "  python dl-rss-posts.py https://example.com/feed/\n"
            "  python dl-rss-posts.py https://example.com/feed/ --count 20 --since 2024-01-01\n"
            "  python dl-rss-posts.py https://example.com/feed/ --all --rebuild\n"
            "  python dl-rss-posts.py https://example.com/feed/ --selector article.post --dry-run"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument("url", metavar="URL", help="URL to the RSS/Atom feed")
    parser.add_argument(
        "--selector", "-S", metavar="CSS",
        help="CSS selector for main content element (e.g. 'article.post-content')"
    )
    parser.add_argument(
        "--rebuild", action="store_true",
        help="Re-download and overwrite existing post files"
    )
    parser.add_argument(
        "--since", metavar="YYYY-MM-DD",
        help="Only fetch posts published on or after this date"
    )
    parser.add_argument(
        "--count", "-n", metavar="N", type=int, default=10,
        help="Maximum number of posts to fetch (default: 10)"
    )
    parser.add_argument(
        "--all", dest="fetch_all", action="store_true",
        help="Fetch all posts with no limit (mutually exclusive with --since and --count)"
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
        help="Print what would be fetched without downloading anything (implies --verbose)"
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true",
        help="Detailed logging"
    )

    args = parser.parse_args()

    # --all is mutually exclusive with --since and --count
    if args.fetch_all and (args.since or args.count != 10):
        # count != 10 means the user explicitly passed --count
        # We need to detect if --count was explicitly set
        # Re-check via sys.argv
        explicit_count = any(a in sys.argv for a in ("--count", "-n"))
        if args.since or explicit_count:
            parser.error("--all cannot be combined with --since or --count")

    # --dry-run implies --verbose
    if args.dry_run:
        args.verbose = True

    return args


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    args = parse_args()

    feed = parse_feed(args.url, verbose=args.verbose)

    feed_title = feed.feed.get("title", "")
    if not args.verbose:
        print(f"Feed: {feed_title} ({len(feed.entries)} entries)")

    feed_slug = slugify(feed_title) or slugify(args.url.split("/")[2])
    out_dir = Path(args.out)
    posts_dir = out_dir / feed_slug / "posts"

    if not args.dry_run:
        posts_dir.mkdir(parents=True, exist_ok=True)

    if args.verbose:
        print(f"Output: {posts_dir}\n")

    entries = filter_entries(
        feed.entries,
        since_date=args.since,
        max_count=args.count,
        fetch_all=args.fetch_all,
        verbose=args.verbose,
    )

    if args.verbose:
        print(f"Entries to process: {len(entries)}\n")

    downloaded, skipped, warnings, errors = process_entries(
        entries,
        posts_dir,
        selector=args.selector,
        sleep_sec=args.sleep,
        rebuild=args.rebuild,
        dry_run=args.dry_run,
        verbose=args.verbose,
    )

    if not args.dry_run:
        merged_path = out_dir / feed_slug / "merged.md"
        merged_md = build_merged_markdown(feed_title, args.url, posts_dir)
        merged_path.write_text(merged_md, encoding="utf-8")
        post_count = len(list(posts_dir.glob("*.md")))
        print(f"merged.md: {post_count} posts -> {merged_path}")
        print()

    print(f"Done. {downloaded} downloaded, {skipped} skipped, {warnings} warnings, {errors} errors.")


if __name__ == "__main__":
    main()
