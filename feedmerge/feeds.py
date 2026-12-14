"""生成订阅与检索文件：RSS 2.0 简报源、站点地图和 robots.txt。"""

from datetime import UTC, datetime
from email.utils import format_datetime

from .pages import SITE_URL, esc, safe_http_url, site_root


FEED_ISSUES = 30


def _source_anchor(source):
    """RSS 正文中的来源链接，危险协议只保留名称。"""
    name = esc(source["name"])
    href = safe_http_url(source.get("url"))
    return f'<a href="{esc(href)}">{name}</a>' if href else f"<span>{name}</span>"


def render_feed(archive, dates, site_url=SITE_URL):
    """RSS 2.0：每期简报一个条目，正文是带原文链接的摘要列表。"""
    base = site_root(site_url)
    items = []
    for day in dates[:FEED_ISSUES]:
        digest = archive[day]
        points = digest.get("items", [])
        link = esc(f"{base}daily/{day}.html")
        if points:
            rows = "".join(
                f"<li>{esc(point['summary'])} {_source_anchor(point['source'])}</li>" for point in points
            )
            description = f"<p>{esc(day)} 每日简报，共 {len(points)} 条摘要。</p><ol>{rows}</ol>"
        else:
            description = f"<p>{esc(day)} 暂无符合条件的更新。</p>"
        created = digest.get("created_at")
        pub_date = ""
        if created:
            moment = format_datetime(datetime.fromisoformat(created).astimezone(UTC), usegmt=True)
            pub_date = f"<pubDate>{moment}</pubDate>"
        items.append(
            "<item>"
            f"<title>{esc(f'{day} 每日简报（{len(points)} 条）')}</title>"
            f"<link>{link}</link>"
            f'<guid isPermaLink="true">{link}</guid>'
            f"{pub_date}"
            f"<description>{esc(description)}</description>"
            "</item>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        "<channel>\n"
        "  <title>FeedMerge 每日简报</title>\n"
        f"  <link>{esc(base)}</link>\n"
        "  <description>公开信息源每日一句中文摘要，按北京时间归档。</description>\n"
        "  <language>zh-cn</language>\n"
        f'  <atom:link href="{esc(base + "feed.xml")}" rel="self" type="application/rss+xml"/>\n'
        f'  {"".join(items)}\n'
        "</channel>\n"
        "</rss>\n"
    )


def render_sitemap(dates, site_url=SITE_URL):
    """站点地图：首页、订阅来源页与全部历史简报页。"""
    base = site_root(site_url)
    pages = [(base, dates[0] if dates else None), (f"{base}sources.html", dates[0] if dates else None)]
    pages += [(f"{base}daily/{day}.html", day) for day in dates]
    urls = "".join(
        f"<url><loc>{esc(url)}</loc>{f'<lastmod>{esc(lastmod)}</lastmod>' if lastmod else ''}</url>"
        for url, lastmod in pages
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"{urls}</urlset>\n"
    )


def render_robots(site_url=SITE_URL):
    """robots.txt：允许抓取，并指向站点地图。"""
    return f"User-agent: *\nAllow: /\nSitemap: {site_root(site_url)}sitemap.xml\n"
