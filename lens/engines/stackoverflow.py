"""
🧑‍💻 StackOverflow Search Engine — Developer Q&A 💡
"""

import re
import json
from typing import List, Optional

import requests

from lens.core.models import SearchResult, SearchType
from lens.core.rate_limiter import RateLimiter
from lens.core.privacy import PrivacyGuard


class StackOverflowEngine:
    """
    StackOverflow search via StackExchange API.
    Free — no API key for basic usage! 🆓🧑‍💻
    """

    API_URL = "https://api.stackexchange.com/2.3"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "stackoverflow"

    def search(
        self,
        query: str,
        num_results: int = 10,
        sort: str = "relevance",
        tags: Optional[List[str]] = None,
        accepted_only: bool = False,
    ) -> List[SearchResult]:
        """
        Search StackOverflow questions.

        Args:
            query: Search query
            num_results: Number of results
            sort: Sort method (relevance, activity, votes, creation)
            tags: Filter by tags (e.g., ['python', 'django'])
            accepted_only: Only show questions with accepted answers

        Returns:
            List of SearchResult objects
        """
        self.rate_limiter.wait(self.name)

        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        params = {
            "order": "desc",
            "sort": sort,
            "intitle": query,
            "site": "stackoverflow",
            "pagesize": str(min(num_results, 50)),
            "filter": "default",
        }

        if tags:
            params["tagged"] = ";".join(tags)

        if accepted_only:
            params["accepted"] = "True"

        try:
            response = requests.get(
                f"{self.API_URL}/search/advanced",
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
        for i, item in enumerate(data.get("items", [])[:num_results]):
            title = item.get("title", "")
            link = item.get("link", "")
            tags_str = ", ".join(item.get("tags", []))
            score = item.get("score", 0)
            answers = item.get("answer_count", 0)
            is_answered = item.get("is_answered", False)

            snippet_parts = []
            if tags_str:
                snippet_parts.append(f"🏷️ {tags_str}")
            snippet_parts.append(f"⬆️ {score} | 💬 {answers} answers")
            if item.get("accepted_answer_id"):
                snippet_parts.append("✅ Accepted answer")

            results.append(SearchResult(
                title=title,
                url=link,
                snippet=" | ".join(snippet_parts),
                source_engine=self.name,
                position=i + 1,
                content_type="developer_qa",
                metadata={
                    "question_id": item.get("question_id", 0),
                    "tags": item.get("tags", []),
                    "score": score,
                    "answer_count": answers,
                    "is_answered": is_answered,
                    "view_count": item.get("view_count", 0),
                    "owner": item.get("owner", {}).get("display_name", ""),
                    "creation_date": item.get("creation_date", 0),
                    "accepted_answer_id": item.get("accepted_answer_id"),
                },
            ))

        return results

    def get_question_answers(self, question_id: int, num_answers: int = 3) -> dict:
        """Get answers for a specific StackOverflow question"""
        self.rate_limiter.wait(self.name)

        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        try:
            response = requests.get(
                f"{self.API_URL}/questions/{question_id}/answers",
                params={
                    "order": "desc",
                    "sort": "votes",
                    "site": "stackoverflow",
                    "pagesize": str(num_answers),
                    "filter": "withbody",
                },
                headers=headers,
                timeout=15,
            )
            data = response.json()
            self.rate_limiter.report_success(self.name)

            answers = []
            for item in data.get("items", []):
                body = item.get("body", "")
                # Basic HTML to text conversion
                body = re.sub(r'<[^>]+>', ' ', body)
                body = re.sub(r'\s+', ' ', body).strip()

                answers.append({
                    "answer_id": item.get("answer_id", 0),
                    "score": item.get("score", 0),
                    "is_accepted": item.get("is_accepted", False),
                    "body": body[:2000],
                    "owner": item.get("owner", {}).get("display_name", ""),
                    "link": item.get("link", ""),
                })

            return {"question_id": question_id, "answers": answers}
        except Exception:
            self.rate_limiter.report_failure(self.name)
            return {"question_id": question_id, "answers": []}
