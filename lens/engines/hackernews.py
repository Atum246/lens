"""
💻 Hacker News Search Engine — Tech news & discussions 🚀
"""

import re
import json
from typing import List, Optional

import requests

from lens.core.models import SearchResult, SearchType
from lens.core.rate_limiter import RateLimiter
from lens.core.privacy import PrivacyGuard


class HackerNewsEngine:
    """
    Hacker News search via Algolia API.
    Free, no API key needed! 💻🔥
    """

    SEARCH_URL = "https://hn.algolia.com/api/v1/search"
    SEARCH_BY_DATE_URL = "https://hn.algolia.com/api1/search_by_date"
    ITEM_URL = "https://hn.algolia.com/api/v1/items"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "hackernews"

    def search(
        self,
        query: str,
        num_results: int = 10,
        tags: str = "story",
        sort_by_date: bool = False,
        time_range: Optional[str] = None,
    ) -> List[SearchResult]:
        """
        Search Hacker News.

        Args:
            query: Search query
            num_results: Number of results
            tags: Content type filter (story, comment, ask_hn, show_hn, poll)
            sort_by_date: Sort by date instead of relevance
            time_range: Numeric filter for time (e.g., 'created_at_i>1609459200')

        Returns:
            List of SearchResult objects
        """
        self.rate_limiter.wait(self.name)

        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())
        url = self.SEARCH_BY_DATE_URL if sort_by_date else self.SEARCH_URL

        params = {
            "query": query,
            "tags": tags,
            "hitsPerPage": str(num_results),
        }

        if time_range:
            params["numericFilters"] = time_range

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

        results = []
        for i, hit in enumerate(data.get("hits", [])[:num_results]):
            title = hit.get("title", "") or ""
            url = hit.get("url", "")
            if not url:
                url = f"https://news.ycombinator.com/item?id={hit.get('objectID', '')}"

            story_text = hit.get("story_text", "") or ""
            comment_text = hit.get("comment_text", "") or ""
            snippet = (story_text or comment_text or "")[:300]
            snippet = re.sub(r'<[^>]+>', '', snippet).strip()

            results.append(SearchResult(
                title=title,
                url=url,
                snippet=snippet,
                source_engine=self.name,
                position=i + 1,
                content_type="tech_news",
                metadata={
                    "points": hit.get("points", 0),
                    "num_comments": hit.get("num_comments", 0),
                    "author": hit.get("author", ""),
                    "created_at": hit.get("created_at", ""),
                    "hn_id": hit.get("objectID", ""),
                    "story_url": f"https://news.ycombinator.com/item?id={hit.get('objectID', '')}",
                },
            ))

        return results

    def get_top_stories(self, num_results: int = 10) -> List[SearchResult]:
        """Get current top stories from Hacker News"""
        self.rate_limiter.wait(self.name)

        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        try:
            # Get top story IDs
            response = requests.get(
                "https://hacker-news.firebaseio.com/v0/topstories.json",
                headers=headers,
                timeout=15,
            )
            story_ids = response.json()[:num_results]

            results = []
            for i, story_id in enumerate(story_ids):
                try:
                    story_resp = requests.get(
                        f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json",
                        headers=headers,
                        timeout=10,
                    )
                    story = story_resp.json()

                    url = story.get("url", "")
                    if not url:
                        url = f"https://news.ycombinator.com/item?id={story_id}"

                    results.append(SearchResult(
                        title=story.get("title", ""),
                        url=url,
                        snippet=f"⬆️ {story.get('score', 0)} points | 💬 {story.get('descendants', 0)} comments",
                        source_engine=self.name,
                        position=i + 1,
                        content_type="tech_news",
                        metadata={
                            "points": story.get("score", 0),
                            "num_comments": story.get("descendants", 0),
                            "author": story.get("by", ""),
                            "hn_id": str(story_id),
                            "story_url": f"https://news.ycombinator.com/item?id={story_id}",
                        },
                    ))
                except Exception:
                    continue

            self.rate_limiter.report_success(self.name)
            return results
        except Exception:
            self.rate_limiter.report_failure(self.name)
            return []
