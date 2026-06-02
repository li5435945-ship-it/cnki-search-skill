"""ResearchGate 下载器"""

import re
import time
from typing import Optional

from ..models import DownloadResult, DownloadSource, Paper
from .base import BaseDownloader


class ResearchGateDownloader(BaseDownloader):
    """ResearchGate 下载器

    注意：ResearchGate 的下载需要登录，这里只提供查找功能。
    实际下载可能需要用户手动操作。
    """

    BASE_URL = "https://www.researchgate.net"

    @property
    def name(self) -> str:
        return "ResearchGate"

    @property
    def source(self) -> DownloadSource:
        return DownloadSource.RESEARCHGATE

    async def can_download(self, paper: Paper) -> bool:
        """
        检查是否可以从 ResearchGate 查找

        Args:
            paper: 论文对象

        Returns:
            bool: 是否可以查找
        """
        # 需要有标题才能搜索
        return paper.title is not None and len(paper.title) > 0

    async def download(self, paper: Paper) -> DownloadResult:
        """
        从 ResearchGate 查找论文

        Args:
            paper: 论文对象

        Returns:
            DownloadResult: 下载结果
        """
        start_time = time.time()

        if not paper.title:
            return DownloadResult(
                paper=paper,
                success=False,
                source=self.source,
                error="缺少论文标题",
                download_time=time.time() - start_time,
            )

        try:
            client = await self.get_client()

            # 搜索论文
            search_url = f"{self.BASE_URL}/search?q={paper.title}"
            response = await client.get(search_url)
            response.raise_for_status()

            # 解析搜索结果
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(response.text, "lxml")

            # 查找论文链接
            paper_link = self._find_paper_link(soup, paper.title)
            if not paper_link:
                return DownloadResult(
                    paper=paper,
                    success=False,
                    source=self.source,
                    error="未在 ResearchGate 找到该论文",
                    download_time=time.time() - start_time,
                )

            # 访问论文页面
            paper_url = f"{self.BASE_URL}{paper_link}"
            response = await client.get(paper_url)
            response.raise_for_status()

            # 查找 PDF 下载链接
            soup = BeautifulSoup(response.text, "lxml")
            pdf_link = self._find_pdf_link(soup)

            if not pdf_link:
                return DownloadResult(
                    paper=paper,
                    success=False,
                    source=self.source,
                    error="论文存在但无法下载 PDF（可能需要登录）",
                    download_time=time.time() - start_time,
                )

            # 下载 PDF
            if not pdf_link.startswith("http"):
                pdf_link = f"{self.BASE_URL}{pdf_link}"

            response = await client.get(pdf_link)
            response.raise_for_status()

            # 保存文件
            filename = self._get_filename(paper)
            file_path = self.output_dir / filename
            file_path.write_bytes(response.content)

            return DownloadResult(
                paper=paper,
                success=True,
                source=self.source,
                file_path=str(file_path),
                file_size=len(response.content),
                download_time=time.time() - start_time,
            )

        except Exception as e:
            return DownloadResult(
                paper=paper,
                success=False,
                source=self.source,
                error=str(e),
                download_time=time.time() - start_time,
            )

    def _find_paper_link(self, soup, title: str) -> Optional[str]:
        """在搜索结果中查找论文链接"""
        # 查找所有论文链接
        links = soup.find_all("a", href=re.compile(r"/publication/\d+"))

        for link in links:
            link_title = link.get_text(strip=True)
            # 简单匹配标题
            if self._titles_match(link_title, title):
                return link.get("href")

        # 如果没有精确匹配，返回第一个结果
        if links:
            return links[0].get("href")

        return None

    def _find_pdf_link(self, soup) -> Optional[str]:
        """在论文页面中查找 PDF 下载链接"""
        # 查找 PDF 下载按钮
        pdf_buttons = soup.find_all("a", string=re.compile(r"Download|PDF|下载", re.IGNORECASE))

        for button in pdf_buttons:
            href = button.get("href", "")
            if ".pdf" in href.lower() or "download" in href.lower():
                return href

        # 查找带有 PDF 类名的链接
        pdf_links = soup.find_all("a", class_=re.compile(r"pdf|download", re.IGNORECASE))
        if pdf_links:
            return pdf_links[0].get("href")

        return None

    def _titles_match(self, title1: str, title2: str) -> bool:
        """简单匹配两个标题"""
        # 清理标题
        def clean(t):
            return re.sub(r"[^\w\s]", "", t.lower()).strip()

        clean1 = clean(title1)
        clean2 = clean(title2)

        # 检查是否包含
        if clean1 in clean2 or clean2 in clean1:
            return True

        # 检查相似度（简单的词重叠）
        words1 = set(clean1.split())
        words2 = set(clean2.split())

        if not words1 or not words2:
            return False

        overlap = len(words1 & words2)
        return overlap / min(len(words1), len(words2)) > 0.7
