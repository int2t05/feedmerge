# CODING_STANDARDS.md — FeedMerge

## 模块与结构

- **Python 3.13**：保持纯 Python 技术栈与精简依赖（`requirements.txt`），不引入 Node.js 或非必要第三方库。
- **职责单一**：
  - `feedmerge/collect.py` 负责抓取、去重与时间戳归一化（北京时间 `Asia/Shanghai`）；
  - `feedmerge/digest.py` 负责 LLM 调用、引用校验与摘要安全边界；
  - `feedmerge/pages.py` 负责 HTML 页面渲染；
  - `feedmerge/feeds.py` 负责 RSS/Sitemap/Robots 输出；
  - `feedmerge/site.py` 负责存档合并与静态站点编排。
- **配置驱动**：订阅源增删改集中于 `sources.json`，保持 `name` 唯一、`mode` 与 `adapter` 符合 `read_sources()` 校验规则。

## 安全与隐私

- 严禁在代码、测试、日志或 PR 正文中硬编码、打印或提交 `DEEPSEEK_API_KEY`、`OPENAI_API_KEY` 或任何私密 URL/凭证。
- 单元测试中使用伪造 key 与 `unittest.mock` 隔离外部 LLM 和网络请求。
- 模型输出必须经过引用越界与结构校验，防止幻觉链接进入公开静态站点。

## 代码风格与注释

- 使用清晰、可读的命名与简洁函数结构，避免过度抽象。
- 默认使用简洁中文 docstring 与关键逻辑注释，说明业务约束、时区/去重语义与失败处理边界。
- 异常信息须简洁明确，避免泄露底层密钥或敏感请求头。

## 测试与验证

- 改动后至少运行：
  - `python -m unittest discover -s tests`
  - `python -m feedmerge --check-sources`（不调用 DeepSeek）
- 新增测试优先从模块公开接口验证行为与契约，避免脆弱的内部实现断言。

## Git 与 PR 规范

- 禁止直推 `main`；使用独立分支（如 `feat/...`、`fix/...`、`chore/...`）发起 PR。
- PR 正文按 [.github/pull_request_template.md](./.github/pull_request_template.md) 填写 `Summary`、`Evidence`、`Merge Danger`。
