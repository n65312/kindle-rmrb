"""Resilient source selection for the People's Daily edition.

Priority order:
  1. feedx.net RSS mirror (the current source)
  2. plink.anyfeeder.com mirror (same upstream, different host; survives a
     feedx.net outage or DNS failure)
  3. paper.people.com.cn official e-paper index, converted into a local RSS

The e-paper fallback reads the same official data that feedx.net republishes,
so it is the most authoritative tier. It is only built when the two RSS
mirrors have no article dated today, because it costs ~100 HTTP requests.
"""

from __future__ import annotations

import html
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

BEIJING = timezone(timedelta(hours=8))
USER_AGENT = "Mozilla/5.0 (compatible; KindleChineseNewsDelivery/1.0)"

FEEDX_URL = "https://feedx.net/rss/people.xml"
ANYFEEDER_URL = "https://plink.anyfeeder.com/people-daily"
LAYOUT_INDEX_URL = "https://paper.people.com.cn/rmrb/pc/layout/index.html"
LAYOUT_PAGE_URL = "https://paper.people.com.cn/rmrb/pc/layout/{path}"
CONTENT_URL = "https://paper.people.com.cn/rmrb/pc/content/{path}"


def beijing_today() -> date:
    return datetime.now(BEIJING).date()


def fetch(url: str, timeout: int = 15) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def strip_markup(value: str) -> str:
    value = re.sub(r"(?is)<br\s*/?>", "\n", value)
    value = re.sub(r"(?s)<[^>]+>", "", value)
    return html.unescape(value).strip()


def pubdate_to_date(value: str) -> date | None:
    if not value:
        return None
    try:
        parsed = parsedate_to_datetime(value)
    except (TypeError, ValueError, IndexError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=BEIJING)
    return parsed.astimezone(BEIJING).date()


def fetch_rss_items(url: str) -> list[dict[str, str]]:
    root = ET.fromstring(fetch(url))
    items = []
    for element in root.findall(".//item"):
        items.append({
            "title": element.findtext("title") or "",
            "link": element.findtext("link") or "",
            "pubDate": element.findtext("pubDate") or "",
        })
    return items


def count_today(items: list[dict[str, str]], today: date) -> tuple[int, str | None]:
    count = 0
    latest: date | None = None
    for item in items:
        published = pubdate_to_date(item.get("pubDate", ""))
        if published is None:
            continue
        if latest is None or published > latest:
            latest = published
        if published == today:
            count += 1
    return count, latest.isoformat() if latest else None


def official_rss(base_dir: str | os.PathLike[str], today: date | None = None) -> str | None:
    """Build a local RSS from the official e-paper index for `today`."""
    today = today or beijing_today()
    index = fetch(LAYOUT_INDEX_URL).decode("utf-8", "replace")
    node_paths = re.findall(r'href="(\d{6}/\d{2}/node_\d+\.html)"', index)
    if not node_paths:
        return None

    stamp = today.strftime("%Y%m%d")
    prefix = f"{stamp[:6]}/{stamp[6:]}/"
    node_paths = sorted({path for path in node_paths if path.startswith(prefix)})
    if not node_paths:
        return None

    articles: list[tuple[str, str]] = []
    for path in node_paths:
        page = fetch(LAYOUT_PAGE_URL.format(path=path)).decode("utf-8", "replace")
        for match in re.finditer(
            r'href="\.\./\.\./\.\./content/(\d{6}/\d{2}/content_\d+\.html)"[^>]*>(.*?)</a>',
            page,
            re.IGNORECASE | re.DOTALL,
        ):
            content_path, link_title = match.group(1), strip_markup(match.group(2))
            articles.append((link_title, CONTENT_URL.format(path=content_path)))
    if not articles:
        return None

    # Deduplicate by URL; the same article can be listed on more than one page.
    seen: set[str] = set()
    unique = []
    for title, url in articles:
        if url in seen:
            continue
        seen.add(url)
        unique.append((title, url))

    def load(entry: tuple[str, str]) -> tuple[str, str, str] | None:
        title, url = entry
        try:
            page = fetch(url).decode("utf-8", "replace")
            heading = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.IGNORECASE | re.DOTALL)
            body = re.search(r'id="ozoom"[^>]*>(.*?)</div>', page, re.IGNORECASE | re.DOTALL)
            return (
                strip_markup(heading.group(1)) if heading else title,
                url,
                strip_markup(body.group(1)) if body else title,
            )
        except Exception:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        entries = [item for item in pool.map(load, unique[:120]) if item]

    if not entries:
        return None

    published = f"{today:%a, %d %b %Y} 06:00:00 +0800"
    items_xml = "\n".join(
        "    <item>"
        f"<title>{html.escape(title)}</title>"
        f"<link>{html.escape(url)}</link>"
        f"<pubDate>{published}</pubDate>"
        f"<description>{html.escape(body[:800])}</description>"
        "</item>"
        for title, url, body in entries
    )
    feed = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<rss version="2.0"><channel>'
        "<title>人民日报（官方电子版）</title>"
        "<link>https://paper.people.com.cn/rmrb/</link>"
        f"<pubDate>{published}</pubDate>"
        f"{items_xml}"
        "</channel></rss>\n"
    )
    target = Path(base_dir) / "people_official.xml"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(feed, encoding="utf-8")
    return target.as_uri()


def resolve_people_feed(
    base_dir: str | os.PathLike[str], today: date | None = None
) -> tuple[str, list[tuple[str, int, str | None]]]:
    """Return the first source with articles dated today and per-source counts."""
    today = today or beijing_today()
    rows: list[tuple[str, int, str | None]] = []
    chosen: str | None = None

    for label, url in (("feedx", FEEDX_URL), ("anyfeeder", ANYFEEDER_URL)):
        try:
            count, latest = count_today(fetch_rss_items(url), today)
        except Exception:
            count, latest = 0, None
        rows.append((f"人民日报@{label}", count, latest))
        if count > 0 and chosen is None:
            chosen = url

    if chosen is None:
        try:
            official = official_rss(base_dir, today)
            if official:
                count, latest = count_today(fetch_rss_items(official), today)
            else:
                count, latest = 0, None
            rows.append(("人民日报@official", count, latest))
            if count > 0:
                chosen = official
        except Exception:
            rows.append(("人民日报@official", 0, None))
    else:
        # The official tier is deliberately not fetched when a mirror works.
        rows.append(("人民日报@official", 0, None))

    return chosen or FEEDX_URL, rows
