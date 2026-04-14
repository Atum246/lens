"""
📚 Wikipedia Search Engine — The encyclopedia of the internet 🌐
"""

import re
import json
from typing import List, Optional

import requests

from lens.core.models import SearchResult, SearchType
from lens.core.rate_limiter import RateLimiter
from lens.core.privacy import PrivacyGuard


class WikipediaEngine:
    """
    Wikipedia search engine.
    Supports search and direct article access.
    Completely free, no API key! 🆓📚
    """

    API_URL = "https://en.wikipedia.org/w/api.php"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "wikipedia"

    def search(
        self,
        query: str,
        num_results: int = 5,
        language: str = "en",
        search_type: SearchType = SearchType.WEB,
    ) -> List[SearchResult]:
        """
        Search Wikipedia.

        Args:
            query: Search query
            num_results: Number of results
            language: Wikipedia language code (en, es, fr, de, etc.)
            search_type: Ignored — always returns encyclopedia results

        Returns:
            List of SearchResult objects from Wikipedia
        """
        self.rate_limiter.wait(self.name)

        api_url = f"https://{language}.wikipedia.org/w/api.php"
        # Wikipedia requires a descriptive User-Agent per their API policy
        headers = {
            "User-Agent": "Lens/1.0 (Web Research Engine; https://github.com/Atum246/lens; contact@example.com)",
            "Accept": "application/json",
        }

        params = {
            "action": "query",
            "list": "search",
            "srsearch": query,
            "srlimit": str(num_results),
            "srprop": "snippet|titlesnippet|size|wordcount|timestamp",
            "format": "json",
            "utf8": 1,
        }

        try:
            response = requests.get(
                api_url,
                params=params,
                headers=headers,
                proxies=self.privacy.get_proxy_dict(),
                timeout=15,
            )
            response.raise_for_status()
            data = response.json()
            self.rate_limiter.report_success(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)
            return []

        results = []
        search_items = data.get("query", {}).get("search", [])

        for i, item in enumerate(search_items[:num_results]):
            title = item.get("title", "")
            snippet = item.get("snippet", "")
            # Clean HTML tags from snippet
            snippet = re.sub(r'<[^>]+>', '', snippet)
            snippet = re.sub(r'\s+', ' ', snippet).strip()

            page_url = f"https://{language}.wikipedia.org/wiki/{title.replace(' ', '_')}"

            results.append(SearchResult(
                title=title,
                url=page_url,
                snippet=snippet,
                source_engine=self.name,
                position=i + 1,
                content_type="encyclopedia",
                metadata={
                    "word_count": item.get("wordcount", 0),
                    "size": item.get("size", 0),
                    "timestamp": item.get("timestamp", ""),
                    "language": language,
                },
            ))

        return results

    def get_article(self, title: str, language: str = "en") -> Optional[SearchResult]:
        """Get a specific Wikipedia article by title"""
        self.rate_limiter.wait(self.name)

        api_url = f"https://{language}.wikipedia.org/w/api.php"
        headers = {
            "User-Agent": "Lens/1.0 (Web Research Engine; https://github.com/Atum246/lens; contact@example.com)",
            "Accept": "application/json",
        }

        params = {
            "action": "query",
            "titles": title,
            "prop": "extracts|info",
            "exintro": True,
            "explaintext": True,
            "inprop": "url",
            "format": "json",
        }

        try:
            response = requests.get(
                api_url,
                params=params,
                headers=headers,
                proxies=self.privacy.get_proxy_dict(),
                timeout=15,
            )
            data = response.json()
            pages = data.get("query", {}).get("pages", {})

            for page_id, page in pages.items():
                if page_id == "-1":
                    return None

                return SearchResult(
                    title=page.get("title", ""),
                    url=page.get("fullurl", f"https://{language}.wikipedia.org/wiki/{title.replace(' ', '_')}"),
                    snippet=page.get("extract", "")[:500],
                    source_engine=self.name,
                    content_type="encyclopedia",
                    metadata={
                        "full_extract": page.get("extract", ""),
                        "word_count": page.get("length", 0),
                    },
                )
            self.rate_limiter.report_success(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)

        return None

    def get_summary(self, title: str, sentences: int = 5, language: str = "en") -> str:
        """Get a short summary of a Wikipedia article"""
        self.rate_limiter.wait(self.name)

        api_url = f"https://{language}.wikipedia.org/w/api.php"
        headers = {
            "User-Agent": "Lens/1.0 (Web Research Engine; https://github.com/Atum246/lens; contact@example.com)",
            "Accept": "application/json",
        }

        params = {
            "action": "query",
            "titles": title,
            "prop": "extracts",
            "exintro": True,
            "explaintext": True,
            "exsentences": str(sentences),
            "format": "json",
        }

        try:
            response = requests.get(
                api_url,
                params=params,
                headers=headers,
                proxies=self.privacy.get_proxy_dict(),
                timeout=15,
            )
            data = response.json()
            pages = data.get("query", {}).get("pages", {})

            for page in pages.values():
                return page.get("extract", "")
            self.rate_limiter.report_success(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)

        return ""
