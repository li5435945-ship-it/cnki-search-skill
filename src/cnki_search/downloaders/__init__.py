"""下载器"""

from .base import BaseDownloader
from .arxiv import ArxivDownloader
from .pmc import PMCDownloader
from .ssrn import SSRNDownloader
from .unpaywall import UnpaywallDownloader
from .researchgate import ResearchGateDownloader

__all__ = [
    "BaseDownloader",
    "ArxivDownloader",
    "PMCDownloader",
    "SSRNDownloader",
    "UnpaywallDownloader",
    "ResearchGateDownloader",
]
