# FeedMerge

English | [简体中文](README.zh-CN.md)

[![Live Site](https://img.shields.io/badge/Live-GitHub%20Pages-0e7c7b?style=flat-square)](https://int2t05.github.io/feedmerge/)
[![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green?style=flat-square)](LICENSE)

FeedMerge subscribes to public RSS/Atom feeds, podcast pages, and columns, generates a concise one-line summary with DeepSeek Flash for each updated source, attaches the original link, and renders pure static HTML directly for GitHub Pages — zero Node.js or frontend build frameworks.

## Quick Start

Requires Python 3.13. No Node.js or frontend bundler is needed.

```powershell
python -m pip install -r requirements.txt
python -m feedmerge --check-sources
# Inject DEEPSEEK_API_KEY in the current environment before generating digests
python -m feedmerge
python -m http.server 8000 -d site/dist
```

By default, FeedMerge summarizes items published yesterday in Asia/Shanghai time (`UTC+8`).

- `--date YYYY-MM-DD`: generate digest for a specific date
- `--refresh`: re-fetch and overwrite an existing date
- `--render-only`: rebuild the static HTML site without re-running LLM summarization
- `--site-url URL`: site root used in the RSS feed, sitemap, and canonical links (defaults to the GitHub Pages URL)

Static output is written to `site/dist/`: the home page, `daily/YYYY-MM-DD.html`, `sources.html`, `404.html`, `feed.xml` (one RSS item per issue), `sitemap.xml`, `robots.txt`, and `archive-data.json`. Page templates live in `feedmerge/pages.py`, syndication files in `feedmerge/feeds.py`, and design tokens/assets in `feedmerge/assets/`. Run tests with:

```powershell
python -m unittest discover -s tests
```

## Sources

[sources.json](sources.json) stores the source list. The site's Sources page groups entries by platform and shows auto-collected, reference, and pending status together with each source's read history over the latest issues. Verified RSS/Atom feeds, public podcast episode pages, and Jike topics use lightweight adapters. Podcast summaries are generated from episode descriptions.

| Platform | Collection Method | Access & Notes |
| --- | --- | --- |
| X | Reads FxEmbed RSS and keeps original posts from subscribed accounts, with fallback RSS when unavailable. | Public endpoints require no API key; availability depends on third-party mirrors. |
| WeChat Official Accounts | Uses verified public RSS feeds while preserving original WeChat article links. | Included accounts work out of the box; new accounts require a valid feed URL. |
| Jike / Xiaoyuzhou | Parses public share pages for original posts or free episode descriptions. | No extra service required. |
| Independent Blogs / Columns | Prefers RSS/Atom; also supports public column scraping. | Zero extra services; parser updates needed only if upstream HTML changes. |
| Zhihu | Pending verified author/column endpoints returning body, date, and canonical URL. | Currently listed as pending in `sources.json`. |
| Feishu Wiki / Docs / Bitable | Queryable via Feishu Open Platform APIs with app/user permissions. | Listed as reference entries in `sources.json`. |

To add a verified RSS source, fill in `url`, set `adapter` to `rss` and `mode` to `active`, then run `python -m feedmerge --check-sources`. Keep private feed URLs and credentials local.

## GitHub Pages Deployment

1. Set **Settings -> Pages -> Source** to **GitHub Actions**.
2. Add `DEEPSEEK_API_KEY` under **Settings -> Secrets and variables -> Actions**.
3. The scheduled workflow runs daily via GitHub Actions, reads `archive-data.json` from the live site to merge history, and publishes `site/dist/`. If digest generation fails, deployment stops before overwriting the live site.

The workflow passes the Pages base URL to `--site-url`, so `feed.xml` carries absolute links and can be subscribed to in any RSS reader.

## License

[MIT](LICENSE)
