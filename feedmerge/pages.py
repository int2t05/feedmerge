"""把摘要存档与订阅清单渲染为 HTML 页面（纯静态，无前端框架）。"""

import html
from collections import Counter
from datetime import date
from urllib.parse import urlparse


SITE_URL = "https://int2t05.github.io/feedmerge/"
REPO_URL = "https://github.com/int2t05/feedmerge"
WEEKDAYS = ("星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日")
WEEKDAYS_SHORT = ("周一", "周二", "周三", "周四", "周五", "周六", "周日")
TREND_ISSUES = 14
HEALTH_ISSUES = 7
MODE_LABELS = {"active": "自动采集", "reference": "参考资料", "pending": "待接入"}

# 平台归组：按平台名称前缀并入少数大类，用于简报标签、本期构成条和来源页分组。
PLATFORM_GROUPS = (
    ("微信公众号", "公众号"),
    ("X", "X"),
    ("即刻", "即刻"),
    ("小宇宙", "播客"),
    ("独立站", "独立站"),
    ("博客", "博客与社区"),
    ("CSDN", "博客与社区"),
    ("作者通讯", "博客与社区"),
    ("社区", "博客与社区"),
    ("腾讯云开发者社区", "专栏"),
    ("陀螺科技", "专栏"),
    ("知乎", "知乎"),
    ("飞书", "飞书"),
)
GROUP_ORDER = ("公众号", "X", "即刻", "播客", "独立站", "博客与社区", "专栏", "知乎", "飞书", "其他")

# 主题切换内联初始化脚本（置入 <head> 避免首屏闪烁）
THEME_INIT_SCRIPT = (
    "<script>(function(){try{var t=localStorage.getItem('feedmerge-theme');"
    "if(!t){t=window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';}"
    "document.documentElement.dataset.theme=t;}catch(e){document.documentElement.dataset.theme='light';}})();</script>"
)

ICON_SUN = (
    '<svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="12" cy="12" r="4"/>'
    '<path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>'
    "</svg>"
)
ICON_MOON = (
    '<svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>'
    "</svg>"
)
ICON_RSS = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M4 11a9 9 0 0 1 9 9M4 4a16 16 0 0 1 16 16"/><circle cx="5" cy="19" r="1"/>'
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


def site_root(site_url):
    """规范站点根地址，保证以斜杠结尾。"""
    return site_url.rstrip("/") + "/"


def platform_group(platform):
    """把来源平台归入展示用的大类。"""
    for prefix, group in PLATFORM_GROUPS:
        if str(platform).startswith(prefix):
            return group
    return "其他"


def _is_ok(state):
    """采集状态是否表示读取成功。"""
    return bool(state) and state.startswith("成功")


def _source_link(name, url, *, cls="source-link"):
    """来源名：有可用外链时渲染为新窗口链接，否则渲染为纯文本。"""
    href = safe_http_url(url)
    if not href:
        return f'<span class="{cls}">{esc(name)}</span>'
    return (
        f'<a class="{cls}" href="{esc(href)}" target="_blank" rel="noopener noreferrer">'
        f"<span>{esc(name)}</span>{ICON_EXTERNAL}</a>"
    )


def _page_shell(title, description, body_html, *, prefix, active_nav, canonical):
    """统一页面外壳：品牌条、磨砂导航栏、主内容与页脚。"""
    daily_cls = "nav-link is-active" if active_nav == "daily" else "nav-link"
    sources_cls = "nav-link is-active" if active_nav == "sources" else "nav-link"
    daily_aria = ' aria-current="page"' if active_nav == "daily" else ""
    sources_aria = ' aria-current="page"' if active_nav == "sources" else ""
    return f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="light">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <meta name="theme-color" content="#0e7c7b">
  <link rel="canonical" href="{esc(canonical)}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="FeedMerge">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:url" content="{esc(canonical)}">
  <meta name="twitter:card" content="summary">
  <link rel="alternate" type="application/rss+xml" title="FeedMerge 每日简报" href="{prefix}feed.xml">
  <link rel="icon" type="image/png" href="{prefix}icon.png">
  {THEME_INIT_SCRIPT}
  <link rel="stylesheet" href="{prefix}assets/tokens.css">
  <link rel="stylesheet" href="{prefix}assets/site.css">
</head>
<body>
  <a class="skip-link" href="#main">跳到正文</a>
  <div class="brand-bar" aria-hidden="true"></div>
  <header class="site-header">
    <div class="header-inner">
      <a class="brand-link" href="{prefix}index.html">
        <img class="brand-icon" src="{prefix}icon.png" alt="" width="24" height="24">
        <span>FeedMerge</span>
      </a>
      <nav class="site-nav" aria-label="主导航">
        <a class="{daily_cls}" href="{prefix}index.html"{daily_aria}>每日简报</a>
        <a class="{sources_cls}" href="{prefix}sources.html"{sources_aria}>订阅来源</a>
        <a class="nav-icon" href="{prefix}feed.xml" aria-label="RSS 订阅" title="RSS 订阅">{ICON_RSS}</a>
        <button class="theme-toggle" type="button" data-theme-toggle aria-label="切换主题" title="切换主题">
          {ICON_MOON}{ICON_SUN}
        </button>
      </nav>
    </div>
  </header>
  {body_html}
  <footer class="site-footer">
    <span>FeedMerge · 公开信息源每日一句摘要</span>
    <span class="footer-links">
      <a href="{prefix}sources.html">订阅来源</a>
      <a href="{prefix}feed.xml">RSS</a>
      <a href="{REPO_URL}" target="_blank" rel="noopener noreferrer">GitHub</a>
    </span>
    <span>按北京时间归档</span>
  </footer>
  <script src="{prefix}assets/app.js" defer></script>
</body>
</html>
"""


# ── 每日简报 ────────────────────────────────────────────────────────────────

def _month_label(key):
    """把 YYYY-MM 转为中文月份标题。"""
    year, month = key.split("-")
    return f"{year} 年 {int(month)} 月"


def _archive_link(day, count, active_day, prefix):
    """归档栏中的单日条目。"""
    cls = "archive-link is-active" if day == active_day else "archive-link"
    current = ' aria-current="page"' if day == active_day else ""
    weekday = WEEKDAYS_SHORT[date.fromisoformat(day).weekday()]
    return (
        f'<li><a class="{cls}" href="{prefix}daily/{esc(day)}.html"{current}>'
        f'<span class="archive-date">{esc(day[5:])}</span>'
        f'<span class="archive-weekday">{weekday}</span>'
        f'<span class="archive-count">{count}</span></a></li>'
    )


def _render_sidebar(dates, archive, active_day, prefix):
    """左侧历史归档栏：桌面端按月折叠，移动端收成日期下拉框。"""
    if not dates:
        return ""
    months = {}
    for day in dates:
        months.setdefault(day[:7], []).append(day)
    active_month = active_day[:7]
    sections = []
    options = []
    for key, days in months.items():
        label = esc(_month_label(key))
        open_attr = " open" if key == active_month else ""
        links = "".join(
            _archive_link(day, len(archive[day].get("items", [])), active_day, prefix) for day in days
        )
        sections.append(
            f'<details class="archive-month"{open_attr}>'
            f"<summary><span>{label}</span><span class=\"archive-month-count\">{len(days)} 期</span></summary>"
            f'<ul class="archive-list">{links}</ul></details>'
        )
        choices = "".join(
            f'<option value="{prefix}daily/{esc(day)}.html"'
            f'{" selected" if day == active_day else ""}>'
            f'{esc(day[5:])} {WEEKDAYS_SHORT[date.fromisoformat(day).weekday()]} · '
            f'{len(archive[day].get("items", []))} 条</option>'
            for day in days
        )
        options.append(f'<optgroup label="{label}">{choices}</optgroup>')
    return (
        '<aside class="archive-sidebar" aria-label="历史简报">'
        '<h2 class="sidebar-label">历史简报</h2>'
        f'<div class="archive-months">{"".join(sections)}</div>'
        '<label class="day-jumper">'
        '<span class="day-jumper-label">历史简报</span>'
        f'<select class="day-jumper-select" data-day-jump aria-label="选择历史简报日期">{"".join(options)}</select>'
        "</label>"
        "</aside>"
    )


def _render_digest_list(items, platform_of):
    """简报主体：每条一句摘要，下一行是平台标签与原文链接。"""
    rows = []
    for index, point in enumerate(items, 1):
        source = point["source"]
        group = platform_of.get(source["name"], "其他")
        search_key = esc(f'{point["summary"]} {source["name"]} {group}')
        rows.append(
            f'<li class="digest-item" data-digest-item data-search="{search_key}">'
            f'<span class="digest-index">{index:02d}</span>'
            '<div class="digest-body">'
            f'<p class="digest-summary">{esc(point["summary"])}</p>'
            '<div class="digest-source-row">'
            f'<span class="platform-chip" data-group="{esc(group)}">{esc(group)}</span>'
            f'{_source_link(source["name"], source.get("url"))}'
            "</div></div></li>"
        )
    return f'<ol class="digest-list">{"".join(rows)}</ol>'


def _render_pager(dates, day, prefix):
    """上一期（更早）与下一期（更新）导航。"""
    if day not in dates:
        return ""
    position = dates.index(day)
    parts = []
    if position + 1 < len(dates):
        older = dates[position + 1]
        parts.append(
            f'<a class="pager-link" rel="prev" href="{prefix}daily/{esc(older)}.html">'
            '<span class="pager-dir">← 上一期</span>'
            f'<span class="pager-date">{esc(older)}</span></a>'
        )
    if position > 0:
        newer = dates[position - 1]
        parts.append(
            f'<a class="pager-link pager-link--next" rel="next" href="{prefix}daily/{esc(newer)}.html">'
            '<span class="pager-dir">下一期 →</span>'
            f'<span class="pager-date">{esc(newer)}</span></a>'
        )
    return f'<nav class="pager" aria-label="期次导航">{"".join(parts)}</nav>' if parts else ""


def _render_composition(items, platform_of):
    """本期构成：按平台大类统计的堆叠条与图例。"""
    if not items:
        return ""
    counts = Counter(platform_of.get(point["source"]["name"], "其他") for point in items)
    ordered = sorted(counts.items(), key=lambda pair: (-pair[1], GROUP_ORDER.index(pair[0])))
    segments = "".join(
        f'<span class="mix-seg" data-group="{esc(group)}" style="flex-grow:{count}"></span>'
        for group, count in ordered
    )
    legend = "".join(
        f'<li><span class="mix-dot" data-group="{esc(group)}"></span>{esc(group)} <b>{count}</b></li>'
        for group, count in ordered
    )
    label = esc("，".join(f"{group} {count} 条" for group, count in ordered))
    return (
        f'<div class="mix-bar" role="img" aria-label="本期构成：{label}">{segments}</div>'
        f'<ul class="mix-legend">{legend}</ul>'
    )


def _render_trend(dates, archive, active_day, prefix):
    """近若干期的摘要条数趋势，每根柱链接到当期。"""
    recent = dates[:TREND_ISSUES]
    if len(recent) < 2:
        return ""
    counts = [len(archive[day].get("items", [])) for day in recent]
    peak = max(max(counts), 1)
    bars = []
    for day, count in zip(reversed(recent), reversed(counts), strict=True):
        cls = "trend-bar is-active" if day == active_day else "trend-bar"
        current = ' aria-current="page"' if day == active_day else ""
        bars.append(
            f'<li><a class="{cls}" href="{prefix}daily/{esc(day)}.html"{current}'
            f' style="--h:{round(count / peak * 100)}%" title="{esc(day)} · {count} 条">'
            f'<span class="visually-hidden">{esc(day)}，{count} 条</span></a></li>'
        )
    return (
        '<section class="rail-card">'
        '<h2 class="rail-title">近期各期</h2>'
        f'<ol class="trend">{"".join(bars)}</ol>'
        f'<div class="trend-axis"><span>{esc(recent[-1][5:])}</span><span>{esc(recent[0][5:])}</span></div>'
        "</section>"
    )


def _render_right_rail(digest, items, dates, archive, day, prefix, platform_of):
    """右侧概览栏：本期数据、近期趋势与刊物说明。"""
    total_src = int(digest.get("total_sources", 0))
    ok_src = int(digest.get("successful_sources", 0))
    failed = max(total_src - ok_src, 0)
    share = round(ok_src / total_src * 100) if total_src else 0
    sources_count = len({point["source"]["name"] for point in items})
    collect_html = ""
    if total_src:
        collect_html = (
            '<div class="collect">'
            '<div class="collect-head"><span>读取成功</span>'
            f'<span class="collect-num"><b>{ok_src}</b> / {total_src}</span></div>'
            f'<div class="meter" role="img" aria-label="读取成功 {ok_src} 个，共 {total_src} 个订阅源">'
            f'<span class="meter-fill" style="width:{share}%"></span></div>'
            f'<p class="rail-note">{failed} 个源读取失败</p>'
            "</div>"
        )
    return (
        '<aside class="right-rail" aria-label="本期概览">'
        '<section class="rail-card">'
        '<h2 class="rail-title">本期数据</h2>'
        f'<p class="rail-lead"><b class="rail-figure">{len(items)}</b> 条摘要'
        f'<span class="rail-sub">来自 {sources_count} 个来源</span></p>'
        f"{_render_composition(items, platform_of)}"
        f"{collect_html}"
        f'<a class="rail-cta" href="{prefix}sources.html">查看来源状态 →</a>'
        "</section>"
        f"{_render_trend(dates, archive, day, prefix)}"
        '<section class="rail-card">'
        '<h2 class="rail-title">关于本刊</h2>'
        '<p class="rail-note">按北京时间汇总昨日公开信息源，每个有更新的来源精选一条独立内容，'
        "附一句中文摘要与原文直链。</p>"
        "</section>"
        "</aside>"
    )


def render_daily_html(digest, dates, archive, *, prefix="../", is_home=False, sources=(), site_url=SITE_URL):
    """渲染单日简报页面（首页与 daily/YYYY-MM-DD.html 共用）。"""
    day = digest["date"]
    items = digest.get("items", [])
    platform_of = {source["name"]: platform_group(source["platform"]) for source in sources}
    total_src = int(digest.get("total_sources", 0))
    ok_src = int(digest.get("successful_sources", 0))
    weekday = WEEKDAYS[date.fromisoformat(day).weekday()]
    issue_no = len(dates) - dates.index(day) if day in dates else 0

    if items:
        toolbar_html = (
            '<div class="toolbar">'
            '<div class="search-box">'
            '<input class="search-input" type="search" data-digest-search '
            'placeholder="按关键词、来源或平台筛选本期简报..." aria-label="筛选本期简报">'
            '<kbd class="search-kbd" aria-hidden="true">/</kbd>'
            "</div>"
            f'<span class="filter-status" data-filter-status>共 {len(items)} 条</span>'
            "</div>"
        )
        list_html = (
            '<div class="digest-card">'
            f"{_render_digest_list(items, platform_of)}"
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

    kicker = "最新简报" if is_home else "每日简报"
    meta = [f"第 {issue_no} 期", "北京时间", f"{len(items)} 条摘要"]
    if total_src:
        meta.append(f"读取 {ok_src} / {total_src} 个订阅源")
    meta_html = '<span class="meta-sep">·</span>'.join(f"<span>{esc(part)}</span>" for part in meta)
    body_html = (
        '<div class="page-shell">'
        f"{_render_sidebar(dates, archive, day, prefix)}"
        '<main class="main-column" id="main">'
        '<header class="page-head">'
        f'<div class="page-kicker">{kicker}</div>'
        '<h1 class="page-title">'
        f'<span class="page-date">{esc(day)}</span><span class="page-weekday">{weekday}</span>'
        "</h1>"
        f'<div class="page-meta">{meta_html}</div>'
        "</header>"
        f"{toolbar_html}{list_html}{_render_pager(dates, day, prefix)}"
        "</main>"
        f"{_render_right_rail(digest, items, dates, archive, day, prefix, platform_of)}"
        "</div>"
    )
    page_title = "FeedMerge · 每日简报" if is_home else f"{day} 每日简报 · FeedMerge"
    root = site_root(site_url)
    canonical = root if is_home else f"{root}daily/{day}.html"
    return _page_shell(
        page_title,
        f"{day} 公开信息源中文简报，共 {len(items)} 条摘要。",
        body_html,
        prefix=prefix,
        active_nav="daily",
        canonical=canonical,
    )


def render_empty_home(site_url=SITE_URL):
    """尚无任何归档数据时的首页空状态。"""
    body_html = (
        '<div class="page-shell page-shell--single"><main class="main-column" id="main">'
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
        canonical=site_root(site_url),
    )


# ── 订阅来源 ────────────────────────────────────────────────────────────────

def _status_badge_class(state_text):
    """根据采集状态返回语义徽章样式。"""
    if _is_ok(state_text):
        return "status-badge status-badge--ok"
    if any(word in state_text for word in ("失败", "错误", "超时", "HTTP", "异常", "不可用")):
        return "status-badge status-badge--err"
    return "status-badge status-badge--muted"


def _render_health(records):
    """来源近若干期的读取记录点（左旧右新）。"""
    dots = []
    for day, state in records:
        if state is None:
            cls, label = "health-dot", "无记录"
        elif _is_ok(state):
            cls, label = "health-dot is-ok", state
        else:
            cls, label = "health-dot is-bad", state
        dots.append(f'<li class="{cls}" title="{esc(f"{day} {label}")}"></li>')
    return f'<ol class="health" aria-label="近 {len(records)} 期读取记录">{"".join(dots)}</ol>'


def _render_source_row(source, status, archive, dates):
    """来源表格的单行：名称、平台、近期读取记录与状态。"""
    mode = source["mode"]
    name = source["name"]
    platform = source["platform"]
    group = platform_group(platform)
    if mode == "active":
        state = status.get(name)
        if state is None:
            health = "idle"
            badge = '<span class="status-badge status-badge--muted">本期未采集</span>'
        else:
            health = "ok" if _is_ok(state) else "failed"
            badge = f'<span class="{_status_badge_class(state)}">{esc(state)}</span>'
        records = [(day, archive[day].get("source_status", {}).get(name)) for day in reversed(dates[:HEALTH_ISSUES])]
        health_html = _render_health(records)
    else:
        health = ""
        label = MODE_LABELS[mode]
        badge_cls = "status-badge status-badge--warn" if mode == "pending" else "status-badge status-badge--muted"
        note = source.get("note")
        note_html = f'<span class="status-note">{esc(note)}</span>' if note else ""
        badge = f'<span class="{badge_cls}">{label}</span>{note_html}'
        health_html = ""
    search_key = esc(" ".join(filter(None, (name, platform, group, status.get(name), source.get("note")))))
    return (
        f'<tr data-source-row data-mode="{esc(mode)}" data-health="{health}" data-search="{search_key}">'
        f"<td>{_source_link(name, source.get('url'), cls='source-link source-name')}</td>"
        f'<td class="platform-cell">{esc(platform)}</td>'
        f"<td>{health_html}</td>"
        f"<td>{badge}</td>"
        "</tr>"
    )


def _group_sources(sources):
    """按平台大类分组，组内保持清单原有顺序。"""
    groups = {}
    for source in sources:
        groups.setdefault(platform_group(source["platform"]), []).append(source)
    return [(name, groups[name]) for name in GROUP_ORDER if name in groups]


def render_sources_html(sources, status, archive=None, *, site_url=SITE_URL):
    """渲染订阅来源清单页面（平台分组、近期读取记录、状态徽章与即时筛选）。"""
    archive = archive or {}
    dates = sorted(archive, reverse=True)
    counts = {mode: sum(source["mode"] == mode for source in sources) for mode in MODE_LABELS}
    active = [source for source in sources if source["mode"] == "active"]
    ok_count = sum(_is_ok(status.get(source["name"])) for source in active)
    failed_count = sum(
        source["name"] in status and not _is_ok(status[source["name"]]) for source in active
    )

    sections = []
    for group, members in _group_sources(sources):
        group_active = [source for source in members if source["mode"] == "active"]
        group_ok = sum(_is_ok(status.get(source["name"])) for source in group_active)
        summary = f"{len(members)} 个来源"
        if group_active:
            summary += f" · 本期成功 {group_ok} / {len(group_active)}"
        rows = "".join(_render_source_row(source, status, archive, dates) for source in members)
        sections.append(
            '<tbody data-source-group>'
            f'<tr class="group-row"><th colspan="4" scope="colgroup">'
            f'<span class="mix-dot" data-group="{esc(group)}"></span>'
            f'<span class="group-name">{esc(group)}</span><span class="group-meta">{summary}</span>'
            f"</th></tr>{rows}</tbody>"
        )

    latest = f"最新一期 {dates[0]}，" if dates else ""
    pills = [
        ("all", f"全部 ({len(sources)})"),
        ("active", f"自动采集 ({counts['active']})"),
    ]
    if failed_count:
        pills.append(("failed", f"本期失败 ({failed_count})"))
    pills += [
        ("reference", f"参考资料 ({counts['reference']})"),
        ("pending", f"待接入 ({counts['pending']})"),
    ]
    pills_html = "".join(
        f'<button class="pill-btn{" is-active" if key == "all" else ""}" type="button" '
        f'data-mode-filter="{key}">{label}</button>'
        for key, label in pills
    )
    body_html = (
        '<div class="page-shell page-shell--single"><main class="main-column" id="main">'
        '<header class="page-head">'
        '<div class="page-kicker">订阅清单</div>'
        '<h1 class="page-title">订阅来源</h1>'
        f'<p class="page-meta">{latest}自动采集源读取成功 {ok_count} / {len(active)}，'
        f"参考资料 {counts['reference']} 个，待接入 {counts['pending']} 个。</p>"
        "</header>"
        '<section class="stats-grid" aria-label="来源统计">'
        f'<div class="stat-card"><div class="stat-label">自动采集</div><div class="stat-value">{counts["active"]}</div></div>'
        f'<div class="stat-card"><div class="stat-label">本期读取成功</div><div class="stat-value">{ok_count}</div></div>'
        f'<div class="stat-card"><div class="stat-label">参考资料</div><div class="stat-value">{counts["reference"]}</div></div>'
        f'<div class="stat-card"><div class="stat-label">待接入</div><div class="stat-value">{counts["pending"]}</div></div>'
        "</section>"
        '<div class="toolbar">'
        f'<div class="filter-pills" role="group" aria-label="按类型筛选">{pills_html}</div>'
        '<div class="search-box">'
        '<input class="search-input" type="search" data-source-search '
        'placeholder="搜索来源、平台或状态..." aria-label="搜索订阅来源">'
        '<kbd class="search-kbd" aria-hidden="true">/</kbd>'
        "</div></div>"
        '<div class="table-card">'
        '<table class="sources-table">'
        '<thead><tr><th scope="col">来源</th><th scope="col">平台</th>'
        '<th scope="col">近 7 期</th><th scope="col">状态</th></tr></thead>'
        f'{"".join(sections)}'
        "</table>"
        '<div class="empty-state is-hidden" data-source-empty>'
        '<p class="empty-state-title">没有匹配的订阅来源</p>'
        '<p class="empty-state-desc">请切换分类或调整搜索词。</p>'
        "</div></div>"
        '<div class="table-foot">'
        f'<span class="filter-status" data-source-status>显示 {len(sources)} / {len(sources)} 个来源</span>'
        '<ul class="health-legend" aria-label="读取记录图例">'
        '<li><span class="health-dot is-ok"></span>读取成功</li>'
        '<li><span class="health-dot is-bad"></span>读取失败</li>'
        '<li><span class="health-dot"></span>无记录</li>'
        "<li>左旧右新</li></ul>"
        "</div></main></div>"
    )
    return _page_shell(
        "订阅来源 · FeedMerge",
        f'FeedMerge 订阅清单：自动采集 {counts["active"]} 个，参考资料 {counts["reference"]} 个，'
        f'待接入 {counts["pending"]} 个。',
        body_html,
        prefix="./",
        active_nav="sources",
        canonical=f"{site_root(site_url)}sources.html",
    )


def render_not_found_html(site_url):
    """404 页面。GitHub Pages 对任意缺失路径返回它，因此资源使用绝对地址。"""
    root = site_root(site_url)
    body_html = (
        '<div class="page-shell page-shell--single page-shell--narrow"><main class="main-column" id="main">'
        '<header class="page-head">'
        '<div class="page-kicker">404</div>'
        '<h1 class="page-title">找不到这个页面</h1>'
        '<p class="page-meta">地址可能已变更，或这一期简报尚未发布。</p>'
        "</header>"
        '<div class="digest-card"><div class="empty-state">'
        '<p class="empty-state-title">回到每日简报</p>'
        '<p class="empty-state-desc">最新一期与全部历史简报都在首页。</p>'
        f'<a class="empty-state-link" href="{esc(root)}">前往首页 →</a>'
        "</div></div></main></div>"
    )
    return _page_shell(
        "页面不存在 · FeedMerge",
        "找不到这个页面，回到 FeedMerge 每日简报首页。",
        body_html,
        prefix=root,
        active_nav="",
        canonical=f"{root}404.html",
    )
