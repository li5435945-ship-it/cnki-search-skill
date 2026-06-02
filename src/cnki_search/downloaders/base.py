"""下载器基类"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional

import httpx

from ..models import DownloadResult, DownloadSource, Paper


class BaseDownloader(ABC):
    """下载器基类"""

    def __init__(
        self,
        output_dir: str = "./downloads",
        proxy: Optional[str] = None,
        timeout: float = 60.0,
    ):
        """
        初始化下载器

        Args:
            output_dir: 下载目录
            proxy: 代理地址
            timeout: 请求超时时间（秒）
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.proxy = proxy
        self.timeout = timeout
        self._client: Optional[httpx.AsyncClient] = None

    @property
    @abstractmethod
    def name(self) -> str:
        """下载器名称"""
        pass

    @property
    @abstractmethod
    def source(self) -> DownloadSource:
        """下载源类型"""
        pass

    @property
    def headers(self) -> dict[str, str]:
        """默认请求头"""
        return {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        }

    async def get_client(self) -> httpx.AsyncClient:
        """获取 HTTP 客户端"""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                headers=self.headers,
                proxy=self.proxy,
                timeout=self.timeout,
                follow_redirects=True,
            )
        return self._client

    async def close(self):
        """关闭 HTTP 客户端"""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    @abstractmethod
    async def can_download(self, paper: Paper) -> bool:
        """
        检查是否可以下载该论文

        Args:
            paper: 论文对象

        Returns:
            bool: 是否可以下载
        """
        pass

    @abstractmethod
    async def download(self, paper: Paper) -> DownloadResult:
        """
        下载论文

        Args:
            paper: 论文对象

        Returns:
            DownloadResult: 下载结果
        """
        pass

    def _get_filename(self, paper: Paper) -> str:
        """
        生成文件名

        Args:
            paper: 论文对象

        Returns:
            str: 文件名
        """
        # 清理标题中的特殊字符
        title = paper.title
        for char in ['/', '\\', ':', '*', '?', '"', '<', '>', '|']:
            title = title.replace(char, '_')

        # 截断过长的标题
        if len(title) > 100:
            title = title[:100]

        # 添加年份前缀
        if paper.year:
            return f"{paper.year}_{title}.pdf"
        return f"{title}.pdf"

    async def __aenter__(self):
        """异步上下文管理器入口"""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()
