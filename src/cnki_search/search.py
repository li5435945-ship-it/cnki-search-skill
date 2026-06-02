"""搜索逻辑"""

import asyncio
from typing import Optional

from .models import DataSource, SearchResult
from .providers import (
    BaseProvider,
    CNKIProvider,
    CrossRefProvider,
    CqvipProvider,
    OpenAlexProvider,
    WanfangProvider,
)


class SearchEngine:
    """搜索引擎"""

    def __init__(self, proxy: Optional[str] = None):
        """
        初始化搜索引擎

        Args:
            proxy: 代理地址
        """
        self.proxy = proxy
        self._providers: dict[DataSource, BaseProvider] = {}

    def get_provider(self, source: DataSource) -> BaseProvider:
        """
        获取数据源适配器

        Args:
            source: 数据源类型

        Returns:
            BaseProvider: 数据源适配器
        """
        if source not in self._providers:
            if source == DataSource.WANFANG:
                self._providers[source] = WanfangProvider(proxy=self.proxy)
            elif source == DataSource.CQVIP:
                self._providers[source] = CqvipProvider(proxy=self.proxy)
            elif source == DataSource.CNKI:
                self._providers[source] = CNKIProvider(proxy=self.proxy)
            elif source == DataSource.OPENALEX:
                self._providers[source] = OpenAlexProvider(proxy=self.proxy)
            elif source == DataSource.CROSSREF:
                self._providers[source] = CrossRefProvider(proxy=self.proxy)
            else:
                raise ValueError(f"不支持的数据源: {source}")

        return self._providers[source]

    async def search(
        self,
        query: str,
        source: DataSource = DataSource.WANFANG,
        limit: int = 20,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        journal_filter: Optional[str] = None,
    ) -> SearchResult:
        """
        搜索文献

        Args:
            query: 搜索关键词
            source: 数据源
            limit: 返回结果数量限制
            year_from: 起始年份
            year_to: 结束年份
            journal_filter: 期刊筛选

        Returns:
            SearchResult: 搜索结果
        """
        provider = self.get_provider(source)
        async with provider:
            return await provider.search(
                query=query,
                limit=limit,
                year_from=year_from,
                year_to=year_to,
                journal_filter=journal_filter,
            )

    async def search_all(
        self,
        query: str,
        sources: Optional[list[DataSource]] = None,
        limit: int = 20,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        journal_filter: Optional[str] = None,
    ) -> dict[DataSource, SearchResult]:
        """
        搜索所有数据源

        Args:
            query: 搜索关键词
            sources: 数据源列表，None 表示所有数据源
            limit: 每个数据源返回结果数量限制
            year_from: 起始年份
            year_to: 结束年份
            journal_filter: 期刊筛选

        Returns:
            dict[DataSource, SearchResult]: 各数据源搜索结果
        """
        if sources is None:
            sources = [DataSource.WANFANG, DataSource.CQVIP, DataSource.CNKI, DataSource.OPENALEX]

        tasks = []
        for source in sources:
            task = self.search(
                query=query,
                source=source,
                limit=limit,
                year_from=year_from,
                year_to=year_to,
                journal_filter=journal_filter,
            )
            tasks.append(task)

        results = await asyncio.gather(*tasks, return_exceptions=True)

        search_results = {}
        for source, result in zip(sources, results):
            if isinstance(result, Exception):
                search_results[source] = SearchResult(
                    query=query,
                    total=0,
                    papers=[],
                    source=source,
                    search_time=0.0,
                )
            else:
                search_results[source] = result

        return search_results

    async def close(self):
        """关闭所有数据源连接"""
        for provider in self._providers.values():
            await provider.close()
        self._providers.clear()
