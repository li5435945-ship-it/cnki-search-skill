"""Unpaywall 下载器"""

import time
from typing import Optional

from ..models import DownloadResult, DownloadSource, Paper
from .base import BaseDownloader


class UnpaywallDownloader(BaseDownloader):
    """Unpaywall 下载器 - 通过 DOI 查找开放获取版本"""

    BASE_URL = "https://api.unpaywall.org"

    def __init__(
        self,
        email: str = "test@example.com",
        output_dir: str = "./downloads",
        proxy: Optional[str] = None,
        timeout: float = 60.0,
    ):
        """
        初始化 Unpaywall 下载器

        Args:
            email: 邮箱地址（Unpaywall API 要求）
            output_dir: 下载目录
            proxy: 代理地址
            timeout: 请求超时时间
        """
        super().__init__(output_dir, proxy, timeout)
        self.email = email

    @property
    def name(self) -> str:
        return "Unpaywall"

    @property
    def source(self) -> DownloadSource:
        return DownloadSource.UNPAYWALL

    async def can_download(self, paper: Paper) -> bool:
        """
        检查是否可以通过 Unpaywall 下载

        Args:
            paper: 论文对象

        Returns:
            bool: 是否可以下载
        """
        # 需要 DOI 才能查询 Unpaywall
        return paper.doi is not None and len(paper.doi) > 0

    async def download(self, paper: Paper) -> DownloadResult:
        """
        通过 Unpaywall 查找并下载论文

        Args:
            paper: 论文对象

        Returns:
            DownloadResult: 下载结果
        """
        start_time = time.time()

        if not paper.doi:
            return DownloadResult(
                paper=paper,
                success=False,
                source=self.source,
                error="缺少 DOI",
                download_time=time.time() - start_time,
            )

        try:
            client = await self.get_client()

            # 查询 Unpaywall API
            url = f"{self.BASE_URL}/v2/{paper.doi}?email={self.email}"
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()

            # 查找最佳 OA 版本
            oa_location = self._find_best_oa(data)
            if not oa_location:
                return DownloadResult(
                    paper=paper,
                    success=False,
                    source=self.source,
                    error="未找到开放获取版本",
                    download_time=time.time() - start_time,
                )

            # 下载 PDF
            pdf_url = oa_location.get("url_for_pdf")
            if not pdf_url:
                pdf_url = oa_location.get("url")

            if not pdf_url:
                return DownloadResult(
                    paper=paper,
                    success=False,
                    source=self.source,
                    error="未找到 PDF 链接",
                    download_time=time.time() - start_time,
                )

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

    def _find_best_oa(self, data: dict) -> Optional[dict]:
        """
        查找最佳 OA 版本

        Args:
            data: Unpaywall API 响应

        Returns:
            Optional[dict]: 最佳 OA 位置
        """
        # 优先使用最佳 OA 位置
        best_oa = data.get("best_oa_location")
        if best_oa and best_oa.get("url_for_pdf"):
            return best_oa

        # 遍历所有 OA 位置
        for location in data.get("oa_locations", []):
            if location.get("url_for_pdf"):
                return location

        # 如果没有 PDF，返回第一个有 URL 的
        for location in data.get("oa_locations", []):
            if location.get("url"):
                return location

        return None
