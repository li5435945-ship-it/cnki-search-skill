"""数据源适配器"""

from .base import BaseProvider
from .wanfang import WanfangProvider
from .cqvip import CqvipProvider
from .cnki import CNKIProvider
from .openalex import OpenAlexProvider
from .crossref import CrossRefProvider

__all__ = [
    "BaseProvider",
    "WanfangProvider",
    "CqvipProvider",
    "CNKIProvider",
    "OpenAlexProvider",
    "CrossRefProvider",
]
