"""下载逻辑"""

import asyncio
from typing import Optional

from .downloaders import (
    ArxivDownloader,
    BaseDownloader,
    PMCDownloader,
    ResearchGateDownloader,
    SSRNDownloader,
    UnpaywallDownloader,
)
from .models import DownloadResult, DownloadSource, Paper


class DownloadManager:
    """下载管理器"""

    def __init__(
        self,
        output_dir: str = "./downloads",
        proxy: Optional[str] = None,
        unpaywall_email: str = "test@example.com",
    ):
        """
        初始化下载管理器

        Args:
            output_dir: 下载目录
            proxy: 代理地址
            unpaywall_email: Unpaywall API 邮箱
        """
        self.output_dir = output_dir
        self.proxy = proxy
        self.unpaywall_email = unpaywall_email
        self._downloaders: dict[DownloadSource, BaseDownloader] = {}

    def get_downloader(self, source: DownloadSource) -> BaseDownloader:
        """
        获取下载器

        Args:
            source: 下载源类型

        Returns:
            BaseDownloader: 下载器
        """
        if source not in self._downloaders:
            if source == DownloadSource.ARXIV:
                self._downloaders[source] = ArxivDownloader(
                    output_dir=self.output_dir,
                    proxy=self.proxy,
                )
            elif source == DownloadSource.PMC:
                self._downloaders[source] = PMCDownloader(
                    output_dir=self.output_dir,
                    proxy=self.proxy,
                )
            elif source == DownloadSource.SSRN:
                self._downloaders[source] = SSRNDownloader(
                    output_dir=self.output_dir,
                    proxy=self.proxy,
                )
            elif source == DownloadSource.UNPAYWALL:
                self._downloaders[source] = UnpaywallDownloader(
                    email=self.unpaywall_email,
                    output_dir=self.output_dir,
                    proxy=self.proxy,
                )
            elif source == DownloadSource.RESEARCHGATE:
                self._downloaders[source] = ResearchGateDownloader(
                    output_dir=self.output_dir,
                    proxy=self.proxy,
                )
            else:
                raise ValueError(f"不支持的下载源: {source}")

        return self._downloaders[source]

    async def download(
        self,
        paper: Paper,
        source: Optional[DownloadSource] = None,
    ) -> DownloadResult:
        """
        下载论文

        Args:
            paper: 论文对象
            source: 指定下载源，None 表示自动选择

        Returns:
            DownloadResult: 下载结果
        """
        if source:
            # 使用指定的下载源
            downloader = self.get_downloader(source)
            async with downloader:
                if await downloader.can_download(paper):
                    return await downloader.download(paper)
                else:
                    return DownloadResult(
                        paper=paper,
                        success=False,
                        source=source,
                        error=f"不支持从 {downloader.name} 下载该论文",
                    )
        else:
            # 自动选择下载源
            sources = [
                DownloadSource.ARXIV,
                DownloadSource.PMC,
                DownloadSource.SSRN,
                DownloadSource.UNPAYWALL,
                DownloadSource.RESEARCHGATE,
            ]

            for src in sources:
                downloader = self.get_downloader(src)
                async with downloader:
                    if await downloader.can_download(paper):
                        result = await downloader.download(paper)
                        if result.success:
                            return result

            return DownloadResult(
                paper=paper,
                success=False,
                source=DownloadSource.UNKNOWN,
                error="未找到可用的下载源",
            )

    async def download_batch(
        self,
        papers: list[Paper],
        source: Optional[DownloadSource] = None,
        max_concurrent: int = 3,
    ) -> list[DownloadResult]:
        """
        批量下载论文

        Args:
            papers: 论文列表
            source: 指定下载源
            max_concurrent: 最大并发数

        Returns:
            list[DownloadResult]: 下载结果列表
        """
        semaphore = asyncio.Semaphore(max_concurrent)

        async def download_with_semaphore(paper: Paper) -> DownloadResult:
            async with semaphore:
                return await self.download(paper, source)

        tasks = [download_with_semaphore(paper) for paper in papers]
        return await asyncio.gather(*tasks, return_exceptions=True)

    async def close(self):
        """关闭所有下载器连接"""
        for downloader in self._downloaders.values():
            await downloader.close()
        self._downloaders.clear()
