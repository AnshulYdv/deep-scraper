# Deep Scraper

A small command-line crawler that walks one website and collects links to downloadable files.

It stays on the target domain, follows links breadth-first to a depth you choose, reads `robots.txt` before it starts, and writes what it finds to a plain text file.

## Features

* **Single-site scope:** Follows internal links only. `www.example.com` and `example.com` are treated as the same site.
* **Depth and page limits:** Stop after a given link depth, a given number of pages, or both.
* **robots.txt:** Read and obeyed by default. `--ignore-robots` turns that off.
* **Cheap on bandwidth:** Checks `Content-Type` and `Content-Length` before pulling a body, so a stray link to a large binary costs a set of headers instead of a download.
* **Polite by default:** Half a second between requests, configurable.

## Setup

Python 3.9 or newer.

```bash
git clone https://github.com/AnshulYdv/deep-scraper.git
cd deep-scraper

python -m venv venv
source venv/bin/activate        # Windows: .\venv\Scripts\activate

pip install -r requirements.txt
```

## Usage

```bash
python deep_scraper.py https://example.com
python deep_scraper.py example.com --depth 2 --max 200 --output results.txt
```

| Flag | Default | Purpose |
|---|---|---|
| `--max` | 50 | Maximum pages to visit |
| `--depth` | 3 | Maximum link depth from the seed URL |
| `--output` | `discovered_links.txt` | Where results are written |
| `--delay` | 0.5 | Seconds between requests |
| `--ignore-robots` | off | Crawl without reading `robots.txt` |
| `--external-files` | off | Also record matching files on other domains |

Extensions collected: `.pdf` `.docx` `.xlsx` `.zip` `.jpg` `.jpeg` `.png`. Edit `TARGET_EXTENSIONS` at the top of the script to change them.

## Ethical usage

`robots.txt` is read and obeyed unless you pass `--ignore-robots`, and requests are spaced out by default. Crawling a site you do not own can still breach its terms of service whatever `robots.txt` permits, so check before pointing this at anything.

## License

MIT. See `LICENSE`.
