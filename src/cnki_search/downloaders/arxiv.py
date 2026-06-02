"""arXiv 下载器"""

import re
import time
from pathlib import Path
from typing import Optional

from ..models import DownloadResult, DownloadSource, Paper
from .base import BaseDownloader


class ArxivDownloader(BaseDownloader):
    """arXiv 下载器"""

    BASE_URL = "https://arxiv.org"

    @property
    def name(self) -> str:
        return "arXiv"

    @property
    def source(self) -> DownloadSource:
        return DownloadSource.ARXIV

    async def can_download(self, paper: Paper) -> bool:
        """
        检查是否可以从 arXiv 下载

        Args:
            paper: 论文对象

        Returns:
            bool: 是否可以下载
        """
        # 检查 DOI 是否是 arXiv
        if paper.doi and "arxiv" in paper.doi.lower():
            return True

        # 检查 source_url 是否是 arXiv
        if paper.source_url and "arxiv.org" in paper.source_url:
            return True

        # 检查是否有 arXiv ID
        if self._extract_arxiv_id(paper):
            return True

        return False

    async def download(self, paper: Paper) -> DownloadResult:
        """
        从 arXiv 下载论文

        Args:
            paper: 论文对象

        Returns:
            DownloadResult: 下载结果
        """
        start_time = time.time()

        # 提取 arXiv ID
        arxiv_id = self._extract_arxiv_id(paper)
        if not arxiv_id:
            return DownloadResult(
                paper=paper,
                success=False,
                source=self.source,
                error="无法提取 arXiv ID",
                download_time=time.time() - start_time,
            )

        # 构建 PDF URL
        pdf_url = f"{self.BASE_URL}/pdf/{arxiv_id}.pdf"

        try:
            client = await self.get_client()
            response = await client.get(pdf_url)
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

    def _extract_arxiv_id(self, paper: Paper) -> Optional[str]:
        """
        提取 arXiv ID

        Args:
            paper: 论文对象

        Returns:
            Optional[str]: arXiv ID
        """
        # 从 DOI 提取
        if paper.doi:
            match = re.search(r"arXiv\.(\d+\.\d+)", paper.doi)
            if match:
                return match.group(1)

        # 从 source_url 提取
        if paper.source_url:
            match = re.search(r"arxiv\.org/abs/(\d+\.\d+)", paper.source_url)
            if match:
                return match.group(1)

        return None
