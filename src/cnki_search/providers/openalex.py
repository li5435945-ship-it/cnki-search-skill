"""OpenAlex 数据源适配器"""

import time
from typing import Optional

from ..models import Author, DataSource, Journal, Paper, SearchResult
from .base import BaseProvider


class OpenAlexProvider(BaseProvider):
    """OpenAlex 数据源适配器"""

    BASE_URL = "https://api.openalex.org"

    @property
    def name(self) -> str:
        return "OpenAlex"

    @property
    def source(self) -> DataSource:
        return DataSource.OPENALEX

    async def search(
        self,
        query: str,
        limit: int = 20,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        journal_filter: Optional[str] = None,
    ) -> SearchResult:
        """
        搜索 OpenAlex 数据库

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
            "search": query,
            "per_page": min(limit, 200),
        }

        # 年份筛选
        if year_from and year_to:
            params["filter"] = f"publication_year:{year_from}-{year_to}"
        elif year_from:
            params["filter"] = f"publication_year:{year_from}-"
        elif year_to:
            params["filter"] = f"publication_year:-{year_to}"

        try:
            response = await client.get(f"{self.BASE_URL}/works", params=params)
            response.raise_for_status()
            data = response.json()

            papers = []
            for work in data.get("results", []):
                paper = self._parse_work(work)
                if paper:
                    papers.append(paper)

            return SearchResult(
                query=query,
                total=data.get("meta", {}).get("count", 0),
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

    def _parse_work(self, work: dict) -> Optional[Paper]:
        """
        解析 OpenAlex work 数据

        Args:
            work: OpenAlex work 数据

        Returns:
            Optional[Paper]: 论文对象
        """
        try:
            # 提取作者
            authors = []
            for authorship in work.get("authorships", []):
                author = authorship.get("author", {})
                if author.get("display_name"):
                    authors.append(
                        Author(
                            name=author["display_name"],
                            orcid=author.get("orcid"),
                        )
                    )

            # 提取期刊
            journal = None
            source = work.get("primary_location", {}).get("source", {})
            if source:
                journal = Journal(
                    name=source.get("display_name", ""),
                    issn=source.get("issn"),
                )

            # 提取 DOI
            doi = work.get("doi", "")
            if doi and doi.startswith("https://doi.org/"):
                doi = doi[16:]

            return Paper(
                title=work.get("title", ""),
                authors=authors,
                journal=journal,
                year=work.get("publication_year"),
                doi=doi,
                abstract=work.get("abstract"),
                citation_count=work.get("cited_by_count", 0),
                source=self.source,
                source_url=work.get("id"),
            )
        except Exception:
            return None
