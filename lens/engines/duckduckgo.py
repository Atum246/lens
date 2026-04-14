"""
🔍 DuckDuckGo Search Engine — No API key needed! 🦆
"""

import re
import json
import time
from typing import List, Optional
from urllib.parse import quote_plus, urlparse, parse_qs

import requests

from lens.core.models import SearchResult, SearchType
from lens.core.rate_limiter import RateLimiter
from lens.core.privacy import PrivacyGuard


class DuckDuckGoEngine:
    """
    DuckDuckGo search engine implementation.
    Supports web, images, news, and video search.
    No API key required! 🆓
    """

    BASE_URL = "https://html.duckduckgo.com/html/"
    IMAGE_URL = "https://duckduckgo.com/i.js"
    NEWS_URL = "https://duckduckgo.com/news.js"
    VIDEO_URL = "https://duckduckgo.com/v.js"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "duckduckgo"

    def search(
        self,
        query: str,
        num_results: int = 10,
        search_type: SearchType = SearchType.WEB,
        region: str = "wt-wt",
        safesearch: str = "moderate",
        time_range: Optional[str] = None,
    ) -> List[SearchResult]:
        """
        Search DuckDuckGo.

        Args:
            query: Search query string
            num_results: Number of results to return
            search_type: Type of search (web, images, news, videos)
            region: Region code (e.g., 'us-en', 'wt-wt')
            safesearch: Safe search level ('on', 'moderate', 'off')
            time_range: Time filter ('d'=day, 'w'=week, 'm'=month, 'y'=year)

        Returns:
            List of SearchResult objects
        """
        if search_type == SearchType.WEB:
            return self._search_web(query, num_results, region, safesearch, time_range)
        elif search_type == SearchType.IMAGES:
            return self._search_images(query, num_results, region, safesearch)
        elif search_type == SearchType.NEWS:
            return self._search_news(query, num_results, region, safesearch, time_range)
        elif search_type == SearchType.VIDEOS:
            return self._search_videos(query, num_results, region, safesearch)
        else:
            return self._search_web(query, num_results, region, safesearch, time_range)

    def _search_web(
        self,
        query: str,
        num_results: int,
        region: str,
        safesearch: str,
        time_range: Optional[str],
    ) -> List[SearchResult]:
        """Web search via DuckDuckGo — tries HTML first, falls back to JSON API"""
        # Try 1: DuckDuckGo Lite (more bot-friendly than full HTML)
        results = self._search_via_lite(query, num_results, region, safesearch, time_range)
        if results:
            return results

        # Try 2: DuckDuckGo HTML (original method)
        results = self._search_via_html(query, num_results, region, safesearch, time_range)
        if results:
            return results

        # Try 3: DuckDuckGo Instant Answer API + related topics
        return self._search_via_instant(query, num_results)

    def _search_via_lite(
        self, query: str, num_results: int, region: str, safesearch: str, time_range: Optional[str]
    ) -> List[SearchResult]:
        """Search via DuckDuckGo Lite — lighter, less likely to CAPTCHA"""
        self.rate_limiter.wait(self.name)

        headers = {
            "User-Agent": self.rate_limiter.get_user_agent(),
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "en-US,en;q=0.9",
        }

        params = {
            "q": query,
            "kl": region if region != "wt-wt" else "",
            "df": time_range or "",
        }

        safesearch_map = {"on": "1", "moderate": "-1", "off": "-2"}
        params["kp"] = safesearch_map.get(safesearch, "-1")

        try:
            response = requests.get(
                "https://lite.duckduckgo.com/lite/",
                params=params,
                headers=headers,
                timeout=15,
            )

            if response.status_code == 200 and "result" in response.text.lower():
                self.rate_limiter.report_success(self.name)
                return self._parse_lite_results(response.text, num_results)

            self.rate_limiter.report_failure(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)

        return []

    def _parse_lite_results(self, html: str, max_results: int) -> List[SearchResult]:
        """Parse DuckDuckGo Lite results"""
        results = []

        # DDG Lite uses simpler table-based HTML
        # Find links in result rows
        rows = re.findall(
            r'<a[^>]*rel="nofollow"[^>]*href="(.*?)"[^>]*>(.*?)</a>',
            html, re.DOTALL,
        )

        for i, (raw_url, raw_title) in enumerate(rows[:max_results]):
            title = re.sub(r'<[^>]+>', '', raw_title).strip()
            actual_url = self._extract_actual_url(raw_url)

            if not actual_url or "duckduckgo.com" in actual_url:
                continue
            if not title or len(title) < 3:
                continue

            results.append(SearchResult(
                title=title,
                url=actual_url,
                snippet="",
                source_engine=self.name,
                position=len(results) + 1,
                content_type="web",
            ))

        return results

    def _search_via_html(
        self, query: str, num_results: int, region: str, safesearch: str, time_range: Optional[str]
    ) -> List[SearchResult]:
        """Search via DuckDuckGo HTML (original method)"""
        self.rate_limiter.wait(self.name)

        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())
        params = {
            "q": query,
            "b": "",
            "kl": region,
            "df": time_range or "",
        }

        safesearch_map = {"on": "1", "moderate": "-1", "off": "-2"}
        params["kp"] = safesearch_map.get(safesearch, "-1")

        try:
            response = requests.get(
                self.BASE_URL,
                params=params,
                headers=headers,
                proxies=self.privacy.get_proxy_dict(),
                timeout=30,
            )
            response.raise_for_status()
            self.rate_limiter.report_success(self.name)
        except Exception as e:
            self.rate_limiter.report_failure(self.name)
            return []

        results = self._parse_web_results(response.text, num_results)
        return results

    def _search_via_instant(self, query: str, num_results: int) -> List[SearchResult]:
        """Fallback: DuckDuckGo Instant Answer API"""
        self.rate_limiter.wait(self.name)

        try:
            response = requests.get(
                "https://api.duckduckgo.com/",
                params={"q": query, "format": "json", "no_html": 1, "skip_disambig": 1},
                headers={"User-Agent": self.rate_limiter.get_user_agent()},
                timeout=15,
            )

            if response.status_code == 200:
                data = response.json()
                self.rate_limiter.report_success(self.name)

                results = []

                # Abstract
                if data.get("AbstractText"):
                    results.append(SearchResult(
                        title=data.get("Heading", query),
                        url=data.get("AbstractURL", ""),
                        snippet=data.get("AbstractText", "")[:300],
                        source_engine=self.name,
                        position=1,
                        content_type="web",
                    ))

                # Related topics
                for i, topic in enumerate(data.get("RelatedTopics", [])[:num_results]):
                    if isinstance(topic, dict) and topic.get("Text"):
                        url = topic.get("FirstURL", "")
                        if url:
                            results.append(SearchResult(
                                title=topic.get("Text", "")[:100],
                                url=url,
                                snippet=topic.get("Text", "")[:300],
                                source_engine=self.name,
                                position=len(results) + 1,
                                content_type="web",
                            ))

                return results[:num_results]
            self.rate_limiter.report_failure(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)

        return []

    def _parse_web_results(self, html: str, max_results: int) -> List[SearchResult]:
        """Parse DuckDuckGo HTML results"""
        results = []

        # Find result blocks
        result_blocks = re.findall(
            r'<div class="result[^"]*"[^>]*>(.*?)</div>\s*</div>',
            html,
            re.DOTALL,
        )

        for i, block in enumerate(result_blocks[:max_results]):
            # Extract title and URL
            link_match = re.search(r'<a[^>]*class="result__a"[^>]*href="(.*?)"[^>]*>(.*?)</a>', block, re.DOTALL)
            if not link_match:
                continue

            raw_url = link_match.group(1)
            title = re.sub(r'<[^>]+>', '', link_match.group(2)).strip()

            # Decode DuckDuckGo redirect URL
            actual_url = self._extract_actual_url(raw_url)
            if not actual_url:
                continue

            # Extract snippet
            snippet_match = re.search(r'<a class="result__snippet"[^>]*>(.*?)</a>', block, re.DOTALL)
            snippet = ""
            if snippet_match:
                snippet = re.sub(r'<[^>]+>', '', snippet_match.group(1)).strip()

            results.append(SearchResult(
                title=title,
                url=actual_url,
                snippet=snippet,
                source_engine=self.name,
                position=i + 1,
                content_type="web",
            ))

        return results

    def _search_images(
        self,
        query: str,
        num_results: int,
        region: str,
        safesearch: str,
    ) -> List[SearchResult]:
        """Image search via DuckDuckGo"""
        self.rate_limiter.wait(self.name)

        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())
        headers["Referer"] = "https://duckduckgo.com/"

        params = {
            "l": region,
            "o": "json",
            "q": query,
            "vqd": "",
            "f": ",,,",
            "p": "1" if safesearch == "on" else "-1",
        }

        try:
            # First get vqd token
            search_resp = requests.get(
                "https://duckduckgo.com/",
                params={"q": query},
                headers=headers,
                timeout=30,
            )
            vqd_match = re.search(r'vqd="([^"]+)"', search_resp.text)
            if vqd_match:
                params["vqd"] = vqd_match.group(1)

            response = requests.get(
                self.IMAGE_URL,
                params=params,
                headers=headers,
                timeout=30,
            )

            if response.status_code == 200:
                data = response.json()
                results = []
                for i, item in enumerate(data.get("results", [])[:num_results]):
                    results.append(SearchResult(
                        title=item.get("title", ""),
                        url=item.get("url", ""),
                        snippet=f"Image: {item.get('width', '?')}x{item.get('height', '?')}",
                        source_engine=self.name,
                        position=i + 1,
                        content_type="image",
                        metadata={
                            "image_url": item.get("image", ""),
                            "thumbnail": item.get("thumbnail", ""),
                            "width": item.get("width", 0),
                            "height": item.get("height", 0),
                            "source": item.get("source", ""),
                        },
                    ))
                return results
            self.rate_limiter.report_success(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)

        return []

    def _search_news(
        self,
        query: str,
        num_results: int,
        region: str,
        safesearch: str,
        time_range: Optional[str],
    ) -> List[SearchResult]:
        """News search via DuckDuckGo"""
        self.rate_limiter.wait(self.name)

        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())
        headers["Referer"] = "https://duckduckgo.com/"

        params = {
            "q": query,
            "kl": region,
            "kp": "1" if safesearch == "on" else "-1",
            "df": time_range or "",
            "o": "json",
            "noamp": "1",
        }

        try:
            response = requests.get(
                "https://duckduckgo.com/news.js",
                params=params,
                headers=headers,
                timeout=30,
            )

            if response.status_code == 200:
                data = response.json()
                results = []
                for i, item in enumerate(data.get("results", [])[:num_results]):
                    results.append(SearchResult(
                        title=item.get("title", ""),
                        url=item.get("url", ""),
                        snippet=item.get("excerpt", ""),
                        source_engine=self.name,
                        position=i + 1,
                        content_type="news",
                        metadata={
                            "date": item.get("date", ""),
                            "source": item.get("url", ""),
                            "image": item.get("image", ""),
                        },
                    ))
                return results
            self.rate_limiter.report_success(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)

        return []

    def _search_videos(
        self,
        query: str,
        num_results: int,
        region: str,
        safesearch: str,
    ) -> List[SearchResult]:
        """Video search via DuckDuckGo"""
        self.rate_limiter.wait(self.name)

        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())
        headers["Referer"] = "https://duckduckgo.com/"

        params = {
            "q": query,
            "kl": region,
            "o": "json",
            "p": "1" if safesearch == "on" else "-1",
        }

        try:
            response = requests.get(
                "https://duckduckgo.com/v.js",
                params=params,
                headers=headers,
                timeout=30,
            )

            if response.status_code == 200:
                data = response.json()
                results = []
                for i, item in enumerate(data.get("results", [])[:num_results]):
                    results.append(SearchResult(
                        title=item.get("title", ""),
                        url=item.get("content", ""),
                        snippet=item.get("description", ""),
                        source_engine=self.name,
                        position=i + 1,
                        content_type="video",
                        metadata={
                            "duration": item.get("duration", ""),
                            "publisher": item.get("publisher", ""),
                            "embed_url": item.get("embed", ""),
                            "images": item.get("images", {}),
                        },
                    ))
                return results
            self.rate_limiter.report_success(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)

        return []

    def _extract_actual_url(self, ddg_url: str) -> str:
        """Extract actual URL from DuckDuckGo redirect"""
        if ddg_url.startswith("//"):
            ddg_url = "https:" + ddg_url

        parsed = urlparse(ddg_url)
        if "duckduckgo.com" in parsed.netloc:
            qs = parse_qs(parsed.query)
            if "uddg" in qs:
                return qs["uddg"][0]
            if "u" in qs:
                return qs["u"][0]

        return ddg_url
