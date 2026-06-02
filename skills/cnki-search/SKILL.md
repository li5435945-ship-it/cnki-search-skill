---
name: cnki-search
description: 中文文献检索与下载，支持万方、维普、知网、arXiv 等
trigger: /cnki-search
---

# /cnki-search

检索中文学术文献，支持万方、维普、知网等数据库，并可下载合法可访问的全文。

## 安装

```bash
pip install cnki-search-skill
```

## 使用

### 检索文献

```bash
/cnki-search "研究主题"                    # 基础检索（默认使用万方）
/cnki-search "关键词" --source wanfang     # 指定数据源
/cnki-search "关键词" --source cqvip       # 使用维普
/cnki-search "关键词" --source openalex    # 使用 OpenAlex
/cnki-search "关键词" --limit 50           # 限制结果数量
/cnki-search "关键词" --year-from 2020     # 从 2020 年开始
/cnki-search "关键词" --year-to 2026       # 到 2026 年
/cnki-search "关键词" --journal 核心        # 只搜核心期刊
```

### 下载论文

```bash
/cnki-download "论文标题"                  # 自动查找并下载全文
/cnki-download "论文标题" --source arxiv   # 从 arXiv 下载
/cnki-download "论文标题" --source pmc     # 从 PubMed Central 下载
/cnki-download "论文标题" --source ssrn    # 从 SSRN 下载
/cnki-download "论文标题" --output ./papers # 指定下载目录
```

### 导出文献

```bash
/cnki-export "研究主题" --format csv       # 导出为 CSV
/cnki-export "研究主题" --format bibtex    # 导出为 BibTeX
/cnki-export "研究主题" --format ris       # 导出为 RIS（EndNote）
/cnki-export "研究主题" --output refs.csv  # 指定输出文件
/cnki-export "研究主题" --limit 100        # 限制导出数量
```

## 输出格式

### 检索结果

表格形式输出：
- 序号
- 标题
- 作者
- 期刊
- 年份
- 被引次数

### 下载结果

- 下载成功：显示文件路径、文件大小、下载耗时
- 下载失败：显示错误信息

## 数据源

### 检索数据源

- **万方数据**（默认）— 中文期刊、学位论文
- **维普期刊** — 中文期刊
- **OpenAlex** — 开放学术数据（英文为主）
- **CrossRef** — DOI 解析，元数据

### 下载数据源（合法全文）

- **arXiv** — 预印本，完全免费
- **PubMed Central** — 生物医学 OA
- **SSRN** — 社科预印本
- **Unpaywall** — 通过 DOI 查找 OA 版本

## 注意事项

1. 本工具只检索文献元数据（标题、作者、摘要等），不绕过付费墙
2. 下载功能只支持合法可访问的全文（开放获取、预印本等）
3. 知网（CNKI）支持需要安装 selenium：`pip install cnki-search-skill[cnki]`
4. 如需使用代理，请添加 `--proxy http://127.0.0.1:7897` 参数

## 示例

### 示例 1：检索文献

```
用户：帮我搜索"大语言模型在教育中的应用"的相关文献

AI 执行：
/cnki-search "大语言模型在教育中的应用" --limit 20

输出：
┌────┬─────────────────────────────────────┬────────┬──────────┬──────┬──────┐
│ 序 │ 标题                                │ 作者   │ 期刊     │ 年份 │ 被引 │
├────┼─────────────────────────────────────┼────────┼──────────┼──────┼──────┤
│ 1  │ 大语言模型在教育领域的应用研究       │ 张三   │ 电化教育 │ 2025 │ 12   │
│ 2  │ ChatGPT对高等教育的影响分析          │ 李四   │ 高教探索 │ 2024 │ 45   │
│ ...│ ...                                 │ ...    │ ...      │ ...  │ ...  │
└────┴─────────────────────────────────────┴────────┴──────────┴──────┴──────┘
```

### 示例 2：下载论文

```
用户：帮我下载"Attention Is All You Need"这篇论文

AI 执行：
/cnki-download "Attention Is All You Need"

输出：
下载成功!
文件路径: ./downloads/2017_Attention_Is_All_You_Need.pdf
文件大小: 1234.56 KB
下载耗时: 2.34 秒
```

### 示例 3：导出文献

```
用户：帮我导出"知识图谱"相关的文献为 BibTeX 格式

AI 执行：
/cnki-export "知识图谱" --format bibtex --limit 50

输出：
导出成功!
文件路径: cnki_export.bibtex
导出数量: 50 篇
```
