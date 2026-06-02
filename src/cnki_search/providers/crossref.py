"""CrossRef 数据源适配器"""

import time
from typing import Optional

from ..models import Author, DataSource, Journal, Paper, SearchResult
from .base import BaseProvider


class CrossRefProvider(BaseProvider):
    """CrossRef 数据源适配器"""

    BASE_URL = "https://api.crossref.org"

    @property
    def name(self) -> str:
        return "CrossRef"

    @property
    def source(self) -> DataSource:
        return DataSource.CROSSREF

    async def search(
        self,
        query: str,
        limit: int = 20,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        journal_filter: Optional[str] = None,
    ) -> SearchResult:
        """
        搜索 CrossRef 数据库

        Args:
            query: 搜索关键词
            limit: 返回结果数量限制
            year_from: 起始年份
            year_to: 结束年份
            journal_filter: 期刊筛选

        Returns:
            SearchResult: 搜索结果
        """
        start_time = time.time()

        client = await self.get_client()

        # 构建搜索参数
        params = {
            "query": query,
            "rows": min(limit, 1000),
        }

        # 年份筛选
        filters = []
        if year_from:
            filters.append(f"from-pub-date:{year_from}")
        if year_to:
            filters.append(f"until-pub-date:{year_to}")
        if filters:
            params["filter"] = ",".join(filters)

        try:
            response = await client.get(f"{self.BASE_URL}/works", params=params)
            response.raise_for_status()
            data = response.json()

            papers = []
            for item in data.get("message", {}).get("items", []):
                paper = self._parse_work(item)
                if paper:
                    papers.append(paper)

            return SearchResult(
                query=query,
                total=data.get("message", {}).get("total-results", 0),
                papers=papers,
                source=self.source,
                search_time=time.time() - start_time,
            )
        except Exception as e:
            return SearchResult(
                query=query,
                total=0,
                papers=[],
                source=self.source,
                search_time=time.time() - start_time,
            )

    def _parse_work(self, item: dict) -> Optional[Paper]:
        """
        解析 CrossRef work 数据

        Args:
            item: CrossRef work 数据

        Returns:
            Optional[Paper]: 论文对象
        """
        try:
            # 提取作者
            authors = []
            for author in item.get("author", []):
                name_parts = []
                if author.get("given"):
                    name_parts.append(author["given"])
                if author.get("family"):
                    name_parts.append(author["family"])
                if name_parts:
                    authors.append(
                        Author(
                            name=" ".join(name_parts),
                            affiliation=author.get("affiliation", [{}])[0].get("name"),
                        )
                    )

            # 提取期刊
            journal = None
            container = item.get("container-title", [])
            if container:
                journal = Journal(
                    name=container[0],
                    issn=item.get("ISSN", [None])[0],
                )

            # 提取年份
            year = None
            published = item.get("published-print", item.get("published-online", {}))
            if published.get("date-parts"):
                year = published["date-parts"][0][0]

            # 提取摘要
            abstract = item.get("abstract", "")
            if abstract:
                # 移除 HTML 标签
                from bs4 import BeautifulSoup
                abstract = BeautifulSoup(abstract, "lxml").get_text()

            return Paper(
                title=item.get("title", [""])[0],
                authors=authors,
                journal=journal,
                year=year,
                volume=item.get("volume"),
                issue=item.get("issue"),
                pages=item.get("page"),
                doi=item.get("DOI"),
                abstract=abstract,
                citation_count=item.get("is-referenced-by-count", 0),
                source=self.source,
                source_url=item.get("URL"),
            )
        except Exception:
            return None
