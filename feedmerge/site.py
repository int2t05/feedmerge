"""把摘要和订阅目录渲染为纯静态 HTML 站点（无前端框架依赖）。"""

import html
import json
import shutil
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

import requests


ROOT = Path(__file__).resolve().parents[1]
ASSETS = Path(__file__).resolve().parent / "assets"
SITE = ROOT / "site"
DIST = SITE / "dist"
PUBLIC = SITE / "public"
STATE = PUBLIC / "archive-data.json"

# 主题切换内联初始化脚本（置入 <head> 避免首屏闪烁）
THEME_INIT_SCRIPT = (
    "<script>(function(){try{var t=localStorage.getItem('feedmerge-theme');"
    "if(!t){t=window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';}"
    "document.documentElement.dataset.theme=t;}catch(e){document.documentElement.dataset.theme='light';}})();</script>"
)

ICON_THEME = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="12" cy="12" r="4"/>'
    '<path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>'
    "</svg>"
)

ICON_EXTERNAL = (
    '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M6.5 3.5H3.5v9h9v-3M9.5 2.5h4v4M13.5 2.5L7.5 8.5"/>'
    "</svg>"
)


def esc(value):
    """转义任意文本用于 HTML 内容与属性值。"""
    return html.escape(str(value), quote=True)


def safe_http_url(url):
    """仅允许 http/https 外链，阻止 javascript: 等危险协议。"""
    if not url:
        return None
    parsed = urlparse(str(url).strip())
    if parsed.scheme in {"http", "https"} and parsed.netloc:
        return parsed.geturl()
    return None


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


def _page_shell(title, description, body_html, *, prefix, active_nav):
    """统一页面外壳：顶部品牌条、磨砂导航栏、主容器与页脚。"""
    nav_daily_cls = "nav-link is-active" if active_nav == "daily" else "nav-link"
    nav_sources_cls = "nav-link is-active" if active_nav == "sources" else "nav-link"
    return f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="light">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <link rel="icon" type="image/png" href="{prefix}icon.png">
  {THEME_INIT_SCRIPT}
  <link rel="stylesheet" href="{prefix}assets/tokens.css">
  <link rel="stylesheet" href="{prefix}assets/site.css">
</head>
<body>
  <div class="brand-bar" aria-hidden="true"></div>
  <header class="site-header">
    <div class="header-inner">
      <a class="brand-link" href="{prefix}index.html">
        <img class="brand-icon" src="{prefix}icon.png" alt="" width="24" height="24">
        <span>FeedMerge</span>
      </a>
      <nav class="site-nav" aria-label="主导航">
        <a class="{nav_daily_cls}" href="{prefix}index.html">每日简报</a>
        <a class="{nav_sources_cls}" href="{prefix}sources.html">订阅来源</a>
        <button class="theme-toggle" type="button" data-theme-toggle aria-label="切换主题" title="切换主题">
          {ICON_THEME}
        </button>
      </nav>
    </div>
  </header>
  {body_html}
  <footer class="site-footer">
    <span>FeedMerge · 公开信息源每日一句摘要</span>
    <span>按北京时间归档</span>
  </footer>
  <script src="{prefix}assets/app.js" defer></script>
</body>
</html>
"""


def _render_sidebar(dates, archive, active_day, prefix):
    """左侧历史日期归档栏。"""
    if not dates:
        return ""
    items = []
    for day in dates:
        cls = "archive-link is-active" if day == active_day else "archive-link"
        count = len(archive[day].get("items", []))
        items.append(
            f'<li><a class="{cls}" href="{prefix}daily/{esc(day)}.html">'
            f'<span>{esc(day)}</span><span class="archive-count">{count}</span></a></li>'
        )
    return (
        '<aside class="archive-sidebar" aria-label="历史简报">'
        '<div class="sidebar-label">历史简报</div>'
        f'<ul class="archive-list">{"".join(items)}</ul>'
        "</aside>"
    )


def render_daily_html(digest, dates, archive, *, prefix="../", is_home=False):
    """渲染单日简报页面（首页与 daily/YYYY-MM-DD.html 共用）。"""
    day = digest["date"]
    items = digest.get("items", [])
    sidebar_html = _render_sidebar(dates, archive, day, prefix)

    if items:
        rows = []
        for idx, point in enumerate(items, 1):
            summary = esc(point["summary"])
            source = point["source"]
            source_name = esc(source["name"])
            href = safe_http_url(source.get("url"))
            if href:
                source_html = (
                    f'<a class="source-link" href="{esc(href)}" target="_blank" rel="noopener noreferrer">'
                    f"<span>{source_name}</span>{ICON_EXTERNAL}</a>"
                )
            else:
                source_html = f'<span class="source-name">{source_name}</span>'
            search_key = esc(f'{point["summary"]} {source["name"]}')
            rows.append(
                f'<li class="digest-item" data-digest-item data-search="{search_key}">'
                f'<span class="digest-index">{idx:02d}</span>'
                '<div class="digest-body">'
                f'<p class="digest-summary">{summary}</p>'
                f'<div class="digest-source-row">{source_html}</div>'
                "</div></li>"
            )
        toolbar_html = (
            '<div class="toolbar">'
            '<input class="search-input" type="search" data-digest-search '
            'placeholder="按关键词或来源筛选本期简报..." aria-label="筛选本期简报">'
            f'<span class="filter-status" data-filter-status>共 {len(items)} 条</span>'
            "</div>"
        )
        list_html = (
            '<div class="digest-card">'
            f'<ol class="digest-list">{"".join(rows)}</ol>'
            '<div class="empty-state is-hidden" data-filter-empty>'
            '<p class="empty-state-title">没有匹配的简报条目</p>'
            '<p class="empty-state-desc">尝试缩短关键词或清空筛选条件。</p>'
            "</div></div>"
        )
    else:
        toolbar_html = ""
        list_html = (
            '<div class="digest-card"><div class="empty-state">'
            '<p class="empty-state-title">本期暂无符合条件的更新</p>'
            '<p class="empty-state-desc">这一天的可用订阅样本中没有找到可入选的新内容。</p>'
            "</div></div>"
        )

    # 上一期（更早）/ 下一期（更新）分页
    pager_parts = []
    if day in dates:
        pos = dates.index(day)
        if pos + 1 < len(dates):
            older = dates[pos + 1]
            pager_parts.append(
                f'<a class="pager-link" href="{prefix}daily/{esc(older)}.html">'
                '<span class="pager-dir">上一期</span>'
                f'<span class="pager-date">{esc(older)}</span></a>'
            )
        if pos > 0:
            newer = dates[pos - 1]
            pager_parts.append(
                f'<a class="pager-link pager-link--next" href="{prefix}daily/{esc(newer)}.html">'
                '<span class="pager-dir">下一期</span>'
                f'<span class="pager-date">{esc(newer)}</span></a>'
            )
    pager_html = f'<nav class="pager" aria-label="期次导航">{"".join(pager_parts)}</nav>' if pager_parts else ""

    kicker = "最新简报" if is_home else "每日简报"
    total_src = int(digest.get("total_sources", 0))
    ok_src = int(digest.get("successful_sources", 0))
    collected = int(digest.get("collected", 0))
    right_rail = (
        '<aside class="right-rail" aria-label="本期概览">'
        '<section class="rail-card">'
        '<div class="rail-title">本期数据</div>'
        '<div class="rail-metrics">'
        f'<div class="rail-metric"><div class="rail-metric-val">{len(items)}</div><div class="rail-metric-lbl">精选摘要</div></div>'
        f'<div class="rail-metric"><div class="rail-metric-val">{collected}</div><div class="rail-metric-lbl">入选素材</div></div>'
        f'<div class="rail-metric"><div class="rail-metric-val">{ok_src}</div><div class="rail-metric-lbl">成功源</div></div>'
        f'<div class="rail-metric"><div class="rail-metric-val">{total_src}</div><div class="rail-metric-lbl">总订阅源</div></div>'
        "</div></section>"
        '<section class="rail-card">'
        '<div class="rail-title">关于本刊</div>'
        '<p class="rail-note">按北京时间汇总昨日公开信息源，每个有更新的来源精选一条独立内容，附一句中文摘要与原文直链。</p>'
        f'<a class="rail-cta" href="{prefix}sources.html">查看订阅来源状态 →</a>'
        "</section></aside>"
    )
    body_html = (
        '<div class="page-shell">'
        f"{sidebar_html}"
        '<main class="main-column">'
        '<header class="page-head">'
        f'<div class="page-kicker">{kicker}</div>'
        f'<h1 class="page-title">{esc(day)} 每日简报</h1>'
        '<div class="page-meta">'
        "<span>北京时间</span>"
        '<span class="meta-sep">·</span>'
        f"<span>入选素材 {collected} 条</span>"
        '<span class="meta-sep">·</span>'
        f"<span>成功读取 {ok_src} / {total_src} 个订阅源</span>"
        "</div></header>"
        f"{toolbar_html}{list_html}{pager_html}"
        "</main>"
        f"{right_rail}"
        "</div>"
    )
    page_title = "FeedMerge · 每日简报" if is_home else f"{day} 每日简报 · FeedMerge"
    return _page_shell(
        page_title,
        f"{day} 公开信息源中文简报，共 {len(items)} 条摘要。",
        body_html,
        prefix=prefix,
        active_nav="daily",
    )


def _render_empty_home():
    """尚无任何归档数据时的首页空状态。"""
    body_html = (
        '<div class="page-shell page-shell--single"><main class="main-column">'
        '<header class="page-head">'
        '<div class="page-kicker">FeedMerge</div>'
        '<h1 class="page-title">每日简报</h1>'
        '<p class="page-meta">来自公开订阅的中文摘要，按北京时间归档。</p>'
        "</header>"
        '<div class="digest-card"><div class="empty-state">'
        '<p class="empty-state-title">首期简报待发布</p>'
        '<p class="empty-state-desc">采集与摘要任务完成后，将在此展示每日简报。</p>'
        "</div></div></main></div>"
    )
    return _page_shell(
        "FeedMerge · 每日简报",
        "订阅来源的每日信息摘要",
        body_html,
        prefix="./",
        active_nav="daily",
    )


def _status_badge_class(mode, state_text):
    """根据来源模式与采集状态返回语义徽章样式。"""
    if mode == "pending":
        return "status-badge status-badge--warn"
    if mode == "reference":
        return "status-badge status-badge--muted"
    if state_text.startswith("成功"):
        return "status-badge status-badge--ok"
    if any(word in state_text for word in ("失败", "错误", "超时", "HTTP", "异常", "不可用")):
        return "status-badge status-badge--err"
    return "status-badge status-badge--muted"


def render_sources_html(sources, status):
    """渲染订阅来源清单页面（含分类统计、状态徽章与即时筛选）。"""
    counts = {mode: sum(source["mode"] == mode for source in sources) for mode in ("active", "reference", "pending")}
    labels = {"active": "自动采集", "reference": "参考资料", "pending": "待接入"}

    rows = []
    for source in sources:
        mode = source["mode"]
        raw_name = source["name"]
        raw_platform = source["platform"]
        state_text = status.get(raw_name) or source.get("note") or labels[mode]
        href = safe_http_url(source.get("url"))
        if href:
            name_html = (
                f'<a class="source-link source-name" href="{esc(href)}" target="_blank" rel="noopener noreferrer">'
                f"<span>{esc(raw_name)}</span>{ICON_EXTERNAL}</a>"
            )
        else:
            name_html = f'<span class="source-name">{esc(raw_name)}</span>'
        badge_cls = _status_badge_class(mode, state_text)
        search_key = esc(f"{raw_name} {raw_platform} {state_text}")
        rows.append(
            f'<tr data-source-row data-mode="{esc(mode)}" data-search="{search_key}">'
            f"<td>{name_html}</td>"
            f'<td class="platform-tag">{esc(raw_platform)}</td>'
            f'<td><span class="{badge_cls}">{esc(state_text)}</span></td>'
            "</tr>"
        )

    body_html = (
        '<div class="page-shell page-shell--single"><main class="main-column">'
        '<header class="page-head">'
        '<div class="page-kicker">订阅清单</div>'
        '<h1 class="page-title">订阅来源</h1>'
        '<p class="page-meta">查看当前自动采集、参考资料与待接入来源的最新状态。</p>'
        "</header>"
        '<section class="stats-grid" aria-label="来源统计">'
        f'<div class="stat-card"><div class="stat-label">自动采集</div><div class="stat-value">{counts["active"]}</div></div>'
        f'<div class="stat-card"><div class="stat-label">参考资料</div><div class="stat-value">{counts["reference"]}</div></div>'
        f'<div class="stat-card"><div class="stat-label">待接入</div><div class="stat-value">{counts["pending"]}</div></div>'
        "</section>"
        '<div class="toolbar">'
        '<div class="filter-pills" role="group" aria-label="按类型筛选">'
        f'<button class="pill-btn is-active" type="button" data-mode-filter="all">全部 ({len(sources)})</button>'
        f'<button class="pill-btn" type="button" data-mode-filter="active">自动采集 ({counts["active"]})</button>'
        f'<button class="pill-btn" type="button" data-mode-filter="reference">参考资料 ({counts["reference"]})</button>'
        f'<button class="pill-btn" type="button" data-mode-filter="pending">待接入 ({counts["pending"]})</button>'
        "</div>"
        '<input class="search-input" type="search" data-source-search '
        'placeholder="搜索来源、平台或状态..." aria-label="搜索订阅来源">'
        "</div>"
        '<div class="table-card">'
        '<table class="sources-table">'
        "<thead><tr><th>来源</th><th>平台</th><th>状态</th></tr></thead>"
        f'<tbody>{"".join(rows)}</tbody>'
        "</table>"
        '<div class="empty-state is-hidden" data-source-empty>'
        '<p class="empty-state-title">没有匹配的订阅来源</p>'
        '<p class="empty-state-desc">请切换分类或调整搜索词。</p>'
        "</div></div>"
        f'<p class="filter-status" data-source-status style="margin-top:12px;">显示 {len(sources)} / {len(sources)} 个来源</p>'
        "</main></div>"
    )
    return _page_shell(
        "订阅来源 · FeedMerge",
        f'FeedMerge 订阅清单：自动采集 {counts["active"]} 个，参考资料 {counts["reference"]} 个，待接入 {counts["pending"]} 个。',
        body_html,
        prefix="./",
        active_nav="sources",
    )


def _sync_static_assets(dist_dir):
    """复制共享 CSS/JS 与图标到静态产物目录。"""
    assets_out = dist_dir / "assets"
    assets_out.mkdir(parents=True, exist_ok=True)
    for filename in ("tokens.css", "site.css", "app.js"):
        shutil.copy2(ASSETS / filename, assets_out / filename)
    icon_src = PUBLIC / "icon.png"
    if icon_src.exists():
        shutil.copy2(icon_src, dist_dir / "icon.png")
    write(dist_dir / ".nojekyll", "")


def render(archive, sources, status, *, dist_dir=None, state_path=None):
    """更新纯静态 HTML 站点与归档 JSON。"""
    out_dir = Path(dist_dir) if dist_dir else DIST
    archive_path = Path(state_path) if state_path else STATE
    dates = sorted(archive, reverse=True)
    if dates and not status:
        status = archive[dates[0]].get("source_status", {})

    out_dir.mkdir(parents=True, exist_ok=True)
    _sync_static_assets(out_dir)

    daily_dir = out_dir / "daily"
    if daily_dir.exists():
        for stale in daily_dir.glob("*.html"):
            if stale.stem not in archive:
                stale.unlink()
    for day in dates:
        write(daily_dir / f"{day}.html", render_daily_html(archive[day], dates, archive, prefix="../", is_home=False))

    if dates:
        home_html = render_daily_html(archive[dates[0]], dates, archive, prefix="./", is_home=True)
    else:
        home_html = _render_empty_home()
    write(out_dir / "index.html", home_html)
    write(out_dir / "sources.html", render_sources_html(sources, status))

    archive_json = json.dumps({"version": 2, "days": archive}, ensure_ascii=False, indent=2) + "\n"
    write(archive_path, archive_json)
    write(out_dir / "archive-data.json", archive_json)
