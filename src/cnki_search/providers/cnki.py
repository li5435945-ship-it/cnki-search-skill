"""知网数据源适配器"""

import asyncio
import time
import re
from typing import Optional
from urllib.parse import quote

from bs4 import BeautifulSoup

from ..models import Author, DataSource, Journal, Paper, SearchResult
from .base import BaseProvider


class CNKIProvider(BaseProvider):
    """知网数据源适配器

    知网没有公开 API，需要使用 Selenium 进行爬取。
    注意：知网反爬较严格，建议作为备选数据源。
    """

    BASE_URL = "https://www.cnki.net"
    SEARCH_URL = "https://kns.cnki.net/kns8s/defaultresult/index"

    def __init__(self, proxy: Optional[str] = None, timeout: float = 30.0):
        """
        初始化知网数据源

        Args:
            proxy: 代理地址
            timeout: 请求超时时间
        """
        super().__init__(proxy, timeout)
        self._driver = None

    @property
    def name(self) -> str:
        return "知网"

    @property
    def source(self) -> DataSource:
        return DataSource.CNKI

    async def _get_selenium_driver(self):
        """获取 Selenium WebDriver"""
        if self._driver is None:
            try:
                from selenium import webdriver
                from selenium.webdriver.chrome.options import Options
                from selenium.webdriver.chrome.service import Service
                from webdriver_manager.chrome import ChromeDriverManager

                options = Options()
                # 不使用 headless 模式，避免被检测
                # options.add_argument("--headless")
                options.add_argument("--no-sandbox")
                options.add_argument("--disable-dev-shm-usage")
                options.add_argument("--disable-blink-features=AutomationControlled")
                options.add_experimental_option("excludeSwitches", ["enable-automation"])
                options.add_experimental_option("useAutomationExtension", False)
                options.add_argument(f"user-agent={self.headers['User-Agent']}")

                # 禁用自动化检测
                options.add_experimental_option("excludeSwitches", ["enable-automation"])
                options.add_experimental_option("useAutomationExtension", False)

                if self.proxy:
                    options.add_argument(f"--proxy-server={self.proxy}")

                service = Service(ChromeDriverManager().install())
                self._driver = webdriver.Chrome(service=service, options=options)
                self._driver.set_page_load_timeout(self.timeout)

                # 隐藏 WebDriver 特征
                self._driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
                    "source": """
                        Object.defineProperty(navigator, 'webdriver', {
                            get: () => undefined
                        })
                    """
                })

            except ImportError:
                raise ImportError(
                    "使用知网需要安装依赖: pip install cnki-search-skill[selenium]"
                )

        return self._driver

    async def search(
        self,
        query: str,
        limit: int = 20,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        journal_filter: Optional[str] = None,
    ) -> SearchResult:
        """
        搜索知网数据库

        Args:
            query: 搜索关键词
            limit: 返回结果数量限制
            year_from: 起始年份
            year_to: 结束年份
            journal_filter: 期刊筛选（如 "核心"）

        Returns:
            SearchResult: 搜索结果
        """
        start_time = time.time()
        papers = []

        try:
            papers = await self._search_with_selenium(query, limit, year_from, year_to, journal_filter)
        except Exception as e:
            print(f"知网搜索失败: {e}")

        return SearchResult(
            query=query,
            total=len(papers),
            papers=papers[:limit],
            source=self.source,
            search_time=time.time() - start_time,
        )

    async def _search_with_selenium(
        self,
        query: str,
        limit: int,
        year_from: Optional[int],
        year_to: Optional[int],
        journal_filter: Optional[str],
    ) -> list[Paper]:
        """使用 Selenium 搜索"""
        papers = []

        try:
            driver = await self._get_selenium_driver()

            # 构建搜索URL
            search_url = f"{self.SEARCH_URL}?crossids=YSTT4HG0%2CLSTPFY1C%2CJUP3MUPD%2CMPMFIG1A%2CWQ0UVIAA%2CBLZOG7CK%2CEMRPGLPA%2CPWFIRAGL%2CNLC003%2CNN3FJMUV&kw={quote(query)}&korder=SU"

            # 添加年份筛选
            if year_from and year_to:
                search_url += f"&publishdate_from={year_from}&publishdate_to={year_to}"
            elif year_from:
                search_url += f"&publishdate_from={year_from}"
            elif year_to:
                search_url += f"&publishdate_to={year_to}"

            # 访问搜索页面
            driver.get(search_url)

            # 等待页面加载
            time.sleep(10)

            # 解析搜索结果
            papers = self._parse_selenium_results(driver, limit)

        except Exception as e:
            print(f"知网 Selenium 搜索失败: {e}")

        return papers

    def _parse_selenium_results(self, driver, limit: int) -> list[Paper]:
        """解析 Selenium 搜索结果"""
        papers = []

        try:
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC

            # 等待搜索结果加载
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, ".result-table-list"))
            )

            # 获取论文列表
            table = driver.find_element(By.CSS_SELECTOR, ".result-table-list")
            rows = table.find_elements(By.TAG_NAME, "tr")

            for row in rows[1:limit+1]:  # 跳过表头
                try:
                    paper = self._extract_paper_from_row(row)
                    if paper:
                        papers.append(paper)
                except Exception:
                    continue

        except Exception as e:
            print(f"解析知网结果失败: {e}")

        return papers

    def _extract_paper_from_row(self, row) -> Optional[Paper]:
        """从表格行中提取论文信息"""
        try:
            from selenium.webdriver.common.by import By

            cells = row.find_elements(By.TAG_NAME, "td")
            if len(cells) < 6:
                return None

            # 提取标题
            title = ""
            source_url = ""
            try:
                title_elem = cells[1].find_element(By.CSS_SELECTOR, "a.fz14")
                title = title_elem.text.strip()
                source_url = title_elem.get_attribute("href")
            except Exception:
                pass

            # 提取作者
            authors = []
            try:
                author_elems = cells[2].find_elements(By.TAG_NAME, "a")
                for author_elem in author_elems:
                    author_name = author_elem.text.strip()
                    if author_name:
                        authors.append(Author(name=author_name))
            except Exception:
                pass

            # 提取期刊
            journal = None
            try:
                source_elem = cells[3].find_element(By.TAG_NAME, "a")
                source_text = source_elem.text.strip()
                if source_text:
                    journal = Journal(name=source_text)
            except Exception:
                pass

            # 提取年份
            year = None
            try:
                date_text = cells[4].text.strip()
                year_match = re.search(r"(\d{4})", date_text)
                if year_match:
                    year = int(year_match.group(1))
            except Exception:
                pass

            # 提取被引次数
            citation_count = 0
            try:
                cite_text = cells[5].text.strip()
                cite_match = re.search(r"(\d+)", cite_text)
                if cite_match:
                    citation_count = int(cite_match.group(1))
            except Exception:
                pass

            return Paper(
                title=title,
                authors=authors,
                journal=journal,
                year=year,
                citation_count=citation_count,
                source=self.source,
                source_url=source_url,
            )

        except Exception:
            return None

    async def close(self):
        """关闭连接"""
        await super().close()
        if self._driver:
            try:
                self._driver.quit()
            except Exception:
                pass
            self._driver = None
