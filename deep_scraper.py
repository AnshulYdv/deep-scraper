#!/usr/bin/env python3
"""Recursive internal link crawler.

Walks a single site breadth-first and collects links to downloadable files.
Synchronous, dependency-light, and safe to stop at any point.
"""

import argparse
import os
import sys
import time
from collections import deque
from urllib.parse import urljoin, urlparse, urlunparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

TARGET_EXTENSIONS = {".pdf", ".docx", ".xlsx", ".zip", ".jpg", ".jpeg", ".png"}
USER_AGENT = "deep-scraper/1.0 (+https://github.com/AnshulYdv/deep-scraper)"
MAX_PAGE_BYTES = 5 * 1024 * 1024


def host_of(url):
    """Lowercased host with a leading www. removed, so www and bare are one site."""
    host = urlparse(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host


def canonical(url):
    """Drop the fragment, keep the query -- pagination usually lives in the query."""
    p = urlparse(url)
    return urlunparse((p.scheme, p.netloc, p.path or "/", "", p.query, ""))


def load_robots(start_url):
    """Return a parser for the site robots.txt, or None if there isn't one."""
    p = urlparse(start_url)
    rp = RobotFileParser()
    rp.set_url(f"{p.scheme}://{p.netloc}/robots.txt")
    try:
        rp.read()
    except Exception:
        return None
    return rp


def fetch_html(session, url):
    """Return page bytes, or None. Rejects non-HTML and oversized bodies
    before pulling them down, rather than after."""
    try:
        resp = session.get(url, timeout=10, stream=True)
    except requests.RequestException:
        return None
    try:
        if resp.status_code != 200:
            return None
        if "text/html" not in resp.headers.get("Content-Type", "").lower():
            return None
        declared = resp.headers.get("Content-Length")
        if declared and declared.isdigit() and int(declared) > MAX_PAGE_BYTES:
            return None
        body = resp.raw.read(MAX_PAGE_BYTES + 1, decode_content=True)
        return None if len(body) > MAX_PAGE_BYTES else body
    except Exception:
        return None
    finally:
        resp.close()


def crawl(start_url, max_pages, max_depth, delay, obey_robots, keep_external_files):
    base_host = host_of(start_url)
    robots = load_robots(start_url) if obey_robots else None

    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT

    seed = canonical(start_url)
    queue = deque([(seed, 0)])
    queued = {seed}
    visited, found = set(), set()
    blocked = 0

    print(f"[+] Crawling {start_url}")
    print(f"[+] Extensions: {', '.join(sorted(TARGET_EXTENSIONS))}")
    if obey_robots:
        print(f"[+] robots.txt: {'loaded' if robots else 'none published'}")
    print("-" * 60)

    while queue and len(visited) < max_pages:
        url, depth = queue.popleft()

        if robots is not None and not robots.can_fetch(USER_AGENT, url):
            blocked += 1
            continue

        print(f"[{len(visited) + 1}/{max_pages}] {url}")
        visited.add(url)

        time.sleep(delay)
        body = fetch_html(session, url)
        if body is None:
            continue

        soup = BeautifulSoup(body, "html.parser")
        tag = soup.find("base", href=True)
        page_base = urljoin(url, tag["href"]) if tag else url

        for anchor in soup.find_all("a", href=True):
            absolute = urljoin(page_base, anchor["href"])
            parsed = urlparse(absolute)
            if parsed.scheme not in ("http", "https"):
                continue

            internal = host_of(absolute) == base_host
            extension = os.path.splitext(parsed.path)[1].lower()

            if extension in TARGET_EXTENSIONS:
                if internal or keep_external_files:
                    link = canonical(absolute)
                    if link not in found:
                        found.add(link)
                        print(f"  [{extension.lstrip('.')}] {link}")
            elif internal and depth < max_depth:
                nxt = canonical(absolute)
                if nxt not in visited and nxt not in queued:
                    queued.add(nxt)
                    queue.append((nxt, depth + 1))

    print("-" * 60)
    print(f"[+] Visited {len(visited)} pages, found {len(found)} files.")
    if blocked:
        print(f"[+] Skipped {blocked} URLs disallowed by robots.txt.")
    return sorted(found)


def main():
    parser = argparse.ArgumentParser(
        description="Recursively crawl one site and collect links to downloadable files.")
    parser.add_argument("url", help="Target root URL")
    parser.add_argument("--max", type=int, default=50, dest="max_pages",
                        help="Maximum pages to visit (default 50)")
    parser.add_argument("--depth", type=int, default=3,
                        help="Maximum link depth from the seed URL (default 3)")
    parser.add_argument("--output", default="discovered_links.txt",
                        help="Where to write results (default discovered_links.txt)")
    parser.add_argument("--delay", type=float, default=0.5,
                        help="Seconds to wait between requests (default 0.5)")
    parser.add_argument("--ignore-robots", action="store_true",
                        help="Do not read or obey robots.txt")
    parser.add_argument("--external-files", action="store_true",
                        help="Also record matching files hosted on other domains")
    args = parser.parse_args()

    target = args.url if args.url.startswith(("http://", "https://")) else "https://" + args.url
    if not host_of(target):
        sys.exit(f"Not a usable URL: {args.url}")

    found = crawl(target, args.max_pages, args.depth, args.delay,
                  not args.ignore_robots, args.external_files)

    # Always rewrite the file, so an empty run cannot leave stale results behind.
    with open(args.output, "w", encoding="utf-8") as handle:
        for link in found:
            handle.write(link + "\n")
    print(f"[+] Wrote {len(found)} links to '{args.output}'")


if __name__ == "__main__":
    main()
