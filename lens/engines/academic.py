"""
🔬 Semantic Scholar Engine — Academic paper search 📄
"""

import re
import json
from typing import List, Optional

import requests

from lens.core.models import SearchResult, SearchType
from lens.core.rate_limiter import RateLimiter
from lens.core.privacy import PrivacyGuard


class SemanticScholarEngine:
    """
    Semantic Scholar academic paper search.
    Free API — no key required for basic usage! 🆓🔬
    """

    API_URL = "https://api.semanticscholar.org/graph/v1"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "semantic_scholar"

    def search(
        self,
        query: str,
        num_results: int = 10,
        year: Optional[str] = None,
        fields_of_study: Optional[List[str]] = None,
        open_access_only: bool = False,
    ) -> List[SearchResult]:
        """
        Search academic papers on Semantic Scholar.

        Args:
            query: Search query
            num_results: Number of results
            year: Year filter (e.g., '2023', '2020-2024')
            fields_of_study: Filter by fields (e.g., ['Computer Science', 'Physics'])
            open_access_only: Only return open access papers

        Returns:
            List of SearchResult objects
        """
        self.rate_limiter.wait(self.name)

        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())
        headers["Accept"] = "application/json"

        params = {
            "query": query,
            "limit": str(min(num_results, 100)),
            "fields": "title,abstract,url,year,authors,citationCount,openAccessPdf,venue,externalIds,publicationTypes",
        }

        if year:
            params["year"] = year
        if fields_of_study:
            params["fieldsOfStudy"] = ",".join(fields_of_study)
        if open_access_only:
            params["openAccessPdf"] = ""

        try:
            response = requests.get(
                f"{self.API_URL}/paper/search",
                params=params,
                headers=headers,
                proxies=self.privacy.get_proxy_dict(),
                timeout=20,
            )
            response.raise_for_status()
            data = response.json()
            self.rate_limiter.report_success(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)
            return []

        results = []
        for i, paper in enumerate(data.get("data", [])[:num_results]):
            title = paper.get("title", "")
            abstract = paper.get("abstract", "") or ""
            abstract = abstract[:500]
            url = paper.get("url", "")
            if not url:
                # Try DOI
                doi = paper.get("externalIds", {}).get("DOI", "")
                if doi:
                    url = f"https://doi.org/{doi}"

            authors = paper.get("authors", [])
            author_names = ", ".join([a.get("name", "") for a in authors[:3]])
            if len(authors) > 3:
                author_names += " et al."

            venue = paper.get("venue", "")
            year_val = paper.get("year", "")
            citations = paper.get("citationCount", 0)
            pub_types = paper.get("publicationTypes", [])

            snippet_parts = []
            if author_names:
                snippet_parts.append(f"👤 {author_names}")
            if year_val:
                snippet_parts.append(f"📅 {year_val}")
            if venue:
                snippet_parts.append(f"📖 {venue}")
            snippet_parts.append(f"📊 {citations} citations")
            if abstract:
                snippet_parts.append(f"\n{abstract}")

            results.append(SearchResult(
                title=title,
                url=url,
                snippet=" | ".join(snippet_parts) if not abstract else "\n".join(snippet_parts),
                source_engine=self.name,
                position=i + 1,
                content_type="academic",
                metadata={
                    "authors": [a.get("name", "") for a in authors],
                    "year": year_val,
                    "venue": venue,
                    "citation_count": citations,
                    "publication_types": pub_types,
                    "paper_id": paper.get("paperId", ""),
                    "doi": paper.get("externalIds", {}).get("DOI", ""),
                    "arxiv_id": paper.get("externalIds", {}).get("ArXiv", ""),
                    "open_access_url": paper.get("openAccessPdf", {}).get("url", "") if paper.get("openAccessPdf") else "",
                },
            ))

        return results

    def get_paper(self, paper_id: str) -> Optional[SearchResult]:
        """Get details for a specific paper by ID, DOI, or ArXiv ID"""
        self.rate_limiter.wait(self.name)

        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        try:
            response = requests.get(
                f"{self.API_URL}/paper/{paper_id}",
                params={
                    "fields": "title,abstract,url,year,authors,citationCount,referenceCount,venue,externalIds,openAccessPdf,tldr",
                },
                headers=headers,
                timeout=15,
            )
            if response.status_code == 200:
                paper = response.json()
                self.rate_limiter.report_success(self.name)

                title = paper.get("title", "")
                abstract = paper.get("abstract", "") or ""
                url = paper.get("url", "")
                authors = paper.get("authors", [])
                author_names = ", ".join([a.get("name", "") for a in authors[:5]])

                tldr = paper.get("tldr", {})
                tldr_text = tldr.get("text", "") if tldr else ""

                return SearchResult(
                    title=title,
                    url=url,
                    snippet=tldr_text or abstract[:500],
                    source_engine=self.name,
                    content_type="academic",
                    metadata={
                        "authors": [a.get("name", "") for a in authors],
                        "year": paper.get("year", ""),
                        "venue": paper.get("venue", ""),
                        "citation_count": paper.get("citationCount", 0),
                        "reference_count": paper.get("referenceCount", 0),
                        "doi": paper.get("externalIds", {}).get("DOI", ""),
                        "tldr": tldr_text,
                        "full_abstract": abstract,
                    },
                )
            self.rate_limiter.report_failure(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)

        return None
