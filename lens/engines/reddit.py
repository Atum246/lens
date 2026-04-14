"""
📱 Reddit Search Engine — Community discussions & insights 💬
"""

import re
import json
from typing import List, Optional

import requests

from lens.core.models import SearchResult, SearchType
from lens.core.rate_limiter import RateLimiter
from lens.core.privacy import PrivacyGuard


class RedditEngine:
    """
    Reddit search via public JSON API.
    No API key needed — uses .json endpoints! 🆓📱
    """

    BASE_URL = "https://www.reddit.com"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "reddit"

    def search(
        self,
        query: str,
        num_results: int = 10,
        subreddit: Optional[str] = None,
        sort: str = "relevance",
        time_range: str = "all",
    ) -> List[SearchResult]:
        """
        Search Reddit — tries JSON API first, falls back to old.reddit.com.

        Args:
            query: Search query
            num_results: Number of results
            subreddit: Optional — limit to specific subreddit
            sort: Sort by (relevance, hot, top, new, comments)
            time_range: Time filter (hour, day, week, month, year, all)

        Returns:
            List of SearchResult objects
        """
        # Try 1: Reddit JSON API
        results = self._search_json_api(query, num_results, subreddit, sort, time_range)
        if results:
            return results

        # Try 2: old.reddit.com JSON (sometimes more permissive)
        results = self._search_old_reddit(query, num_results, subreddit, sort, time_range)
        if results:
            return results

        return []

    def _search_json_api(
        self, query: str, num_results: int, subreddit: Optional[str],
        sort: str, time_range: str
    ) -> List[SearchResult]:
        """Search via Reddit JSON API"""
        self.rate_limiter.wait(self.name)

        headers = {
            "User-Agent": "Mozilla/5.0 (compatible; Lens/1.0; +https://github.com/Atum246/lens)",
            "Accept": "application/json",
        }

        if subreddit:
            url = f"{self.BASE_URL}/r/{subreddit}/search.json"
        else:
            url = f"{self.BASE_URL}/search.json"

        params = {
            "q": query,
            "sort": sort,
            "t": time_range,
            "limit": str(num_results),
            "raw_json": 1,
        }

        if subreddit:
            params["restrict_sr"] = "on"

        try:
            response = requests.get(
                url,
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

        return self._parse_reddit_data(data, num_results)

    def _search_old_reddit(
        self, query: str, num_results: int, subreddit: Optional[str],
        sort: str, time_range: str
    ) -> List[SearchResult]:
        """Search via old.reddit.com JSON — sometimes more permissive"""
        self.rate_limiter.wait(self.name)

        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json",
        }

        if subreddit:
            url = f"https://old.reddit.com/r/{subreddit}/search.json"
        else:
            url = "https://old.reddit.com/search.json"

        params = {
            "q": query,
            "sort": sort,
            "t": time_range,
            "limit": str(num_results),
            "raw_json": 1,
        }

        if subreddit:
            params["restrict_sr"] = "on"

        try:
            response = requests.get(
                url,
                params=params,
                headers=headers,
                timeout=15,
            )
            response.raise_for_status()
            data = response.json()
            self.rate_limiter.report_success(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)
            return []

        return self._parse_reddit_data(data, num_results)

    def _parse_reddit_data(self, data: dict, num_results: int) -> List[SearchResult]:
        """Parse Reddit JSON response data into SearchResults"""
        results = []
        children = data.get("data", {}).get("children", [])

        for i, child in enumerate(children[:num_results]):
            post = child.get("data", {})
            title = post.get("title", "")
            permalink = post.get("permalink", "")
            full_url = f"https://www.reddit.com{permalink}" if permalink else ""
            url = post.get("url", full_url)
            selftext = post.get("selftext", "")[:500]
            selftext = re.sub(r'<[^>]+>', '', selftext).strip()

            results.append(SearchResult(
                title=title,
                url=url if url.startswith("http") else full_url,
                snippet=selftext or f"r/{post.get('subreddit', '?')} — ⬆️ {post.get('score', 0)} | 💬 {post.get('num_comments', 0)}",
                source_engine=self.name,
                position=i + 1,
                content_type="forum",
                metadata={
                    "subreddit": post.get("subreddit", ""),
                    "score": post.get("score", 0),
                    "num_comments": post.get("num_comments", 0),
                    "author": post.get("author", ""),
                    "created_utc": post.get("created_utc", 0),
                    "permalink": full_url,
                    "is_self": post.get("is_self", False),
                    "domain": post.get("domain", ""),
                },
            ))

        return results

    def get_subreddit_hot(self, subreddit: str, num_results: int = 10) -> List[SearchResult]:
        """Get hot posts from a subreddit"""
        self.rate_limiter.wait(self.name)

        headers = {
            "User-Agent": "Mozilla/5.0 (compatible; Lens/1.0; +https://github.com/Atum246/lens)",
            "Accept": "application/json",
        }

        try:
            response = requests.get(
                f"{self.BASE_URL}/r/{subreddit}/hot.json",
                params={"limit": str(num_results), "raw_json": 1},
                headers=headers,
                timeout=15,
            )
            data = response.json()
            self.rate_limiter.report_success(self.name)

            results = []
            children = data.get("data", {}).get("children", [])
            for i, child in enumerate(children[:num_results]):
                post = child.get("data", {})
                permalink = post.get("permalink", "")
                full_url = f"https://www.reddit.com{permalink}"

                results.append(SearchResult(
                    title=post.get("title", ""),
                    url=post.get("url", full_url),
                    snippet=f"⬆️ {post.get('score', 0)} | 💬 {post.get('num_comments', 0)} | by u/{post.get('author', '?')}",
                    source_engine=self.name,
                    position=i + 1,
                    content_type="forum",
                    metadata={
                        "subreddit": post.get("subreddit", ""),
                        "score": post.get("score", 0),
                        "num_comments": post.get("num_comments", 0),
                        "permalink": full_url,
                    },
                ))

            return results
        except Exception:
            self.rate_limiter.report_failure(self.name)
            return []
