"""
📰 Google News Engine — News search without API key 🗞️
"""

import re
import json
import xml.etree.ElementTree as ET
from typing import List, Optional
from urllib.parse import quote_plus, unquote

import requests

from lens.core.models import SearchResult, SearchType
from lens.core.rate_limiter import RateLimiter
from lens.core.privacy import PrivacyGuard


class GoogleNewsEngine:
    """
    Google News RSS search engine.
    Parses Google News RSS feeds — no API key needed! 🆓📰
    """

    BASE_URL = "https://news.google.com/rss"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "google_news"

    def search(
        self,
        query: str,
        num_results: int = 10,
        language: str = "en",
        country: str = "US",
        time_range: Optional[str] = None,
    ) -> List[SearchResult]:
        """
        Search Google News via RSS.

        Args:
            query: Search query
            num_results: Number of results
            language: Language code (en, es, fr, de, etc.)
            country: Country code (US, GB, DE, etc.)
            time_range: Not directly supported via RSS

        Returns:
            List of SearchResult objects
        """
        self.rate_limiter.wait(self.name)

        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        # Google News RSS search URL
        search_url = f"{self.BASE_URL}/search?q={quote_plus(query)}&hl={language}-{country}&gl={country}&ceid={country}:{language}"

        try:
            response = requests.get(
                search_url,
                headers=headers,
                proxies=self.privacy.get_proxy_dict(),
                timeout=15,
            )
            response.raise_for_status()
            self.rate_limiter.report_success(self.name)

            return self._parse_rss(response.text, num_results)
        except Exception:
            self.rate_limiter.report_failure(self.name)
            return []

    def get_top_stories(
        self,
        num_results: int = 10,
        language: str = "en",
        country: str = "US",
        topic: Optional[str] = None,
    ) -> List[SearchResult]:
        """
        Get top stories from Google News.

        Args:
            num_results: Number of results
            language: Language code
            country: Country code
            topic: Topic filter (WORLD, NATION, BUSINESS, TECHNOLOGY, ENTERTAINMENT,
                   SCIENCE, SPORTS, HEALTH)

        Returns:
            List of SearchResult objects
        """
        self.rate_limiter.wait(self.name)

        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        if topic:
            url = f"{self.BASE_URL}/headlines/section/topic/{topic.upper()}?hl={language}-{country}&gl={country}&ceid={country}:{language}"
        else:
            url = f"{self.BASE_URL}?hl={language}-{country}&gl={country}&ceid={country}:{language}"

        try:
            response = requests.get(
                url,
                headers=headers,
                proxies=self.privacy.get_proxy_dict(),
                timeout=15,
            )
            response.raise_for_status()
            self.rate_limiter.report_success(self.name)

            return self._parse_rss(response.text, num_results)
        except Exception:
            self.rate_limiter.report_failure(self.name)
            return []

    def _parse_rss(self, xml_text: str, max_results: int) -> List[SearchResult]:
        """Parse RSS XML into SearchResult objects"""
        results = []

        try:
            root = ET.fromstring(xml_text)
            items = root.findall(".//item")

            for i, item in enumerate(items[:max_results]):
                title = item.findtext("title", "")
                link = item.findtext("link", "")
                pub_date = item.findtext("pubDate", "")
                description = item.findtext("description", "")

                # Clean description HTML
                description = re.sub(r'<[^>]+>', '', description)
                description = re.sub(r'\s+', ' ', description).strip()

                # Extract source from title (Google News format: "Title - Source")
                source = ""
                if " - " in title:
                    parts = title.rsplit(" - ", 1)
                    title = parts[0].strip()
                    source = parts[1].strip()

                # Decode Google News redirect URL
                actual_url = self._decode_google_news_url(link)

                results.append(SearchResult(
                    title=title,
                    url=actual_url,
                    snippet=description,
                    source_engine=self.name,
                    position=i + 1,
                    content_type="news",
                    metadata={
                        "source": source,
                        "published": pub_date,
                        "original_url": link,
                    },
                ))
        except ET.ParseError:
            pass

        return results

    def _decode_google_news_url(self, url: str) -> str:
        """Decode Google News RSS redirect URL to actual article URL"""
        # Google News URLs in RSS are redirects like:
        # https://news.google.com/rss/articles/CBMi...
        # We try to follow the redirect
        try:
            headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())
            response = requests.head(
                url,
                headers=headers,
                allow_redirects=True,
                timeout=10,
            )
            return response.url
        except Exception:
            return url
