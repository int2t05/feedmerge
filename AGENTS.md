# AGENTS.md — FeedMerge

公开信息源每日中文摘要与纯静态站点生成工具（Python 3.13，无需 Node.js，GitHub Actions 定时运行并部署至 GitHub Pages）。跨仓库协作、PR 与审查规范见 `../AGENTS.md` 与 [CODING_STANDARDS.md](./CODING_STANDARDS.md)。

## 关键目录与入口

- `sources.json` — 订阅源清单（`active` / `pending` / `reference`）
- `feedmerge/` — `__main__.py`（CLI）、`collect.py`（采集）、`digest.py`（LLM 摘要，上限 `220` 字）、`pages.py`、`feeds.py`、`site.py`、`assets/`
- `tests/test_feedmerge.py` — `unittest` 单元测试
- `.github/workflows/` — `pages.yml`（每日部署）、`llm-check.yml`（端点探活）、`ci.yml`（离线单测）、`deep-module-audit.yml`

## 本仓硬约束

- **密钥隔离**：CI 与本地检查不得依赖 `DEEPSEEK_API_KEY` 或任何私有凭证；严禁读取、打印或提交 `.env`。
- **联网检查解耦**：`python -m feedmerge --check-sources` 会真实访问外部站点，仅按需手动诊断，不放在 PR 阻断 CI 中（日常源健康见 `sources.html`）。
- **防漂移**：改动 CLI 参数、`sources.json` 字段约定或部署行为时，同步更新 `README.md` / `README.zh-CN.md`。

## 验证命令

```powershell
python -m unittest discover -s tests
python -m feedmerge --check-sources   # 联网诊断，按需手动跑
```
