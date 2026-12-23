# AGENTS.md — FeedMerge

公开信息源每日中文摘要与纯静态站点生成工具（Python 3.13，无需 Node.js，GitHub Actions 定时运行并部署至 GitHub Pages）。

## 关键目录与入口

- `sources.json` — 原始订阅源清单（`active` / `pending` / `reference`）
- `feedmerge/__main__.py` — CLI 入口（支持 `--date`、`--history-url`、`--render-only`、`--refresh`、`--check-sources`、`--site-url`）
- `feedmerge/collect.py` — 公开信息源采集与规范化
- `feedmerge/digest.py` — LLM 中文摘要生成（运行时需 `DEEPSEEK_API_KEY` / OpenAI 兼容配置）
- `feedmerge/pages.py` — HTML 页面渲染
- `feedmerge/feeds.py` — `feed.xml`、`sitemap.xml`、`robots.txt` 生成
- `feedmerge/site.py` — 存档加载、站点编排与产物输出至 `site/dist/`
- `feedmerge/assets/` — 静态前端资源（`app.js`、`site.css`、`tokens.css`）
- `tests/test_feedmerge.py` — `unittest` 单元测试
- `.github/workflows/pages.yml` — 每日简报生成与 GitHub Pages 部署
- `.github/workflows/llm-check.yml` — LLM 端点连通性手动检查
- `.github/workflows/ci.yml` — 离线单测与来源检查护栏（不读取 Secrets）
- `.github/workflows/deep-module-audit.yml` — 每周热点文件只读审计

## 协作与安全边界

- **密钥隔离**：严禁读取、打印、日志输出或提交 `.env`、`DEEPSEEK_API_KEY`、`OPENAI_API_KEY` 或任何私有订阅 URL/凭证。CI 与本地检查不得依赖 LLM Secret。
- **分支与 PR 纪律**：禁止直推 `main`、强推或未审合并；所有改动通过独立分支提 PR，目标分支为 `main`。
- **先验证后提交**：修改来源清单或核心逻辑后，按下方验证命令执行检查与单测，并如实区分本地已验证项与受网络/环境限制项。
- **防漂移**：改动命令行参数、`sources.json` 字段约定或部署行为时，在同一 PR 同步更新 `README.md` / `README.zh-CN.md`。

## 验证命令

```powershell
python -m feedmerge --check-sources
python -m unittest discover -s tests
```

## 协作规范

- **编码规范**：见 [CODING_STANDARDS.md](./CODING_STANDARDS.md)
- **PR 模板**：见 [.github/pull_request_template.md](./.github/pull_request_template.md)
