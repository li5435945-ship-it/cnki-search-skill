"""SSRN 下载器"""

import re
import time
from typing import Optional

from ..models import DownloadResult, DownloadSource, Paper
from .base import BaseDownloader


class SSRNDownloader(BaseDownloader):
    """SSRN 下载器"""

    BASE_URL = "https://papers.ssrn.com"

    @property
    def name(self) -> str:
        return "SSRN"

    @property
    def source(self) -> DownloadSource:
        return DownloadSource.SSRN

    async def can_download(self, paper: Paper) -> bool:
        """
        检查是否可以从 SSRN 下载

        Args:
            paper: 论文对象

        Returns:
            bool: 是否可以下载
        """
        # 检查 source_url 是否是 SSRN
        if paper.source_url and "ssrn.com" in paper.source_url:
            return True

        # 检查是否有 SSRN ID
        if self._extract_ssrn_id(paper):
            return True

        return False

    async def download(self, paper: Paper) -> DownloadResult:
        """
        从 SSRN 下载论文

        Args:
            paper: 论文对象

        Returns:
            DownloadResult: 下载结果
        """
        start_time = time.time()

        # 提取 SSRN ID
        ssrn_id = self._extract_ssrn_id(paper)
        if not ssrn_id:
            return DownloadResult(
                paper=paper,
                success=False,
                source=self.source,
                error="无法提取 SSRN ID",
                download_time=time.time() - start_time,
            )

        # 构建 PDF URL
        pdf_url = f"{self.BASE_URL}/sol3/Delivery.cfm/SSRN_ID{ssrn_id}_code.pdf"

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

    def _extract_ssrn_id(self, paper: Paper) -> Optional[str]:
        """
        提取 SSRN ID

        Args:
            paper: 论文对象

        Returns:
            Optional[str]: SSRN ID
        """
        # 从 source_url 提取
        if paper.source_url:
            match = re.search(r"abstract=(\d+)", paper.source_url)
            if match:
                return match.group(1)

        return None
