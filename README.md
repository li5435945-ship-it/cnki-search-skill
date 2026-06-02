# cnki-search-skill

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/)
[![Claude Code](https://img.shields.io/badge/claude-code-5865F2.svg)](https://claude.ai/code)

**中文文献检索与下载 Skill** — 一个 Claude Code Skill，支持检索万方、OpenAlex、CrossRef 等学术数据库，并可下载合法可访问的全文。

> 🇨🇳 专为中国研究者设计 | 📚 支持多个学术数据库 | 📥 合法全文下载

---

## ✨ 功能特性

- 🔍 **文献检索** — 支持万方、OpenAlex、CrossRef 等数据源
- 📥 **全文下载** — 支持 arXiv、PubMed Central、SSRN、Unpaywall 等合法来源
- 📊 **文献导出** — 支持 CSV、BibTeX、RIS 格式
- 🤖 **AI 集成** — 作为 Claude Code Skill 使用，自然语言交互

---

## 📊 当前状态

### ✅ 已实现功能

| 功能 | 数据源 | 状态 | 说明 |
|------|--------|------|------|
| **搜索** | 万方 | ✅ 可用 | 需要 Selenium，中文论文 |
| **搜索** | OpenAlex | ✅ 可用 | API，英文为主 |
| **搜索** | CrossRef | ✅ 可用 | API，包含中文论文 |
| **下载** | arXiv | ✅ 可用 | 预印本，完全免费 |
| **下载** | PubMed Central | ✅ 可用 | 生物医学 OA |
| **下载** | SSRN | ✅ 可用 | 社科预印本 |
| **下载** | Unpaywall | ✅ 可用 | 通过 DOI 查找 OA |
| **导出** | CSV/BibTeX/RIS | ✅ 可用 | 三种格式 |

### ⚠️ 待改进功能

| 功能 | 数据源 | 状态 | 说明 |
|------|--------|------|------|
| **搜索** | 维普 | ⚠️ 待改进 | 反爬阻止 |
| **搜索** | 知网 | ⚠️ 待改进 | 安全验证 |
| **分析** | - | ⚠️ 待实现 | 文献分析功能 |
| **批量下载** | - | ⚠️ 待实现 | 批量下载优化 |

---

## 🚀 快速开始

### 安装

```bash
pip install cnki-search-skill
```

### 作为 Claude Code Skill 使用

1. 将 `skills/cnki-search/` 目录复制到 Claude Code skills 目录：

```bash
cp -r skills/cnki-search ~/.claude/skills/
```

2. 在 Claude Code 中使用：

```
/cnki-search "大语言模型在教育中的应用"
```

### 作为命令行工具使用

```bash
# 搜索文献
cnki-search search "大语言模型" --source openalex --limit 20

# 下载论文
cnki-search download "Attention Is All You Need" --arxiv-id 1706.03762

# 导出文献
cnki-search export "知识图谱" --format csv --limit 50
```

---

## 📖 使用说明

### 检索文献

```bash
# 基础检索（默认使用万方）
/cnki-search "研究主题"

# 指定数据源
/cnki-search "关键词" --source wanfang    # 万方（需要 Selenium）
/cnki-search "关键词" --source openalex   # OpenAlex（推荐）
/cnki-search "关键词" --source crossref   # CrossRef（推荐）

# 高级筛选
/cnki-search "关键词" --limit 50           # 限制结果数量
/cnki-search "关键词" --year-from 2020     # 从 2020 年开始
/cnki-search "关键词" --year-to 2026       # 到 2026 年
```

### 下载论文

```bash
# 指定 arXiv ID 下载
/cnki-download "论文标题" --arxiv-id 1706.03762

# 指定下载源
/cnki-download "论文标题" --source arxiv   # arXiv
/cnki-download "论文标题" --source pmc     # PubMed Central

# 指定下载目录
/cnki-download "论文标题" --output ./papers
```

### 导出文献

```bash
# 导出为 CSV
/cnki-export "研究主题" --format csv

# 导出为 BibTeX
/cnki-export "研究主题" --format bibtex

# 导出为 RIS（EndNote）
/cnki-export "研究主题" --format ris
```

---

## 📊 支持的数据源

### 检索数据源

| 数据源 | 说明 | 状态 |
|--------|------|------|
| **万方数据** | 中文期刊、学位论文 | ✅ 可用（需要 Selenium） |
| **OpenAlex** | 开放学术数据（英文为主） | ✅ 可用（API） |
| **CrossRef** | DOI 解析，元数据 | ✅ 可用（API） |
| **维普期刊** | 中文期刊 | ⚠️ 待改进（反爬） |
| **知网** | 中文学术数据库 | ⚠️ 待改进（安全验证） |

### 下载数据源

| 数据源 | 说明 | 状态 |
|--------|------|------|
| **arXiv** | 预印本，完全免费 | ✅ 可用 |
| **PubMed Central** | 生物医学 OA | ✅ 可用 |
| **SSRN** | 社科预印本 | ✅ 可用 |
| **Unpaywall** | 通过 DOI 查找 OA 版本 | ✅ 可用 |
| **ResearchGate** | 学术社交网络 | ✅ 可用 |

---

## 🛠️ 开发

### 环境准备

```bash
# 克隆项目
git clone https://github.com/li5435945-ship-it/cnki-search-skill.git
cd cnki-search-skill

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/macOS
# 或
venv\Scripts\activate     # Windows

# 安装依赖
pip install -e .

# 安装 Selenium（用于万方搜索）
pip install selenium webdriver-manager
```

### 运行测试

```bash
pytest tests/
```

### 项目结构

```
cnki-search-skill/
├── skills/
│   └── cnki-search/
│       └── SKILL.md              ← Skill 定义
├── src/
│   └── cnki_search/
│       ├── __init__.py
│       ├── cli.py                ← 命令行接口
│       ├── models.py             ← 数据模型
│       ├── search.py             ← 搜索逻辑
│       ├── download.py           ← 下载逻辑
│       ├── providers/            ← 检索数据源
│       │   ├── base.py
│       │   ├── wanfang.py        ✅ 万方（可用）
│       │   ├── cqvip.py          ⚠️ 维普（待改进）
│       │   ├── cnki.py           ⚠️ 知网（待改进）
│       │   ├── openalex.py       ✅ OpenAlex（可用）
│       │   └── crossref.py       ✅ CrossRef（可用）
│       └── downloaders/          ← 下载数据源
│           ├── base.py
│           ├── arxiv.py          ✅ arXiv（可用）
│           ├── pmc.py            ✅ PMC（可用）
│           ├── ssrn.py           ✅ SSRN（可用）
│           ├── unpaywall.py      ✅ Unpaywall（可用）
│           └── researchgate.py   ✅ ResearchGate（可用）
├── tests/                        ← 测试
├── pyproject.toml                ← 项目配置
└── README.md                     ← 本文件
```

---

## ⚠️ 注意事项

1. **合法使用** — 本工具只检索文献元数据，不绕过付费墙
2. **下载限制** — 下载功能只支持合法可访问的全文（开放获取、预印本等）
3. **万方搜索** — 需要安装 Selenium：`pip install selenium webdriver-manager`
4. **维普/知网** — 目前有反爬限制，后续版本会改进
5. **代理设置** — 如需使用代理，请添加 `--proxy http://127.0.0.1:7897` 参数

---

## 📝 更新日志

### v0.1.0 (2026-06-02)

- 🎉 初始版本
- ✅ 支持万方、OpenAlex、CrossRef 检索
- ✅ 支持 arXiv、PMC、SSRN、Unpaywall 下载
- ✅ 支持 CSV、BibTeX、RIS 导出
- ✅ 基本命令行接口
- ✅ Windows 编码修复
- ⚠️ 维普/知网待改进

---

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

---

## 📄 许可证

MIT License - 详见 [LICENSE](LICENSE) 文件

---

## 🔗 相关项目

- [literature-downloader-skill](https://github.com/Lucaswangzcx/literature-downloader-skill) — 英文文献检索 Skill
- [scholarly](https://github.com/scholarly-python-package/scholarly) — Google Scholar Python 库
- [OpenAlex](https://docs.openalex.org/) — 开放学术数据 API
- [Unpaywall](https://unpaywall.org/) — 开放获取文献查找
