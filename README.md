# FeedMerge

English | [简体中文](README.zh-CN.md)

[![Live Site](https://img.shields.io/badge/Live-GitHub%20Pages-0e7c7b?style=flat-square)](https://int2t05.github.io/feedmerge/)
[![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green?style=flat-square)](LICENSE)

FeedMerge subscribes to public sources, writes a one-line Chinese summary with DeepSeek Flash for each source updated that day, attaches the original link, and publishes a pure static site to GitHub Pages.

## Run

Requires Python 3.13. No Node.js.

~~~powershell
python -m pip install -r requirements.txt
python -m feedmerge --check-sources   # check sources only, no DeepSeek calls
python -m feedmerge                   # needs DEEPSEEK_API_KEY in the environment
python -m http.server 8000 -d site/dist
~~~

By default it summarizes items published yesterday in Beijing time. Common options: `--date` picks a date, `--refresh` re-collects an existing one, `--render-only` only rebuilds the site, `--history-url` reads history from the published archive, `--site-url` sets the site root. Tests: `python -m unittest discover -s tests`.

Output goes to `site/dist/`: home page, `daily/`, `sources.html`, `404.html`, `feed.xml` (one RSS item per issue), `sitemap.xml`, `robots.txt`, `archive-data.json`. Code layout: `collect.py` collects, `digest.py` summarizes, `pages.py` renders pages, `feeds.py` writes syndication and search files, `site.py` orchestrates.

## Sources

[sources.json](sources.json) is the raw list (128 entries: 121 active, 4 pending, 3 reference); the site's Sources page groups active sources by platform with their status and recent read history. To add one, fill in `url`, set `adapter` to `rss` and `mode` to `active`, then run `--check-sources`. Keep private URLs and credentials local.

- **X**: reads FxEmbed RSS and keeps only original posts from subscribed accounts, with a fallback RSS when unavailable.
- **WeChat Official Accounts**: verified public RSS feeds, original WeChat article links preserved.
- **Jike / Xiaoyuzhou**: public share pages for original posts or free episode descriptions.
- **Independent blogs / columns**: RSS/Atom first; full text for 产品沉思录 and 陀螺科技, list summaries for Tencent Cloud.
- **Zhihu**: pending an endpoint that returns body, date and canonical URL.
- **Feishu**: needs Open Platform read permission; listed as reference entries.

Collection needs no paid API key; DeepSeek summaries are billed by usage. Accounts without a public feed can be turned into RSS with [self-hosted WeRSS](https://github.com/rachelos/we-mp-rss/blob/main/README.zh-CN.md) (requires WeChat QR authorization) or [今天看啥](https://www.jintiankansha.me/help/start); neither is integrated yet.

## Deployment

Set Pages to build from GitHub Actions and add `DEEPSEEK_API_KEY` under Actions Secrets. The workflow runs at 08:13, 12:37 and 19:19 Beijing time (and on pushes to `main`), summarizes yesterday, merges history from the published `archive-data.json` and deploys, reusing an existing digest for the day unless `--refresh` is given. If summarization fails, deployment stops and the live site stays at its previous version. The public site only publishes short summaries, original links and source status.

## License

[MIT](LICENSE)
