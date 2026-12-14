# FeedMerge

[English](README.md) | 简体中文

[![Live Site](https://img.shields.io/badge/Live-GitHub%20Pages-0e7c7b?style=flat-square)](https://int2t05.github.io/feedmerge/)
[![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green?style=flat-square)](LICENSE)

FeedMerge 订阅公开信息源，用 DeepSeek Flash 为当天有更新的每个来源写一句中文摘要并附原文链接，生成纯静态站点发布到 GitHub Pages。

## 运行

需要 Python 3.13，无需 Node.js。

~~~powershell
python -m pip install -r requirements.txt
python -m feedmerge --check-sources   # 只检查来源，不调用 DeepSeek
python -m feedmerge                   # 需已在环境中注入 DEEPSEEK_API_KEY
python -m http.server 8000 -d site/dist
~~~

默认汇总北京时间昨天发布的内容。常用参数：`--date` 指定日期，`--refresh` 重采已有日期，`--render-only` 只重建站点，`--history-url` 从已发布存档读取历史，`--site-url` 指定站点根地址。测试：`python -m unittest discover -s tests`。

产物在 `site/dist/`：首页、`daily/`、`sources.html`、`404.html`、`feed.xml`（每期一个 RSS 条目）、`sitemap.xml`、`robots.txt`、`archive-data.json`。代码分工：`collect.py` 采集，`digest.py` 摘要，`pages.py` 页面，`feeds.py` 订阅与检索文件，`site.py` 编排。

## 订阅

[sources.json](sources.json) 是原始清单（128 条：121 active / 4 pending / 3 reference）；站点的订阅页按平台分组显示启用来源的状态和最近几期的读取记录。新增来源：填写 `url`，把 `adapter` 设为 `rss`、`mode` 设为 `active`，再运行 `--check-sources`。私有地址和凭证留在本机。

- **X**：读取 FxEmbed RSS，只保留所订阅账号的原帖，不可用时换备用 RSS。
- **微信公众号**：使用经实测的公开 RSS，保留微信原文链接。
- **即刻、小宇宙**：读取公开分享页的原帖或免费节目简介。
- **独立站、公开专栏**：优先 RSS/Atom；产品沉思录和陀螺科技取正文，腾讯云取列表摘要。
- **知乎**：待确认能返回正文、日期和原文链接的入口。
- **飞书**：需开放平台读取权限，清单中作为参考入口。

采集无需购买 API 密钥，DeepSeek 摘要按用量计费。未收录的公众号可用 [WeRSS 自托管](https://github.com/rachelos/we-mp-rss/blob/main/README.zh-CN.md)（需微信扫码授权）或 [今天看啥](https://www.jintiankansha.me/help/start) 生成 RSS，两者尚未接入。

## 部署

仓库 Pages 的构建来源设为 GitHub Actions，并在 Actions Secrets 配置 `DEEPSEEK_API_KEY`。工作流在北京时间 08:13、12:37、19:19 定时运行（push `main` 也触发），汇总昨天：读取线上 `archive-data.json` 合并历史后发布，当天已有日报时复用存档，`--refresh` 才重新采集。摘要生成失败时在部署前停止，线上保持上一版。公开站点只发布简短摘要、原文链接和来源状态。

## 许可

[MIT](LICENSE)
