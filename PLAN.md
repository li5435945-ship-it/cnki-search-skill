# 中文文献检索 Skill — 项目计划

> 项目名称：cnki-search-skill
> 创建日期：2026-06-02
> 目标：做一个 Claude Code Skill，支持检索中文文献（万方、维普、知网）

---

## 📌 项目概述

### 一句话描述
```
/cnki-search "研究主题" → 自动检索中文文献 → 输出结构化结果
/cnki-download "论文标题" → 自动查找合法全文 → 下载 PDF
```

### 解决的问题
- 中国研究生/博士生每天要用知网、万方、维普检索文献
- 目前没有好用的 AI 工具能直接检索这些平台
- 找到文献后，下载全文需要逐个平台查找，效率低
- 写综述、开题报告、文献调研是刚需

### 目标用户
- 研究生、博士生
- 高校教师
- 科研人员
- 需要中文文献的企业研究员

---

## 🎯 功能设计

### 核心功能

#### 1. 基础检索
```
/cnki-search "大语言模型在教育中的应用"
  ↓
输出：
┌─────────────────────────────────────────────────────────────┐
│ 序号 │ 标题                              │ 作者   │ 期刊     │ 年份 │ 被引 │
├─────────────────────────────────────────────────────────────┤
│ 1    │ 大语言模型在教育领域的应用研究     │ 张三   │ 电化教育 │ 2025 │ 12   │
│ 2    │ ChatGPT对高等教育的影响分析        │ 李四   │ 高教探索 │ 2024 │ 45   │
│ ...                                                          │
└─────────────────────────────────────────────────────────────┘
```

#### 2. 高级检索
```
/cnki-search "大语言模型" AND "教育" NOT "医疗" --year 2023-2026 --journal 核心 --limit 50
```

#### 3. 文献分析
```
/cnki-analyze "大语言模型在教育中的应用"
  ↓
输出：
- 高频关键词云
- 发表趋势图
- 核心作者统计
- 高被引文献 Top 10
- 研究热点分析
```

#### 4. 文献下载
```
/cnki-download "论文标题"
  ↓
自动检测并下载合法可访问的全文：
1. 开放获取（OA）版本
2. arXiv / SSRN / PMC 预印本
3. 作者主页 / ResearchGate
4. 机构仓储
  ↓
输出：PDF 文件 + 下载报告

/cnki-download "论文标题" --source arxiv       # 指定来源
/cnki-download "论文标题" --source researchgate
/cnki-download --batch papers.csv              # 批量下载
```

#### 5. 导出功能
```
/cnki-export --format csv    # 导出 CSV
/cnki-export --format bibtex # 导出 BibTeX
/cnki-export --format ris    # 导出 RIS（EndNote）
```

---

## 🔧 技术方案

### 检索数据源

| 优先级 | 数据源 | 接入方式 | 难度 | 稳定性 | 说明 |
|--------|--------|----------|------|--------|------|
| P0 | **万方** | API | ⭐⭐ | 高 | 有相对开放的接口 |
| P0 | **维普** | API | ⭐⭐ | 高 | 有检索接口 |
| P1 | **OpenAlex** | 官方 API | ⭐ | 很高 | 开放学术数据，免费 |
| P1 | **CrossRef** | 官方 API | ⭐ | 很高 | DOI 解析，元数据 |
| P2 | **知网** | Selenium | ⭐⭐⭐⭐ | 低 | 反爬严格，作为备选 |
| P3 | **百度学术** | 爬虫 | ⭐⭐⭐ | 中 | 聚合搜索 |

### 下载数据源（合法全文）

| 优先级 | 数据源 | 说明 | 难度 |
|--------|--------|------|------|
| P0 | **arXiv** | 预印本，完全免费 | ⭐ |
| P0 | **PubMed Central** | 生物医学 OA | ⭐ |
| P0 | **SSRN** | 社科预印本 | ⭐ |
| P1 | **Unpaywall** | 通过 DOI 查找 OA 版本 | ⭐ |
| P1 | **OpenAlex OA** | 开放获取元数据 | ⭐ |
| P2 | **ResearchGate** | 学术社交网络 | ⭐⭐ |
| P2 | **作者个人主页** | 爬取作者上传的 PDF | ⭐⭐ |
| P3 | **机构仓储** | 高校自建库 | ⭐⭐⭐ |

### 技术栈

```
cnki-search-skill/
├── skills/
│   └── cnki-search/
│       └── SKILL.md              ← Skill 定义（给 AI 看的说明书）
├── src/
│   └── cnki_search/
│       ├── __init__.py
│       ├── cli.py                ← 命令行入口
│       ├── providers/            ← 检索数据源适配器
│       │   ├── __init__.py
│       │   ├── base.py           ← 基类
│       │   ├── wanfang.py        ← 万方
│       │   ├── cqvip.py          ← 维普
│       │   ├── openalex.py       ← OpenAlex
│       │   ├── crossref.py       ← CrossRef
│       │   └── cnki.py           ← 知网（Selenium）
│       ├── downloaders/          ← 下载数据源适配器
│       │   ├── __init__.py
│       │   ├── base.py           ← 下载基类
│       │   ├── arxiv.py          ← arXiv
│       │   ├── pmc.py            ← PubMed Central
│       │   ├── ssrn.py           ← SSRN
│       │   ├── unpaywall.py      ← Unpaywall OA 查找
│       │   ├── researchgate.py   ← ResearchGate
│       │   └── doi_resolver.py   ← DOI 解析
│       ├── models.py             ← 数据模型（论文、作者等）
│       ├── search.py             ← 搜索逻辑
│       ├── download.py           ← 下载逻辑
│       ├── analyze.py            ← 分析功能
│       └── export.py             ← 导出功能
├── pyproject.toml                ← Python 包配置
├── README.md                     ← 项目说明（中英文）
├── PLAN.md                       ← 本文件
└── tests/                        ← 测试
```

### 依赖

```toml
[project]
dependencies = [
    "httpx",           # HTTP 客户端
    "pydantic",        # 数据模型
    "rich",            # 终端美化输出
    "click",           # CLI 框架
    "selenium",        # 知网爬虫（可选）
    "beautifulsoup4",  # HTML 解析
    "lxml",            # XML 解析
    "aiofiles",        # 异步文件操作
    "tqdm",            # 进度条
]
```

---

## 📅 开发计划

### 第一阶段：MVP（1-2 周）

**目标：** 能用万方+维普检索，输出基本结果

- [x] 搭建项目骨架（pyproject.toml、目录结构）
- [x] 实现数据模型（Paper、Author、Journal）
- [x] 实现万方检索 Provider
- [x] 实现维普检索 Provider
- [x] 实现基础 CLI（`cnki-search "关键词"`）
- [x] 编写 SKILL.md
- [x] 编写 README.md
- [x] 基本测试

### 第二阶段：增强（第 3 周）

**目标：** 加入更多数据源、下载功能和分析功能

- [x] 实现 OpenAlex Provider
- [x] 实现 CrossRef Provider
- [x] 实现高级检索（布尔逻辑、年份筛选、期刊筛选）
- [ ] 实现文献分析（关键词、趋势、被引）
- [x] 实现导出功能（CSV、BibTeX、RIS）
- [x] 实现 arXiv 下载器
- [x] 实现 PubMed Central 下载器
- [x] 实现 Unpaywall OA 查找
- [x] 实现批量下载功能
- [x] 完善 SKILL.md

### 第三阶段：知网（第 4 周）

**目标：** 加入知网支持（可选）

- [x] 实现知网 Selenium 爬虫
- [ ] 处理反爬（验证码、IP 限制）
- [x] 知网作为备选数据源
- [x] 错误处理和降级策略

### 第四阶段：发布（第 5 周）

**目标：** 准备发布到 GitHub

- [ ] 编写精美的 README（中英文双语）
- [ ] 准备 worked 案例
- [ ] 添加 badges
- [ ] 编写安装指南
- [ ] 测试跨平台兼容性
- [ ] 发布到 GitHub

---

## 📝 SKILL.md 设计

```markdown
---
name: cnki-search
description: 中文文献检索与下载，支持万方、维普、知网、arXiv 等
trigger: /cnki-search
---

# /cnki-search

检索中文学术文献，支持万方、维普、知网等数据库，并可下载合法可访问的全文。

## 安装

pip install cnki-search-skill

## 使用

### 检索文献

/cnki-search "研究主题"                    # 基础检索
/cnki-search "关键词" --limit 50           # 限制结果数量
/cnki-search "关键词" --year 2023-2026     # 按年份筛选
/cnki-search "关键词" --journal 核心        # 只搜核心期刊
/cnki-search "关键词" --provider wanfang   # 指定数据源

### 下载文献

/cnki-download "论文标题"                  # 自动查找并下载全文
/cnki-download "论文标题" --source arxiv   # 指定来源下载
/cnki-download --batch papers.csv          # 批量下载

### 导出文献

/cnki-export --format csv                  # 导出为 CSV
/cnki-export --format bibtex               # 导出为 BibTeX
/cnki-export --format ris                  # 导出为 RIS（EndNote）

## 输出格式

表格形式输出：
- 序号
- 标题
- 作者
- 期刊
- 年份
- 被引次数
- 摘要（可选）

## 数据源

### 检索数据源
- 万方数据（默认）
- 维普期刊
- 知网（需要 Selenium）
- OpenAlex（英文为主）
- CrossRef（DOI 解析）

### 下载数据源（合法全文）
- arXiv（预印本）
- PubMed Central（生物医学）
- SSRN（社科预印本）
- Unpaywall（OA 查找）
- ResearchGate（学术社交）
```

---

## 🎨 README 设计要点

### 标题
```markdown
# cnki-search-skill

[![Stars](https://img.shields.io/github/stars/li5435945-ship-it/cnki-search-skill?style=flat)](https://github.com/li5435945-ship-it/cnki-search-skill/stargazers)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**中文文献检索 Skill** — 一个 Claude Code Skill，支持检索万方、维普、知网等中文学术数据库。
```

### 亮点
- 一句话说清楚价值
- 安装简单（pip install + 一行命令）
- 支持多个数据源（万方、维普、知网）
- 支持合法全文下载（arXiv、PMC、SSRN 等）
- 输出格式化表格
- 支持导出（CSV、BibTeX、RIS）

### 多语言
- 中文（主要）
- 英文（翻译版）

---

## ⚠️ 风险和挑战

| 风险 | 影响 | 应对策略 |
|------|------|----------|
| 万方/维普接口变动 | 高 | 抽象 Provider 层，快速适配 |
| 知网反爬 | 中 | 知网作为可选，不依赖 |
| 法律风险 | 低 | 只检索元数据，不下载全文 |
| 数据源不可用 | 中 | 多数据源降级策略 |

---

## 📚 参考项目

- [literature-downloader-skill](https://github.com/Lucaswangzcx/literature-downloader-skill) — 65 Stars，英文文献检索
- [scholarly](https://github.com/scholarly-python-package/scholarly) — 1853 Stars，Google Scholar Python 库
- [translators_CN](https://github.com/l0o0/translators_CN) — 4668 Stars，Zotero 中文翻译器
- [OpenAlex](https://docs.openalex.org/) — 开放学术数据 API

---

## 🚀 下一步

1. 搭建项目骨架
2. 调研万方 API 接口
3. 调研维普 API 接口
4. 实现第一个 Provider
5. 编写 SKILL.md
