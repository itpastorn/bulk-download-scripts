"""
dl-youtube-data.py — YouTube Metadata & Transcript Downloader

Downloads metadata, descriptions, and transcripts from a YouTube channel
or playlist and saves each video as a formatted Word document (.docx).

Usage:
    python dl-youtube-data.py <URL> [--rebuild]
"""

import argparse
import json
import os
import re
import unicodedata
import urllib.request
from typing import Any

import yt_dlp
from docx import Document


OUTPUT_DIR = "output"


# ---------------------------------------------------------------------------
# Filename normalization
# ---------------------------------------------------------------------------

def normalize_filename(text):
    """Convert text to lowercase, hyphen-separated, ASCII-only filename."""
    # Transliterate non-ASCII to ASCII equivalents
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = text.lower()
    # Replace spaces and underscores with hyphens
    text = re.sub(r"[ _]", "-", text)
    # Remove anything that is not a-z, 0-9, or hyphen
    text = re.sub(r"[^a-z0-9-]", "", text)
    # Collapse consecutive hyphens
    text = re.sub(r"-{2,}", "-", text)
    # Strip leading/trailing hyphens
    text = text.strip("-")
    return text


def build_filename(channel_name, upload_date, video_title):
    """Return normalized filename: channel-YYYY-MM-DD-title.docx"""
    channel = normalize_filename(channel_name)
    date = upload_date  # already YYYY-MM-DD
    title = normalize_filename(video_title)
    return f"{channel}-{date}-{title}.docx"


# ---------------------------------------------------------------------------
# Metadata & transcript fetching
# ---------------------------------------------------------------------------

def fetch_video_list(url, limit=None):
    """Return a list of video metadata dicts from a channel or playlist URL."""
    print(f"Fetching video list from: {url}")
    ydl_opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "ignoreerrors": True,
        "skip_download": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:  # type: ignore[arg-type]
        info: Any = ydl.extract_info(url, download=False)

    if info is None:
        return []

    entries = info.get("entries") if info else None
    if entries is None:
        videos = [info]
    else:
        # Channel URLs return a two-level structure: entries = [playlist, playlist, ...]
        # each with their own entries = [video, video, ...]. Flatten one level if needed.
        first = next((e for e in entries if e is not None), None)
        if first and first.get("entries") is not None:
            videos = []
            for playlist in entries:
                if playlist and playlist.get("entries"):
                    videos.extend(e for e in playlist["entries"] if e is not None)
        else:
            videos = [e for e in entries if e is not None]

    if limit:
        videos = videos[:limit]
        print(f"Limiting to first {limit} videos.")

    print(f"Found {len(videos)} videos. Processing metadata...")

    # Normalize upload_date from YYYYMMDD → YYYY-MM-DD
    for v in videos:
        if v is None:
            continue
        raw = v.get("upload_date", "")
        v["upload_date"] = f"{raw[:4]}-{raw[4:6]}-{raw[6:]}" if len(raw) == 8 else "0000-00-00"

    return [v for v in videos if v is not None]


def fetch_transcript(video):
    """Return a list of {start, text} dicts, or None if no transcript available.

    Prefers manual subtitles over auto-generated. Tries English first,
    then falls back to the first available language.
    """
    # Each sub_dict maps language code → list of format dicts with "url" and "ext"
    sub_sources = [
        video.get("subtitles", {}),        # manual captions (priority)
        video.get("automatic_captions", {}),  # auto-generated fallback
    ]
    preferred_langs = ("en", "en-US", "en-GB", "en-orig")

    for sub_dict in sub_sources:
        if not sub_dict:
            continue
        # Try preferred languages first, then whatever is available
        candidates = [l for l in preferred_langs if l in sub_dict]
        if not candidates:
            candidates = list(sub_dict.keys())

        for lang in candidates:
            url = _pick_json3_url(sub_dict[lang])
            if url:
                entries = _parse_json3(url)
                if entries:
                    return entries

    return None


def _pick_json3_url(formats):
    """Return the json3 URL from a list of subtitle format dicts, or None."""
    for fmt in formats:
        if fmt.get("ext") == "json3":
            return fmt.get("url")
    # Fallback: first format with any URL (yt_dlp can convert on the fly)
    return formats[0].get("url") if formats else None


def _parse_json3(url):
    """Download a json3 subtitle URL and return [{start, text}] entries."""
    try:
        with urllib.request.urlopen(url) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None

    entries = []
    for event in data.get("events", []):
        segs = event.get("segs")
        if not segs:
            continue
        text = "".join(s.get("utf8", "") for s in segs).strip()
        if not text:
            continue
        start = event.get("tStartMs", 0) / 1000.0
        entries.append({"start": start, "text": text})

    return entries if entries else None


# ---------------------------------------------------------------------------
# Word document creation
# ---------------------------------------------------------------------------

def format_duration(seconds):
    """Convert seconds (int) to HH:MM:SS string."""
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    return f"{h:02d}:{m:02d}:{s:02d}"


def format_timestamp(seconds):
    """Convert float seconds to [HH:MM:SS] string."""
    total = int(seconds)
    h = total // 3600
    m = (total % 3600) // 60
    s = total % 60
    return f"[{h:02d}:{m:02d}:{s:02d}]"


def create_docx(video, transcript, output_path):
    """Create a .docx file for a single video."""
    doc = Document()

    # 1. Title
    doc.add_heading(video["title"], level=1)

    # 2. Metadata block
    doc.add_paragraph(f"Channel:     {video['channel']}")
    doc.add_paragraph(f"Upload date: {video['upload_date']}")
    doc.add_paragraph(f"Duration:    {format_duration(video['duration'])}")
    doc.add_paragraph(f"Views:       {video.get('view_count', 'N/A')}")
    tags = ", ".join(video.get("tags", [])) or "—"
    doc.add_paragraph(f"Tags:        {tags}")
    doc.add_paragraph(f"URL:         {video['webpage_url']}")

    # 3. Description
    doc.add_heading("Description", level=2)
    description = video.get("description") or "—"
    for line in description.splitlines():
        doc.add_paragraph(line)

    # 4. Transcript
    doc.add_heading("Transcript", level=2)
    if transcript is None:
        doc.add_paragraph("WARNING: No transcript available for this video.")
    else:
        for entry in transcript:
            ts = format_timestamp(entry["start"])
            doc.add_paragraph(f"{ts} {entry['text']}")

    doc.save(output_path)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def parse_date_filter(value):
    """Parse --date argument. Returns (year_from, year_to) as ints, or raises ArgumentTypeError."""
    single = re.fullmatch(r"(\d{4})", value)
    if single:
        y = int(single.group(1))
        return (y, y)
    span = re.fullmatch(r"(\d{4})-(\d{4})", value)
    if span:
        y1, y2 = int(span.group(1)), int(span.group(2))
        if y1 > y2:
            raise argparse.ArgumentTypeError(f"Invalid date range: {value} (start year must be <= end year)")
        return (y1, y2)
    raise argparse.ArgumentTypeError(f"Invalid date format: '{value}'. Use YYYY or YYYY-YYYY.")


def parse_args():
    parser = argparse.ArgumentParser(
        description=(
            "Download metadata, descriptions, and transcripts from a YouTube channel or playlist. "
            "Saves each video as a Word document (.docx). Does not download video or audio files."
        ),
        epilog=(
            "Examples:\n"
            "  python dl-youtube-data.py https://www.youtube.com/@SomeChannel/videos\n"
            "  python dl-youtube-data.py <url> --date 2023\n"
            "  python dl-youtube-data.py <url> --date 2020-2023 --require-transcripts\n"
            "  python dl-youtube-data.py <url> --dry-run\n"
            "  python dl-youtube-data.py <url> --rebuild\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("url", help="YouTube channel or playlist URL.")
    parser.add_argument("--rebuild", action="store_true",
                        help="Re-download and overwrite files that already exist.")
    parser.add_argument("--dry-run", action="store_true",
                        help="List what would be downloaded without fetching or writing anything.")
    parser.add_argument("--require-transcripts", action="store_true",
                        help="Skip videos that have no transcript (manual or auto-generated).")
    parser.add_argument("--date", type=parse_date_filter, metavar="YYYY|YYYY-YYYY",
                        help="Only process videos from a specific year (YYYY) or year range (YYYY-YYYY).")
    parser.add_argument("--limit", type=int, metavar="N",
                        help="Only fetch the first N videos from the channel or playlist.")
    return parser.parse_args()


def main():
    print("YouTube Metadata & Transcript Downloader started\n")
    args = parse_args()

    videos = fetch_video_list(args.url, limit=args.limit)

    if args.date:
        print(f"Filtering videos by date: {args.date[0]} to {args.date[1]}\n")
        year_from, year_to = args.date
        videos = [v for v in videos if year_from <= int(v["upload_date"][:4]) <= year_to]

    if args.dry_run:
        print(f"Dry run: {len(videos)} videos found. Checking which would be downloaded or skipped...\n")
        would_download = 0
        would_skip = 0
        for video in videos:
            filename = build_filename(video["channel"], video["upload_date"], video["title"])
            output_path = os.path.join(OUTPUT_DIR, filename)
            has_transcript = bool(video.get("subtitles") or video.get("automatic_captions"))
            if args.require_transcripts and not has_transcript:
                print(f"  SKIP    {filename} (no transcript)")
                would_skip += 1
            elif os.path.exists(output_path) and not args.rebuild:
                print(f"  SKIP    {filename} (already exists)")
                would_skip += 1
            else:
                print(f"  FETCH   {filename}")
                would_download += 1
        print(f"\nDry run: {would_download} would download, {would_skip} would skip.")
        return

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    downloaded = 0
    skipped = 0
    warnings = 0
    errors = 0

    for video in videos:
        try:
            filename = build_filename(
                video["channel"],
                video["upload_date"],
                video["title"],
            )
            output_path = os.path.join(OUTPUT_DIR, filename)

            if os.path.exists(output_path) and not args.rebuild:
                print(f"Skipping: {filename} (already exists)")
                skipped += 1
                continue

            transcript = fetch_transcript(video)

            if transcript is None:
                if args.require_transcripts:
                    print(f"Skipping: {filename} (no transcript)")
                    skipped += 1
                    continue
                print(f"WARNING: No transcript found for: {video['title']} ({video['webpage_url']})")
                warnings += 1

            create_docx(video, transcript, output_path)
            print(f"Saved: {filename}")
            downloaded += 1

        except Exception as e:
            print(f"ERROR: {video.get('title', video.get('id', '?'))} — {e}")
            errors += 1

    print(f"\nDone. {downloaded} downloaded, {skipped} skipped, {warnings} warnings, {errors} errors.")


if __name__ == "__main__":
    main()
