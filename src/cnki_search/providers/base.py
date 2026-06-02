"""数据源基类"""

from abc import ABC, abstractmethod
from typing import Optional

import httpx

from ..models import DataSource, Paper, SearchResult


class BaseProvider(ABC):
    """数据源适配器基类"""

    def __init__(self, proxy: Optional[str] = None, timeout: float = 30.0):
        """
        初始化数据源

        Args:
            proxy: 代理地址，如 http://127.0.0.1:7897
            timeout: 请求超时时间（秒）
        """
        self.proxy = proxy
        self.timeout = timeout
        self._client: Optional[httpx.AsyncClient] = None

    @property
    @abstractmethod
    def name(self) -> str:
        """数据源名称"""
        pass

    @property
    @abstractmethod
    def source(self) -> DataSource:
        """数据源类型"""
        pass

    @property
    def headers(self) -> dict[str, str]:
        """默认请求头"""
        return {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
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
    async def search(
        self,
        query: str,
        limit: int = 20,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        journal_filter: Optional[str] = None,
    ) -> SearchResult:
        """
        搜索文献

        Args:
            query: 搜索关键词
            limit: 返回结果数量限制
            year_from: 起始年份
            year_to: 结束年份
            journal_filter: 期刊筛选（如 "核心"）

        Returns:
            SearchResult: 搜索结果
        """
        pass

    async def __aenter__(self):
        """异步上下文管理器入口"""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()
