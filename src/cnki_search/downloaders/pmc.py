"""PubMed Central 下载器"""

import re
import time
from typing import Optional

from ..models import DownloadResult, DownloadSource, Paper
from .base import BaseDownloader


class PMCDownloader(BaseDownloader):
    """PubMed Central 下载器"""

    BASE_URL = "https://www.ncbi.nlm.nih.gov"

    @property
    def name(self) -> str:
        return "PubMed Central"

    @property
    def source(self) -> DownloadSource:
        return DownloadSource.PMC

    async def can_download(self, paper: Paper) -> bool:
        """
        检查是否可以从 PMC 下载

        Args:
            paper: 论文对象

        Returns:
            bool: 是否可以下载
        """
        # 检查是否有 PMC ID
        if self._extract_pmc_id(paper):
            return True

        # 检查 DOI 是否是 PMC
        if paper.doi and "pmc" in paper.doi.lower():
            return True

        return False

    async def download(self, paper: Paper) -> DownloadResult:
        """
        从 PMC 下载论文

        Args:
            paper: 论文对象

        Returns:
            DownloadResult: 下载结果
        """
        start_time = time.time()

        # 提取 PMC ID
        pmc_id = self._extract_pmc_id(paper)
        if not pmc_id:
            return DownloadResult(
                paper=paper,
                success=False,
                source=self.source,
                error="无法提取 PMC ID",
                download_time=time.time() - start_time,
            )

        # 构建 PDF URL
        pdf_url = f"{self.BASE_URL}/pmc/articles/{pmc_id}/pdf/"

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

    def _extract_pmc_id(self, paper: Paper) -> Optional[str]:
        """
        提取 PMC ID

        Args:
            paper: 论文对象

        Returns:
            Optional[str]: PMC ID
        """
        # 从 DOI 提取
        if paper.doi:
            match = re.search(r"PMC(\d+)", paper.doi)
            if match:
                return match.group(1)

        # 从 source_url 提取
        if paper.source_url:
            match = re.search(r"PMC(\d+)", paper.source_url)
            if match:
                return match.group(1)

        return None
