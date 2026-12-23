"""回归验证日期、来源引用、摘要安全边界与静态站点产物。"""

import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import Mock, patch
from xml.etree import ElementTree

import requests

from feedmerge.__main__ import ZONE, read_sources
from feedmerge.collect import collect, collect_one, make_entry, read_feed
from feedmerge.digest import summarize
from feedmerge.feeds import render_feed, render_robots, render_sitemap
from feedmerge.pages import platform_group, render_not_found_html
from feedmerge.site import render, render_daily_html, render_sources_html


def make_digest(day, items, status):
    """构造一份与真实存档同结构的单日简报。"""
    return {
        "date": day,
        "created_at": f"{day}T04:13:00+00:00",
        "collected": len(items),
        "successful_sources": sum(state.startswith("成功") for state in status.values()),
        "total_sources": len(status),
        "source_status": status,
        "items": items,
    }


class FeedMergeTest(unittest.TestCase):
    def test_source_inventory(self):
        sources = read_sources()
        self.assertGreaterEqual(len(sources), 49)
        self.assertTrue(any(source["mode"] == "active" for source in sources))

    def test_platform_group(self):
        self.assertEqual(platform_group("X · OpenAI"), "X")
        self.assertEqual(platform_group("微信公众号 · 知乎"), "公众号")
        self.assertEqual(platform_group("小宇宙 · 同作者播客"), "播客")
        self.assertEqual(platform_group("腾讯云开发者社区 · 同名专栏"), "专栏")
        self.assertEqual(platform_group("未知平台"), "其他")

    def test_x_rss_skips_reposts_with_another_author_url(self):
        response = Mock(url="https://fixupx.com/Jimmy/feed.xml")
        response.content = b"""<rss version="2.0"><channel><title>Jimmy</title>
          <item><title>Repost</title><link>https://x.com/other/status/1</link>
          <description>Other author</description>
          <pubDate>Thu, 26 Nov 2026 18:00:00 GMT</pubDate></item>
          <item><title>Original</title><link>https://fxtwitter.com/jimmy/status/2</link>
          <description>Author text</description>
          <pubDate>Thu, 26 Nov 2026 17:00:00 GMT</pubDate></item>
          </channel></rss>"""
        self.assertEqual([item.url for item in read_feed("Jimmy", response)], [
            "https://x.com/jimmy/status/2",
        ])
        response.url = "https://teapawt.org/jimmy/rss"
        response.content = response.content.replace(b"fxtwitter.com", b"teapawt.org")
        unavailable = requests.HTTPError(response=Mock(status_code=404))
        # 用 fxtwitter 作为首选域名的账号也必须走备用 RSS。
        source = {"name": "Jimmy", "adapter": "rss", "url": "https://fxtwitter.com/jimmy/feed.xml"}
        with patch("feedmerge.collect.fetch", side_effect=[unavailable, unavailable, response]) as fetcher:
            entries, _ = collect_one(source)
        self.assertEqual([call.args[0] for call in fetcher.call_args_list], [
            source["url"], "https://fixupx.com/jimmy/feed.xml", response.url,
        ])
        self.assertEqual([item.url for item in entries], ["https://x.com/jimmy/status/2"])

    def test_local_date_and_canonical_url(self):
        sources = [
            {"name": "甲", "adapter": "rss"},
            {"name": "乙", "adapter": "rss"},
        ]
        first = make_entry("甲", "https://fixupx.com/a/status/12?utm_source=test",
                           "日报", "摘要", "2026-11-26T16:10:00Z")
        duplicate = make_entry("乙", "https://x.com/a/status/12", "日报", "摘要",
                               "2026-11-26T17:10:00Z")
        old = make_entry("甲", "https://example.com/old", "昨日", "摘要", "2026-11-26T15:59:00Z")
        with patch("feedmerge.collect.collect_one", side_effect=[
            ([first, old], "成功"), ([duplicate], "成功")
        ]):
            entries, _ = collect(sources, date(2026, 11, 27), ZONE)
        self.assertEqual([entry.url for entry in entries], ["https://x.com/a/status/12"])

    def test_model_cannot_introduce_missing_reference(self):
        entry = make_entry("甲", "https://example.com/article", "标题", "概要", "2026-11-27T12:00:00+08:00")
        response = Mock(status_code=200)
        response.json.return_value = {"choices": [{"finish_reason": "stop", "message": {
            "content": json.dumps({"items": [{"summary": "摘要", "id": 2}]})
        }}]}
        with patch.dict("os.environ", {"DEEPSEEK_API_KEY": "fake-test-key"}):
            with patch("feedmerge.digest.requests.post", return_value=response):
                with self.assertRaisesRegex(ValueError, "引用超出"):
                    summarize([entry])

    def test_custom_openai_endpoint_and_model_from_env(self):
        entry = make_entry("甲", "https://example.com/article", "标题", "概要", "2026-11-27T12:00:00+08:00")
        response = Mock(status_code=200)
        response.json.return_value = {"choices": [{"finish_reason": "stop", "message": {
            "content": json.dumps({"items": [{"summary": "自定义网关摘要。", "id": 1}]})
        }}]}
        env = {
            "OPENAI_API_KEY": "custom-key",
            "OPENAI_BASE_URL": "https://gateway.example/v1/",
            "OPENAI_MODEL": "volcengine/deepseek-v4.1-flash",
        }
        with patch.dict("os.environ", env, clear=False):
            with patch("feedmerge.digest.requests.post", return_value=response) as post_mock:
                result = summarize([entry])
        self.assertEqual(result[0]["summary"], "自定义网关摘要。")
        self.assertEqual(post_mock.call_args.args[0], "https://gateway.example/v1/chat/completions")
        self.assertEqual(post_mock.call_args.kwargs["headers"]["Authorization"], "Bearer custom-key")
        self.assertEqual(post_mock.call_args.kwargs["json"]["model"], "volcengine/deepseek-v4.1-flash")

    def test_long_summary_with_english_terms_accepted(self):
        entry = make_entry("甲", "https://example.com/article", "标题", "概要", "2026-11-27T12:00:00+08:00")
        long_summary = "OpenAI 发布 Skydive 与 GPT-6.1 Terra，支持实时语音接管电脑操作。" + "A" * 100
        self.assertGreater(len(long_summary), 110)
        response = Mock(status_code=200)
        response.json.return_value = {"choices": [{"finish_reason": "stop", "message": {
            "content": json.dumps({"items": [{"summary": long_summary, "id": 1}]})
        }}]}
        with patch.dict("os.environ", {"DEEPSEEK_API_KEY": "fake-test-key"}):
            with patch("feedmerge.digest.requests.post", return_value=response):
                result = summarize([entry])
        self.assertEqual(result[0]["summary"], long_summary)

    def test_single_item_retry_recovers_from_invalid_length(self):
        entry = make_entry("甲", "https://example.com/article", "标题", "概要", "2026-11-27T12:00:00+08:00")
        side_effects = [ValueError("摘要长度无效（260 字）"), ValueError("摘要长度无效（240 字）"), {1: "精简后的有效摘要。"}]
        with patch.dict("os.environ", {"DEEPSEEK_API_KEY": "fake-test-key"}):
            with patch("feedmerge.digest.summarize_batch", side_effect=side_effects) as mock:
                result = summarize([entry])
        self.assertEqual(result[0]["summary"], "精简后的有效摘要。")
        self.assertEqual(mock.call_count, 3)

    def test_html_escapes_model_output_and_blocks_unsafe_url(self):
        digest = {
            "date": "2026-11-27", "collected": 2, "successful_sources": 1, "total_sources": 1,
            "items": [
                {"summary": "<script>x</script> \"title\" & more",
                 "source": {"name": "甲", "url": "https://example.com/article"}},
                {"summary": "危险协议过滤",
                 "source": {"name": "乙", "url": "javascript:alert(1)"}},
            ],
        }
        html_out = render_daily_html(digest, ["2026-11-27"], {"2026-11-27": digest})
        self.assertNotIn("<script>x</script>", html_out)
        self.assertIn("&lt;script&gt;x&lt;/script&gt;", html_out)
        self.assertIn('href="https://example.com/article"', html_out)
        self.assertNotIn("javascript:alert(1)", html_out)

    def test_archive_groups_by_month_and_marks_active_issue(self):
        archive = {
            "2026-11-30": make_digest("2026-11-30", [], {}),
            "2026-12-01": make_digest("2026-12-01", [], {}),
            "2026-12-02": make_digest("2026-12-02", [], {}),
        }
        dates = sorted(archive, reverse=True)
        html_out = render_daily_html(archive["2026-11-30"], dates, archive)
        self.assertEqual(html_out.count('<details class="archive-month" open>'), 1)
        self.assertIn("<summary><span>2026 年 11 月</span>", html_out)
        self.assertIn('<a class="archive-link is-active" href="../daily/2026-11-30.html" aria-current="page">',
                      html_out)
        self.assertIn('<option value="../daily/2026-11-30.html" selected>', html_out)
        self.assertIn("第 1 期", html_out)
        self.assertIn('<span class="page-weekday">星期一</span>', html_out)

    def test_render_writes_static_site_and_archive(self):
        archive = {
            "2026-11-27": make_digest(
                "2026-11-27",
                [{"summary": "测试摘要", "source": {"name": "甲", "url": "https://example.com/a"}}],
                {"甲": "成功，1 条可选"},
            )
        }
        sources = [{"name": "甲", "platform": "RSS", "mode": "active", "url": "https://example.com/feed"}]
        with tempfile.TemporaryDirectory() as tmp:
            dist_dir = Path(tmp) / "dist"
            state_path = Path(tmp) / "archive-data.json"
            (dist_dir / "daily").mkdir(parents=True)
            (dist_dir / "assets").mkdir()
            (dist_dir / "daily" / "2026-11-26.html").write_text("stale", encoding="utf-8")
            (dist_dir / "assets" / "old.css").write_text("stale", encoding="utf-8")
            render(archive, sources, {}, dist_dir=dist_dir, state_path=state_path)
            for relative in ("index.html", "sources.html", "404.html", "feed.xml", "sitemap.xml",
                             "robots.txt", "archive-data.json", "daily/2026-11-27.html",
                             "assets/tokens.css", "assets/site.css", "assets/app.js"):
                self.assertTrue((dist_dir / relative).exists(), relative)
            self.assertFalse((dist_dir / "daily" / "2026-11-26.html").exists())
            self.assertFalse((dist_dir / "assets" / "old.css").exists())
            self.assertIn("测试摘要", (dist_dir / "index.html").read_text(encoding="utf-8"))
            self.assertIn("status-badge--ok", render_sources_html(sources, {"甲": "成功，1 条可选"}))
            self.assertEqual(json.loads(state_path.read_text(encoding="utf-8"))["version"], 2)

    def test_sources_page_groups_platforms_and_tracks_recent_reads(self):
        sources = [
            {"name": "丙", "platform": "X · OpenAI", "mode": "active", "url": "https://x.com/c"},
            {"name": "甲", "platform": "微信公众号", "mode": "active", "url": "https://example.com/a"},
            {"name": "丁", "platform": "知乎", "mode": "pending", "note": "等待可追踪的个人订阅"},
        ]
        archive = {
            "2026-11-26": make_digest("2026-11-26", [], {"甲": "成功，3 条可选", "丙": "HTTP 500"}),
            "2026-11-27": make_digest("2026-11-27", [], {"甲": "HTTP 429"}),
        }
        html_out = render_sources_html(sources, archive["2026-11-27"]["source_status"], archive)
        # 分组按固定顺序：公众号在 X 之前，知乎排在其后。
        self.assertLess(html_out.index(">公众号<"), html_out.index(">X<"))
        self.assertLess(html_out.index(">X<"), html_out.index(">知乎<"))
        self.assertEqual(html_out.count('data-source-group'), 3)
        # 甲：前一期成功、最新一期失败；丙：前一期失败、最新一期无记录。
        self.assertIn('data-health="failed" data-search="甲 微信公众号 公众号 HTTP 429"', html_out)
        self.assertIn('data-health="idle" data-search="丙 X · OpenAI X"', html_out)
        self.assertIn('<li class="health-dot is-ok" title="2026-11-26 成功，3 条可选"></li>', html_out)
        self.assertIn('<li class="health-dot is-bad" title="2026-11-27 HTTP 429"></li>', html_out)
        self.assertIn('<li class="health-dot" title="2026-11-27 无记录"></li>', html_out)
        self.assertIn('data-mode-filter="failed">本期失败 (1)</button>', html_out)
        # 待接入条目只显示短标签，说明文字放在标签之外。
        self.assertIn('<span class="status-badge status-badge--warn">待接入</span>'
                      '<span class="status-note">等待可追踪的个人订阅</span>', html_out)

    def test_sources_page_describes_latest_issue(self):
        sources = [{"name": "甲", "platform": "微信公众号", "mode": "active", "url": "https://example.com/a"}]
        archive = {
            "2026-11-26": make_digest("2026-11-26", [], {"甲": "成功，1 条可选"}),
            "2026-11-27": make_digest("2026-11-27", [], {"甲": "HTTP 500"}),
        }
        with tempfile.TemporaryDirectory() as tmp:
            dist_dir = Path(tmp) / "dist"
            # 传入的是补跑旧日期时的状态，页面仍应展示最新一期的状态。
            render(archive, sources, archive["2026-11-26"]["source_status"],
                   dist_dir=dist_dir, state_path=Path(tmp) / "archive-data.json")
            sources_html = (dist_dir / "sources.html").read_text(encoding="utf-8")
        self.assertIn("最新一期 2026-11-27，自动采集源读取成功 0 / 1", sources_html)
        self.assertIn('<span class="status-badge status-badge--err">HTTP 500</span>', sources_html)

    def test_feed_sitemap_and_robots(self):
        archive = {
            "2026-11-27": make_digest(
                "2026-11-27",
                [
                    {"summary": "<b>加粗</b> & 符号", "source": {"name": "甲", "url": "https://example.com/a"}},
                    {"summary": "危险协议过滤", "source": {"name": "乙", "url": "javascript:alert(1)"}},
                ],
                {"甲": "成功，1 条可选"},
            )
        }
        dates = sorted(archive, reverse=True)
        base = "https://example.com/feedmerge"
        channel = ElementTree.fromstring(render_feed(archive, dates, base)).find("channel")
        self.assertEqual(channel.findtext("title"), "FeedMerge 每日简报")
        self.assertEqual(channel.findtext("link"), "https://example.com/feedmerge/")
        item = channel.find("item")
        self.assertEqual(item.findtext("link"), "https://example.com/feedmerge/daily/2026-11-27.html")
        self.assertEqual(item.findtext("guid"), item.findtext("link"))
        self.assertEqual(item.findtext("pubDate"), "Fri, 27 Nov 2026 04:13:00 GMT")
        # findtext 返回解析器解码一层后的文本，即 RSS 阅读器拿到的 HTML：
        # 摘要保持字面文本，来源是真正的链接，危险协议只留名称。
        description = item.findtext("description")
        self.assertIn("&lt;b&gt;加粗&lt;/b&gt; &amp; 符号", description)
        self.assertIn('<a href="https://example.com/a">甲</a>', description)
        self.assertIn("<span>乙</span>", description)
        self.assertNotIn("javascript:", description)
        self.assertNotIn("<b>加粗</b>", render_feed(archive, dates, base))

        urls = ElementTree.fromstring(render_sitemap(dates, base)).findall("{http://www.sitemaps.org/schemas/sitemap/0.9}url")
        self.assertEqual([url.findtext("{http://www.sitemaps.org/schemas/sitemap/0.9}loc") for url in urls], [
            "https://example.com/feedmerge/",
            "https://example.com/feedmerge/sources.html",
            "https://example.com/feedmerge/daily/2026-11-27.html",
        ])
        self.assertEqual(render_robots(base), "User-agent: *\nAllow: /\nSitemap: https://example.com/feedmerge/sitemap.xml\n")

    def test_site_url_without_trailing_slash(self):
        digest = make_digest("2026-11-27", [], {})
        base = "https://example.com/feedmerge"
        html_out = render_daily_html(digest, ["2026-11-27"], {"2026-11-27": digest}, site_url=base)
        self.assertIn('<link rel="canonical" href="https://example.com/feedmerge/daily/2026-11-27.html">', html_out)
        self.assertIn('<link rel="canonical" href="https://example.com/feedmerge/sources.html">',
                      render_sources_html([], {}, site_url=base))
        not_found = render_not_found_html(base)
        self.assertIn('href="https://example.com/feedmerge/assets/site.css"', not_found)
        self.assertIn('<link rel="canonical" href="https://example.com/feedmerge/404.html">', not_found)

    def test_digest_regenerates_only_missing_summary(self):
        entries = [
            make_entry(f"来源 {i}", f"https://example.com/{i}", "标题", "概要",
                       "2026-11-27T12:00:00+08:00")
            for i in range(12)
        ]
        with patch.dict("os.environ", {"DEEPSEEK_API_KEY": "fake-test-key"}):
            def generate(batch, key):
                return {
                    index: entry.source for index, entry in enumerate(batch, 1)
                    if entry != entries[2] or len(batch) == 1
                }

            with patch("feedmerge.digest.summarize_batch", side_effect=generate) as mock:
                self.assertEqual([point["summary"] for point in summarize(entries)], [
                    entry.source for entry in entries
                ])
                self.assertEqual(sorted(len(call.args[0]) for call in mock.call_args_list), [1, 2, 10])


if __name__ == "__main__":
    unittest.main()
