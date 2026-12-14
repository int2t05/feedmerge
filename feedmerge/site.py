"""把摘要存档渲染为纯静态站点：HTML 页面、订阅源与检索文件，并落盘归档 JSON。"""

import json
import shutil
from datetime import date
from pathlib import Path

import requests

from .feeds import render_feed, render_robots, render_sitemap
from .pages import (
    SITE_URL,
    render_daily_html,
    render_empty_home,
    render_not_found_html,
    render_sources_html,
)


ROOT = Path(__file__).resolve().parents[1]
ASSETS = Path(__file__).resolve().parent / "assets"
SITE = ROOT / "site"
DIST = SITE / "dist"
PUBLIC = SITE / "public"
STATE = PUBLIC / "archive-data.json"
ASSET_FILES = ("tokens.css", "site.css", "app.js")

__all__ = [
    "SITE_URL",
    "load_archive",
    "render",
    "render_daily_html",
    "render_sources_html",
    "write",
]


def load_archive(url=None):
    """读取本地或已发布的摘要存档。发布地址 404 表示尚无已发布存档。"""
    if url:
        response = requests.get(url, headers={"Cache-Control": "no-cache"}, timeout=(6, 20))
        if response.status_code == 404:
            return {}
        response.raise_for_status()
        archive = response.json()
    elif STATE.exists():
        archive = json.loads(STATE.read_text(encoding="utf-8"))
    else:
        return {}
    if archive["version"] != 2 or not isinstance(archive["days"], dict):
        raise ValueError("日报存档版本或格式不兼容")
    for key, digest in archive["days"].items():
        if date.fromisoformat(key).isoformat() != key or digest["date"] != key:
            raise ValueError("存档中的日期不匹配")
    return archive["days"]


def write(path, content):
    """原子替换单个文件，避免读者拿到半写入的 HTML 或 JSON。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(content, encoding="utf-8", newline="\n")
    temp.replace(path)


def _sync_static_assets(dist_dir):
    """同步共享 CSS/JS 与图标到静态产物目录，并清掉已不再使用的旧文件。"""
    assets_out = dist_dir / "assets"
    assets_out.mkdir(parents=True, exist_ok=True)
    for stale in assets_out.iterdir():
        if stale.name not in ASSET_FILES:
            stale.unlink()
    for filename in ASSET_FILES:
        shutil.copy2(ASSETS / filename, assets_out / filename)
    icon_src = PUBLIC / "icon.png"
    if icon_src.exists():
        shutil.copy2(icon_src, dist_dir / "icon.png")
    write(dist_dir / ".nojekyll", "")


def render(archive, sources, status, *, dist_dir=None, state_path=None, site_url=SITE_URL):
    """更新纯静态站点与归档 JSON。"""
    out_dir = Path(dist_dir) if dist_dir else DIST
    archive_path = Path(state_path) if state_path else STATE
    dates = sorted(archive, reverse=True)
    if dates:
        # 来源页始终描述最新一期，避免补跑旧日期时展示过期的采集状态。
        status = archive[dates[0]].get("source_status") or status

    out_dir.mkdir(parents=True, exist_ok=True)
    _sync_static_assets(out_dir)

    daily_dir = out_dir / "daily"
    if daily_dir.exists():
        for stale in daily_dir.glob("*.html"):
            if stale.stem not in archive:
                stale.unlink()
    for day in dates:
        page = render_daily_html(archive[day], dates, archive, sources=sources, site_url=site_url)
        write(daily_dir / f"{day}.html", page)

    if dates:
        home = render_daily_html(
            archive[dates[0]], dates, archive, prefix="./", is_home=True, sources=sources, site_url=site_url
        )
    else:
        home = render_empty_home(site_url)
    write(out_dir / "index.html", home)
    write(out_dir / "sources.html", render_sources_html(sources, status, archive, site_url=site_url))
    write(out_dir / "404.html", render_not_found_html(site_url))
    write(out_dir / "feed.xml", render_feed(archive, dates, site_url))
    write(out_dir / "sitemap.xml", render_sitemap(dates, site_url))
    write(out_dir / "robots.txt", render_robots(site_url))

    archive_json = json.dumps({"version": 2, "days": archive}, ensure_ascii=False, indent=2) + "\n"
    write(archive_path, archive_json)
    write(out_dir / "archive-data.json", archive_json)
