"""命令行接口"""

import asyncio
import sys
from typing import Optional

import click
from rich.console import Console
from rich.table import Table

from .download import DownloadManager
from .models import DataSource, DownloadSource, ExportFormat
from .search import SearchEngine

# 修复 Windows 编码问题
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

console = Console()


@click.group()
@click.option("--proxy", default=None, help="代理地址，如 http://127.0.0.1:7897")
@click.pass_context
def main(ctx: click.Context, proxy: Optional[str]):
    """cnki-search: 中文文献检索与下载工具"""
    ctx.ensure_object(dict)
    ctx.obj["proxy"] = proxy


@main.command()
@click.argument("query")
@click.option("--source", default="wanfang", help="数据源 (wanfang/cqvip/openalex/crossref)")
@click.option("--limit", default=20, help="返回结果数量")
@click.option("--year-from", default=None, type=int, help="起始年份")
@click.option("--year-to", default=None, type=int, help="结束年份")
@click.option("--journal", default=None, help="期刊筛选")
@click.pass_context
def search(
    ctx: click.Context,
    query: str,
    source: str,
    limit: int,
    year_from: Optional[int],
    year_to: Optional[int],
    journal: Optional[str],
):
    """搜索文献"""
    proxy = ctx.obj.get("proxy")

    # 解析数据源
    try:
        data_source = DataSource(source)
    except ValueError:
        console.print(f"[red]错误: 不支持的数据源 '{source}'[/red]")
        return

    # 执行搜索
    async def do_search():
        engine = SearchEngine(proxy=proxy)
        try:
            result = await engine.search(
                query=query,
                source=data_source,
                limit=limit,
                year_from=year_from,
                year_to=year_to,
                journal_filter=journal,
            )
            return result
        finally:
            await engine.close()

    result = asyncio.run(do_search())

    # 显示结果
    if not result.has_results:
        console.print(f"[yellow]未找到相关文献[/yellow]")
        return

    # 创建表格
    table = Table(title=f"搜索结果: {query}")
    table.add_column("序号", style="cyan", width=6)
    table.add_column("标题", style="white", max_width=50)
    table.add_column("作者", style="green", max_width=20)
    table.add_column("期刊", style="blue", max_width=20)
    table.add_column("年份", style="yellow", width=6)
    table.add_column("被引", style="red", width=6)

    for i, paper in enumerate(result.papers, 1):
        table.add_row(
            str(i),
            paper.title[:50] + ("..." if len(paper.title) > 50 else ""),
            paper.authors_str[:20] + ("..." if len(paper.authors_str) > 20 else ""),
            paper.journal_name[:20] + ("..." if len(paper.journal_name) > 20 else ""),
            paper.year_str,
            str(paper.citation_count),
        )

    console.print(table)
    console.print(f"\n共找到 [green]{result.total}[/green] 篇文献，显示前 [green]{len(result.papers)}[/green] 篇")
    console.print(f"搜索耗时: [yellow]{result.search_time:.2f}[/yellow] 秒")


@main.command()
@click.argument("title")
@click.option("--source", default=None, help="指定下载源 (arxiv/pmc/ssrn/unpaywall)")
@click.option("--doi", default=None, help="论文 DOI")
@click.option("--arxiv-id", default=None, help="arXiv ID")
@click.option("--output", default="./downloads", help="下载目录")
@click.pass_context
def download(ctx: click.Context, title: str, source: Optional[str], doi: Optional[str], arxiv_id: Optional[str], output: str):
    """下载论文全文"""
    proxy = ctx.obj.get("proxy")

    # 解析下载源
    download_source = None
    if source:
        try:
            download_source = DownloadSource(source)
        except ValueError:
            console.print(f"[red]错误: 不支持的下载源 '{source}'[/red]")
            return

    # 创建论文对象
    from .models import Author, Paper

    paper = Paper(
        title=title,
        authors=[Author(name="Unknown")],
        doi=doi,
    )

    # 如果提供了 arXiv ID，设置 source_url
    if arxiv_id:
        paper.source_url = f"https://arxiv.org/abs/{arxiv_id}"
        paper.doi = arxiv_id  # arXiv ID 也可以作为 DOI

    # 执行下载
    async def do_download():
        manager = DownloadManager(output_dir=output, proxy=proxy)
        try:
            result = await manager.download(paper, source=download_source)
            return result
        finally:
            await manager.close()

    result = asyncio.run(do_download())

    # 显示结果
    if result.success:
        console.print(f"[green]下载成功![/green]")
        console.print(f"文件路径: {result.file_path}")
        console.print(f"文件大小: {result.file_size / 1024:.2f} KB")
        console.print(f"下载耗时: {result.download_time:.2f} 秒")
    else:
        console.print(f"[red]下载失败: {result.error}[/red]")


@main.command()
@click.argument("query")
@click.option("--source", default="wanfang", help="数据源")
@click.option("--format", "fmt", default="csv", help="导出格式 (csv/bibtex/ris)")
@click.option("--output", default=None, help="输出文件路径")
@click.option("--limit", default=50, help="导出数量")
@click.pass_context
def export(ctx: click.Context, query: str, source: str, fmt: str, output: Optional[str], limit: int):
    """搜索并导出文献"""
    proxy = ctx.obj.get("proxy")

    # 解析数据源和格式
    try:
        data_source = DataSource(source)
    except ValueError:
        console.print(f"[red]错误: 不支持的数据源 '{source}'[/red]")
        return

    try:
        export_format = ExportFormat(fmt)
    except ValueError:
        console.print(f"[red]错误: 不支持的导出格式 '{fmt}'[/red]")
        return

    # 搜索文献
    async def do_export():
        engine = SearchEngine(proxy=proxy)
        try:
            result = await engine.search(query=query, source=data_source, limit=limit)
            return result
        finally:
            await engine.close()

    result = asyncio.run(do_export())

    if not result.has_results:
        console.print(f"[yellow]未找到相关文献[/yellow]")
        return

    # 生成输出文件名
    if output is None:
        output = f"cnki_export.{fmt}"

    # 导出
    if export_format == ExportFormat.CSV:
        _export_csv(result.papers, output)
    elif export_format == ExportFormat.BIBTEX:
        _export_bibtex(result.papers, output)
    elif export_format == ExportFormat.RIS:
        _export_ris(result.papers, output)

    console.print(f"[green]导出成功![/green]")
    console.print(f"文件路径: {output}")
    console.print(f"导出数量: {len(result.papers)} 篇")


def _export_csv(papers: list, output: str):
    """导出为 CSV 格式"""
    import csv

    with open(output, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["标题", "作者", "期刊", "年份", "卷", "期", "页码", "DOI", "被引次数", "摘要"])

        for paper in papers:
            writer.writerow([
                paper.title,
                paper.authors_str,
                paper.journal_name,
                paper.year_str,
                paper.volume or "",
                paper.issue or "",
                paper.pages or "",
                paper.doi or "",
                paper.citation_count,
                paper.abstract or "",
            ])


def _export_bibtex(papers: list, output: str):
    """导出为 BibTeX 格式"""
    with open(output, "w", encoding="utf-8") as f:
        for i, paper in enumerate(papers, 1):
            key = f"paper{i}"
            f.write(f"@article{{{key},\n")
            f.write(f"  title = {{{paper.title}}},\n")
            f.write(f"  author = {{{paper.authors_str}}},\n")
            if paper.journal:
                f.write(f"  journal = {{{paper.journal_name}}},\n")
            if paper.year:
                f.write(f"  year = {{{paper.year}}},\n")
            if paper.volume:
                f.write(f"  volume = {{{paper.volume}}},\n")
            if paper.issue:
                f.write(f"  number = {{{paper.issue}}},\n")
            if paper.pages:
                f.write(f"  pages = {{{paper.pages}}},\n")
            if paper.doi:
                f.write(f"  doi = {{{paper.doi}}},\n")
            f.write("}\n\n")


def _export_ris(papers: list, output: str):
    """导出为 RIS 格式"""
    with open(output, "w", encoding="utf-8") as f:
        for paper in papers:
            f.write("TY  - JOUR\n")
            f.write(f"TI  - {paper.title}\n")

            for author in paper.authors:
                f.write(f"AU  - {author.name}\n")

            if paper.journal:
                f.write(f"JO  - {paper.journal_name}\n")
            if paper.year:
                f.write(f"PY  - {paper.year}\n")
            if paper.volume:
                f.write(f"VL  - {paper.volume}\n")
            if paper.issue:
                f.write(f"IS  - {paper.issue}\n")
            if paper.pages:
                f.write(f"SP  - {paper.pages}\n")
            if paper.doi:
                f.write(f"DO  - {paper.doi}\n")
            if paper.abstract:
                f.write(f"AB  - {paper.abstract}\n")

            f.write("ER  - \n\n")


if __name__ == "__main__":
    main()
