"""数据模型定义"""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, validator


class DataSource(str, Enum):
    """数据源枚举"""
    WANFANG = "wanfang"
    CQVIP = "cqvip"
    CNKI = "cnki"
    OPENALEX = "openalex"
    CROSSREF = "crossref"
    UNKNOWN = "unknown"


class DownloadSource(str, Enum):
    """下载源枚举"""
    ARXIV = "arxiv"
    PMC = "pmc"
    SSRN = "ssrn"
    UNPAYWALL = "unpaywall"
    RESEARCHGATE = "researchgate"
    DOI = "doi"
    UNKNOWN = "unknown"


class Author(BaseModel):
    """作者模型"""
    name: str
    affiliation: Optional[str] = None
    email: Optional[str] = None
    orcid: Optional[str] = None


class Journal(BaseModel):
    """期刊模型"""
    name: str
    issn: Optional[str] = None
    impact_factor: Optional[float] = None
    is_core: bool = False  # 是否核心期刊
    is_cscd: bool = False  # 是否 CSCD 收录
    is_cssci: bool = False  # 是否 CSSCI 收录

    @validator("issn", pre=True)
    def parse_issn(cls, v):
        """处理 ISSN 为列表的情况"""
        if isinstance(v, list):
            return v[0] if v else None
        return v


class Paper(BaseModel):
    """论文模型"""
    title: str
    authors: list[Author] = Field(default_factory=list)
    journal: Optional[Journal] = None
    year: Optional[int] = None
    volume: Optional[str] = None
    issue: Optional[str] = None
    pages: Optional[str] = None
    doi: Optional[str] = None
    abstract: Optional[str] = None
    keywords: list[str] = Field(default_factory=list)
    citation_count: int = 0
    source: DataSource = DataSource.UNKNOWN
    source_url: Optional[str] = None
    pdf_url: Optional[str] = None
    fulltext_available: bool = False

    @property
    def authors_str(self) -> str:
        """返回作者列表字符串"""
        return ", ".join(a.name for a in self.authors)

    @property
    def journal_name(self) -> str:
        """返回期刊名称"""
        return self.journal.name if self.journal else "-"

    @property
    def year_str(self) -> str:
        """返回年份字符串"""
        return str(self.year) if self.year else "-"


class SearchResult(BaseModel):
    """搜索结果模型"""
    query: str
    total: int = 0
    papers: list[Paper] = Field(default_factory=list)
    source: DataSource = DataSource.UNKNOWN
    search_time: float = 0.0  # 搜索耗时（秒）

    @property
    def has_results(self) -> bool:
        """是否有搜索结果"""
        return len(self.papers) > 0


class DownloadResult(BaseModel):
    """下载结果模型"""
    paper: Paper
    success: bool = False
    source: DownloadSource = DownloadSource.UNKNOWN
    file_path: Optional[str] = None
    file_size: Optional[int] = None
    error: Optional[str] = None
    download_time: float = 0.0  # 下载耗时（秒）


class ExportFormat(str, Enum):
    """导出格式枚举"""
    CSV = "csv"
    BIBTEX = "bibtex"
    RIS = "ris"
    ENDNOTE = "endnote"
