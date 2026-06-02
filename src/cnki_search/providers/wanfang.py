"""万方数据源适配器"""

import asyncio
import time
import re
from typing import Optional
from urllib.parse import quote

from bs4 import BeautifulSoup

from ..models import Author, DataSource, Journal, Paper, SearchResult
from .base import BaseProvider


class WanfangProvider(BaseProvider):
    """万方数据源适配器

    万方数据是 JavaScript 渲染的，需要使用 Selenium 进行爬取。
    """

    BASE_URL = "https://www.wanfangdata.com.cn"
    SEARCH_URL = f"{BASE_URL}/search/searchList.do"

    def __init__(self, proxy: Optional[str] = None, timeout: float = 30.0, use_selenium: bool = True):
        """
        初始化万方数据源

        Args:
            proxy: 代理地址
            timeout: 请求超时时间
            use_selenium: 是否使用 Selenium（推荐）
        """
        super().__init__(proxy, timeout)
        self.use_selenium = use_selenium
        self._driver = None

    @property
    def name(self) -> str:
        return "万方数据"

    @property
    def source(self) -> DataSource:
        return DataSource.WANFANG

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
                    "使用 Selenium 需要安装依赖: pip install selenium webdriver-manager"
                )

        return self._driver

    async def close(self):
        """关闭连接"""
        await super().close()
        if self._driver:
            try:
                self._driver.quit()
            except Exception:
                pass
            self._driver = None

    async def search(
        self,
        query: str,
        limit: int = 20,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        journal_filter: Optional[str] = None,
    ) -> SearchResult:
        """
        搜索万方数据库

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

        papers = await self._search_with_selenium(query, limit, year_from, year_to, journal_filter)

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
            search_url = f"{self.SEARCH_URL}?searchType=all&searchWord={quote(query)}"

            # 添加年份筛选
            if year_from and year_to:
                search_url += f"&publishDateFrom={year_from}&publishDateTo={year_to}"
            elif year_from:
                search_url += f"&publishDateFrom={year_from}"
            elif year_to:
                search_url += f"&publishDateTo={year_to}"

            # 添加核心期刊筛选
            if journal_filter and "核心" in journal_filter:
                search_url += "&corePeriodical=true"

            # 访问搜索页面
            driver.get(search_url)

            # 等待页面加载
            time.sleep(10)

            # 解析搜索结果
            papers = self._parse_selenium_results(driver, limit)

        except Exception as e:
            print(f"万方 Selenium 搜索失败: {e}")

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
                EC.presence_of_element_located((By.CSS_SELECTOR, ".normal-list"))
            )

            # 获取论文列表
            items = driver.find_elements(By.CSS_SELECTOR, ".normal-list")

            for item in items[:limit]:
                try:
                    paper = self._extract_paper_from_element(item)
                    if paper:
                        papers.append(paper)
                except Exception:
                    continue

        except Exception as e:
            print(f"解析万方结果失败: {e}")

        return papers

    def _extract_paper_from_element(self, element) -> Optional[Paper]:
        """从 Selenium 元素中提取论文信息"""
        try:
            from selenium.webdriver.common.by import By

            # 获取元素文本
            text = element.text

            # 解析文本格式
            # 示例: "1.知识图谱研究综述\n[期刊论文]周思俊张昊王国明-《电脑知识与技术》2025年19期\n摘要：..."
            lines = text.split("\n")

            title = ""
            authors = []
            journal = None
            year = None
            abstract = None
            citation_count = 0

            for line in lines:
                line = line.strip()

                # 提取标题（第一行，去掉序号）
                if not title and re.match(r"^\d+\.", line):
                    title = re.sub(r"^\d+\.", "", line).strip()
                    continue

                # 提取作者和期刊
                if "[期刊论文]" in line or "[学位论文]" in line:
                    # 格式: "[期刊论文]作者1作者2-《期刊名》年份期"
                    parts = line.split("-")
                    if len(parts) >= 2:
                        # 提取作者
                        author_str = parts[0].replace("[期刊论文]", "").replace("[学位论文]", "").strip()
                        # 简单分割作者名（假设每个作者名是2-3个字）
                        # 这里简化处理，实际可能需要更复杂的逻辑
                        if author_str:
                            authors.append(Author(name=author_str))

                        # 提取期刊
                        journal_str = parts[1].strip()
                        # 提取期刊名（《》之间）
                        journal_match = re.search(r"《(.+?)》", journal_str)
                        if journal_match:
                            journal = Journal(name=journal_match.group(1))

                        # 提取年份
                        year_match = re.search(r"(\d{4})年", journal_str)
                        if year_match:
                            year = int(year_match.group(1))

                # 提取摘要
                if line.startswith("摘要：") or line.startswith("摘要:"):
                    abstract = line[3:].strip()

                # 提取被引次数
                if "被引：" in line or "被引:" in line:
                    cite_match = re.search(r"被引[：:](\d+)", line)
                    if cite_match:
                        citation_count = int(cite_match.group(1))

            # 如果没有找到标题，尝试从链接获取
            if not title:
                try:
                    title_elem = element.find_element(By.CSS_SELECTOR, "a")
                    title = title_elem.text.strip()
                except Exception:
                    pass

            return Paper(
                title=title,
                authors=authors,
                journal=journal,
                year=year,
                abstract=abstract,
                citation_count=citation_count,
                source=self.source,
            )

        except Exception:
            return None
