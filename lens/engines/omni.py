"""
🌐 Omni Engine — Searches EVERYTHING on the web
The unified mega-engine that combines all sources
"""

import re
import json
import time
import xml.etree.ElementTree as ET
from typing import List, Optional, Dict, Any
from urllib.parse import quote_plus, urlencode, urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

from lens.core.models import SearchResult, SearchType
from lens.core.rate_limiter import RateLimiter
from lens.core.privacy import PrivacyGuard


class GoogleEngine:
    """
    Google Search via scraping — no API key! 🆓
    Uses the standard Google search HTML results
    """

    BASE_URL = "https://www.google.com/search"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "google"

    def search(
        self,
        query: str,
        num_results: int = 10,
        search_type: SearchType = SearchType.WEB,
        time_range: Optional[str] = None,
        region: str = "us",
        language: str = "en",
    ) -> List[SearchResult]:
        self.rate_limiter.wait(self.name)

        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())
        headers["Accept-Language"] = f"{language}-{region},{language};q=0.9"

        params = {
            "q": query,
            "num": str(min(num_results, 30)),
            "hl": language,
            "gl": region,
        }

        if time_range:
            time_map = {"d": "d", "w": "w", "m": "m", "y": "y"}
            params["tbs"] = f"qdr:{time_map.get(time_range, 'y')}"

        if search_type == SearchType.NEWS:
            params["tbm"] = "nws"
        elif search_type == SearchType.IMAGES:
            params["tbm"] = "isch"
        elif search_type == SearchType.VIDEOS:
            params["tbm"] = "vid"

        try:
            response = requests.get(
                self.BASE_URL,
                params=params,
                headers=headers,
                proxies=self.privacy.get_proxy_dict(),
                timeout=15,
            )

            if response.status_code == 429:
                self.rate_limiter.report_failure(self.name)
                return []

            self.rate_limiter.report_success(self.name)
            return self._parse_results(response.text, num_results)
        except Exception:
            self.rate_limiter.report_failure(self.name)
            return []

    def _parse_results(self, html: str, max_results: int) -> List[SearchResult]:
        results = []

        # Parse Google result blocks
        # Look for result containers with URLs
        blocks = re.findall(
            r'<div class="[^"]*(?:g |MjjYud)[^"]*">(.*?)</div>\s*</div>',
            html, re.DOTALL,
        )

        if not blocks:
            # Fallback: extract all links with titles
            blocks = re.findall(
                r'<a[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>',
                html, re.DOTALL,
            )
            for i, (url, raw_title) in enumerate(blocks[:max_results]):
                if "google.com" in url or "googleapis.com" in url:
                    continue
                title = re.sub(r'<[^>]+>', '', raw_title).strip()
                if title and len(title) > 5:
                    results.append(SearchResult(
                        title=title,
                        url=url,
                        snippet="",
                        source_engine=self.name,
                        position=i + 1,
                        content_type="web",
                    ))
            return results

        for i, block in enumerate(blocks[:max_results]):
            # Extract URL
            url_match = re.search(r'href="(https?://[^"]+)"', block)
            if not url_match:
                continue
            url = url_match.group(1)

            if "google.com" in url or "googleapis.com" in url:
                continue

            # Extract title
            title_match = re.search(r'<h3[^>]*>(.*?)</h3>', block, re.DOTALL)
            title = re.sub(r'<[^>]+>', '', title_match.group(1)).strip() if title_match else ""

            # Extract snippet
            snippet_match = re.search(
                r'<div[^>]*class="[^"]*VwiC3b[^"]*"[^>]*>(.*?)</div>',
                block, re.DOTALL,
            )
            snippet = ""
            if snippet_match:
                snippet = re.sub(r'<[^>]+>', '', snippet_match.group(1)).strip()

            if title or snippet:
                results.append(SearchResult(
                    title=title,
                    url=url,
                    snippet=snippet,
                    source_engine=self.name,
                    position=i + 1,
                    content_type="web",
                ))

        return results


class BingEngine:
    """
    Bing Search via scraping — no API key! 🆓
    """

    BASE_URL = "https://www.bing.com/search"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "bing"

    def search(
        self,
        query: str,
        num_results: int = 10,
        search_type: SearchType = SearchType.WEB,
        time_range: Optional[str] = None,
    ) -> List[SearchResult]:
        self.rate_limiter.wait(self.name)

        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        params = {
            "q": query,
            "count": str(min(num_results, 30)),
        }

        if time_range:
            time_map = {"d": "Day", "w": "Week", "m": "Month"}
            params["filters"] = f"ex1%3a\"ez5_{time_map.get(time_range, 'Year')}\""

        if search_type == SearchType.NEWS:
            params["q"] += " news"

        try:
            response = requests.get(
                self.BASE_URL,
                params=params,
                headers=headers,
                proxies=self.privacy.get_proxy_dict(),
                timeout=15,
            )

            if response.status_code == 429:
                self.rate_limiter.report_failure(self.name)
                return []

            self.rate_limiter.report_success(self.name)
            return self._parse_results(response.text, num_results)
        except Exception:
            self.rate_limiter.report_failure(self.name)
            return []

    def _parse_results(self, html: str, max_results: int) -> List[SearchResult]:
        results = []

        # Bing result blocks
        blocks = re.findall(
            r'<li class="b_algo">(.*?)</li>',
            html, re.DOTALL,
        )

        for i, block in enumerate(blocks[:max_results]):
            link_match = re.search(r'<a[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>', block, re.DOTALL)
            if not link_match:
                continue

            url = link_match.group(1)
            title = re.sub(r'<[^>]+>', '', link_match.group(2)).strip()

            snippet_match = re.search(r'<p[^>]*>(.*?)</p>', block, re.DOTALL)
            snippet = re.sub(r'<[^>]+>', '', snippet_match.group(1)).strip() if snippet_match else ""

            if "bing.com" not in url and title:
                results.append(SearchResult(
                    title=title,
                    url=url,
                    snippet=snippet,
                    source_engine=self.name,
                    position=i + 1,
                    content_type="web",
                ))

        return results


class BraveEngine:
    """
    Brave Search — uses free web discovery endpoint 🦁
    """

    SEARCH_URL = "https://search.brave.com/search"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "brave"

    def search(
        self,
        query: str,
        num_results: int = 10,
        search_type: SearchType = SearchType.WEB,
    ) -> List[SearchResult]:
        self.rate_limiter.wait(self.name)

        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())
        headers["Accept"] = "text/html"

        params = {"q": query}

        try:
            response = requests.get(
                self.SEARCH_URL,
                params=params,
                headers=headers,
                proxies=self.privacy.get_proxy_dict(),
                timeout=15,
            )

            if response.status_code == 200:
                self.rate_limiter.report_success(self.name)
                return self._parse_results(response.text, num_results)
            self.rate_limiter.report_failure(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)

        return []

    def _parse_results(self, html: str, max_results: int) -> List[SearchResult]:
        results = []

        # Brave result extraction
        blocks = re.findall(
            r'<div[^>]*class="[^"]*snippet[^"]*"[^>]*>(.*?)</div>\s*</div>',
            html, re.DOTALL,
        )

        for i, block in enumerate(blocks[:max_results]):
            link_match = re.search(r'<a[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>', block, re.DOTALL)
            if not link_match:
                continue

            url = link_match.group(1)
            title = re.sub(r'<[^>]+>', '', link_match.group(2)).strip()

            snippet_match = re.search(r'<p[^>]*>(.*?)</p>', block, re.DOTALL)
            snippet = re.sub(r'<[^>]+>', '', snippet_match.group(1)).strip() if snippet_match else ""

            if "brave.com" not in url and title:
                results.append(SearchResult(
                    title=title,
                    url=url,
                    snippet=snippet,
                    source_engine=self.name,
                    position=i + 1,
                    content_type="web",
                ))

        return results


class GitHubEngine:
    """
    GitHub Search — repos, code, users, issues — no API key! 🐙
    """

    SEARCH_URL = "https://github.com/search"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "github"

    def search(
        self,
        query: str,
        num_results: int = 10,
        search_type: str = "repositories",
        sort: str = "best_match",
        language: Optional[str] = None,
    ) -> List[SearchResult]:
        """
        Search GitHub.

        Args:
            query: Search query
            num_results: Number of results
            search_type: Type (repositories, code, issues, users, discussions)
            sort: Sort (best_match, stars, forks, updated, created)
            language: Filter by programming language
        """
        self.rate_limiter.wait(self.name)

        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        type_map = {
            "repositories": "repositories",
            "repos": "repositories",
            "code": "code",
            "issues": "issues",
            "users": "users",
            "discussions": "discussions",
        }

        params = {
            "q": query,
            "type": type_map.get(search_type, "repositories"),
            "s": sort,
            "o": "desc",
        }

        if language:
            params["l"] = language

        try:
            response = requests.get(
                self.SEARCH_URL,
                params=params,
                headers=headers,
                proxies=self.privacy.get_proxy_dict(),
                timeout=15,
            )

            if response.status_code == 200:
                self.rate_limiter.report_success(self.name)
                return self._parse_results(response.text, num_results, search_type)
            self.rate_limiter.report_failure(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)

        return []

    def _parse_results(self, html: str, max_results: int, search_type: str) -> List[SearchResult]:
        results = []

        # Skip prefixes for non-repo paths
        skip_prefixes = {
            'search', 'login', 'signup', 'features', 'pricing', 'explore',
            'topics', 'collections', 'trending', 'events', 'sponsors',
            'settings', 'notifications', 'codespaces', 'marketplace',
            'pulls', 'issues', 'actions', 'projects', 'wiki', 'security',
            'pulse', 'graphs', 'about', 'customer-stories', 'enterprise',
            'orgs', 'apps', 'contact', 'education', 'stars',
        }

        # GitHub repo results — extract from href patterns
        if search_type in ("repositories", "repos"):
            # Find all repo-like links: /owner/repo
            all_links = re.findall(r'href="(/[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+)"', html)
            seen = set()
            for path in all_links:
                if len(results) >= max_results:
                    break
                parts = path.strip("/").split("/")
                if (len(parts) == 2
                    and parts[0] not in skip_prefixes
                    and path not in seen
                    and not path.startswith("/search")):
                    seen.add(path)
                    # Try to find the title/description near this link
                    title_pattern = re.escape(path)
                    title_match = re.search(
                        rf'href="{title_pattern}"[^>]*>\s*(.*?)\s*</a>',
                        html, re.DOTALL,
                    )
                    title = re.sub(r'<[^>]+>', '', title_match.group(1)).strip() if title_match else ""
                    if not title:
                        title = f"{parts[0]}/{parts[1]}"

                    results.append(SearchResult(
                        title=title,
                        url=f"https://github.com{path}",
                        snippet=f"GitHub repository by {parts[0]}",
                        source_engine=self.name,
                        position=len(results) + 1,
                        content_type="code",
                        metadata={"platform": "github", "type": "repository", "owner": parts[0], "repo": parts[1]},
                    ))

        # Code search results
        elif search_type == "code":
            code_links = re.findall(r'href="(/[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+/blob/[^"]+)"', html)
            seen = set()
            for path in code_links:
                if len(results) >= max_results:
                    break
                if path not in seen:
                    seen.add(path)
                    parts = path.strip("/").split("/")
                    file_name = parts[-1] if parts else path
                    repo = f"{parts[0]}/{parts[1]}" if len(parts) >= 2 else path
                    results.append(SearchResult(
                        title=f"{file_name} — {repo}",
                        url=f"https://github.com{path}",
                        snippet=f"Code file in {repo}",
                        source_engine=self.name,
                        position=len(results) + 1,
                        content_type="code",
                    ))

        # Issue search results
        elif search_type == "issues":
            issue_links = re.findall(r'href="(/[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+/issues/\d+)"', html)
            seen = set()
            for path in issue_links:
                if len(results) >= max_results:
                    break
                if path not in seen:
                    seen.add(path)
                    parts = path.strip("/").split("/")
                    repo = f"{parts[0]}/{parts[1]}" if len(parts) >= 2 else path
                    results.append(SearchResult(
                        title=f"Issue #{parts[-1]} — {repo}",
                        url=f"https://github.com{path}",
                        snippet=f"GitHub issue in {repo}",
                        source_engine=self.name,
                        position=len(results) + 1,
                        content_type="code",
                    ))

        # Fallback: any repo-like links
        if not results:
            all_links = re.findall(r'href="(/[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+)"', html)
            seen = set()
            for path in all_links:
                if len(results) >= max_results:
                    break
                parts = path.strip("/").split("/")
                if (len(parts) == 2
                    and parts[0] not in skip_prefixes
                    and path not in seen):
                    seen.add(path)
                    results.append(SearchResult(
                        title=f"{parts[0]}/{parts[1]}",
                        url=f"https://github.com{path}",
                        snippet="GitHub repository",
                        source_engine=self.name,
                        position=len(results) + 1,
                        content_type="code",
                    ))

        return results


class ArxivEngine:
    """
    ArXiv Search — preprint papers, direct access 📄🔬
    """

    API_URL = "http://export.arxiv.org/api/query"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "arxiv"

    def search(
        self,
        query: str,
        num_results: int = 10,
        category: Optional[str] = None,
        sort_by: str = "relevance",
    ) -> List[SearchResult]:
        """
        Search ArXiv.

        Args:
            query: Search query
            num_results: Number of results
            category: Category filter (cs.AI, cs.LG, physics.hep-th, etc.)
            sort_by: Sort method (relevance, lastUpdatedDate, submittedDate)
        """
        self.rate_limiter.wait(self.name)

        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        search_query = f"all:{query}"
        if category:
            search_query = f"cat:{category}+AND+all:{query}"

        params = {
            "search_query": search_query,
            "start": "0",
            "max_results": str(min(num_results, 100)),
            "sortBy": sort_by,
            "sortOrder": "descending",
        }

        try:
            response = requests.get(
                self.API_URL,
                params=params,
                headers=headers,
                timeout=20,
            )

            if response.status_code == 200:
                self.rate_limiter.report_success(self.name)
                return self._parse_atom(response.text, num_results)
            self.rate_limiter.report_failure(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)

        return []

    def _parse_atom(self, xml_text: str, max_results: int) -> List[SearchResult]:
        results = []

        try:
            # Handle namespaces
            ns = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
            root = ET.fromstring(xml_text)
            entries = root.findall("atom:entry", ns)

            for i, entry in enumerate(entries[:max_results]):
                title = entry.findtext("atom:title", "", ns).strip().replace("\n", " ")
                title = re.sub(r'\s+', ' ', title)

                summary = entry.findtext("atom:summary", "", ns).strip()
                summary = re.sub(r'\s+', ' ', summary)[:500]

                # Get URL
                url = ""
                for link in entry.findall("atom:link", ns):
                    if link.get("type") == "text/html":
                        url = link.get("href", "")
                        break
                if not url:
                    arxiv_id = entry.findtext("atom:id", "", ns).split("/abs/")[-1]
                    url = f"https://arxiv.org/abs/{arxiv_id}"

                # Authors
                authors = [a.findtext("atom:name", "", ns) for a in entry.findall("atom:author", ns)]
                author_str = ", ".join(authors[:3])
                if len(authors) > 3:
                    author_str += " et al."

                # Categories
                categories = [c.get("term", "") for c in entry.findall("atom:category", ns)]
                published = entry.findtext("atom:published", "", ns)[:10]

                results.append(SearchResult(
                    title=title,
                    url=url,
                    snippet=f"👤 {author_str} | 📅 {published} | 🏷️ {', '.join(categories[:3])}\n{summary[:300]}",
                    source_engine=self.name,
                    position=i + 1,
                    content_type="academic",
                    metadata={
                        "authors": authors,
                        "categories": categories,
                        "published": published,
                        "pdf_url": f"{url.replace('/abs/', '/pdf/')}.pdf",
                    },
                ))
        except ET.ParseError:
            pass

        return results


class PubMedEngine:
    """
    PubMed Search — biomedical literature 🏥🧬
    """

    SEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    FETCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
    SUMMARY_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "pubmed"

    def search(
        self,
        query: str,
        num_results: int = 10,
        sort: str = "relevance",
        date_range: Optional[str] = None,
    ) -> List[SearchResult]:
        self.rate_limiter.wait(self.name)

        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        params = {
            "db": "pubmed",
            "term": query,
            "retmax": str(min(num_results, 50)),
            "sort": sort,
            "retmode": "json",
        }

        if date_range:
            params["datetype"] = "pdat"
            params["mindate"], params["maxdate"] = date_range.split(",")

        try:
            response = requests.get(
                self.SEARCH_URL,
                params=params,
                headers=headers,
                timeout=15,
            )
            data = response.json()
            ids = data.get("esearchresult", {}).get("idlist", [])

            if not ids:
                self.rate_limiter.report_success(self.name)
                return []

            # Fetch summaries
            self.rate_limiter.wait(self.name)
            summary_resp = requests.get(
                self.SUMMARY_URL,
                params={"db": "pubmed", "id": ",".join(ids), "retmode": "json"},
                headers=headers,
                timeout=15,
            )
            summary_data = summary_resp.json()
            self.rate_limiter.report_success(self.name)

            results = []
            for i, pmid in enumerate(ids[:num_results]):
                article = summary_data.get("result", {}).get(pmid, {})
                if not article or not isinstance(article, dict):
                    continue

                title = article.get("title", "")
                title = re.sub(r'<[^>]+>', '', title)

                source = article.get("source", "")
                pub_date = article.get("pubdate", "")
                authors = [a.get("name", "") for a in article.get("authors", [])]
                author_str = ", ".join(authors[:3])
                if len(authors) > 3:
                    author_str += " et al."

                results.append(SearchResult(
                    title=title,
                    url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                    snippet=f"👤 {author_str} | 📅 {pub_date} | 📖 {source}",
                    source_engine=self.name,
                    position=i + 1,
                    content_type="academic",
                    metadata={
                        "pmid": pmid,
                        "authors": authors,
                        "journal": source,
                        "pub_date": pub_date,
                    },
                ))

            return results
        except Exception:
            self.rate_limiter.report_failure(self.name)
            return []


class YouTubeEngine:
    """
    YouTube Search — video search without API key 🎥
    Uses multiple approaches: Invidious + YouTube HTML + fallback
    """

    INSTANCES = [
        "https://vid.puffyan.us",
        "https://invidious.fdn.fr",
        "https://inv.nadeko.net",
        "https://invidious.nerdvpn.de",
        "https://iv.datura.network",
    ]
    YOUTUBE_SEARCH = "https://www.youtube.com/results"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "youtube"

    def search(
        self,
        query: str,
        num_results: int = 10,
        sort_by: str = "relevance",
        duration: Optional[str] = None,
    ) -> List[SearchResult]:
        # Try Invidious first
        results = self._search_invidious(query, num_results, sort_by, duration)
        if results:
            return results

        # Fallback: scrape YouTube directly
        return self._search_youtube_direct(query, num_results)

    def _search_invidious(self, query: str, num_results: int, sort_by: str, duration: Optional[str]) -> List[SearchResult]:
        self.rate_limiter.wait(self.name)
        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        params = {"q": query, "sort_by": sort_by}
        if duration:
            params["duration"] = duration

        for instance in self.INSTANCES:
            try:
                response = requests.get(
                    f"{instance}/api/v1/search",
                    params=params,
                    headers=headers,
                    timeout=8,
                )

                if response.status_code == 200:
                    data = response.json()
                    self.rate_limiter.report_success(self.name)

                    results = []
                    for i, item in enumerate(data[:num_results]):
                        if item.get("type") != "video":
                            continue

                        video_id = item.get("videoId", "")
                        title = item.get("title", "")
                        author = item.get("author", "")
                        description = item.get("description", "")[:300]
                        length = item.get("lengthSeconds", 0)
                        views = item.get("viewCount", 0)

                        minutes = length // 60
                        seconds = length % 60

                        results.append(SearchResult(
                            title=title,
                            url=f"https://www.youtube.com/watch?v={video_id}",
                            snippet=f"👤 {author} | ⏱️ {minutes}:{seconds:02d} | 👁️ {views:,} views",
                            source_engine=self.name,
                            position=i + 1,
                            content_type="video",
                            metadata={
                                "video_id": video_id,
                                "channel": author,
                                "duration_seconds": length,
                                "view_count": views,
                                "description": description,
                                "thumbnail": item.get("videoThumbnails", [{}])[0].get("url", "") if item.get("videoThumbnails") else "",
                            },
                        ))

                    if results:
                        return results
            except Exception:
                continue

        return []

    def _search_youtube_direct(self, query: str, num_results: int) -> List[SearchResult]:
        """Fallback: scrape YouTube search results HTML directly"""
        self.rate_limiter.wait(self.name)
        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())
        headers["Accept-Language"] = "en-US,en;q=0.9"

        try:
            response = requests.get(
                self.YOUTUBE_SEARCH,
                params={"search_query": query},
                headers=headers,
                timeout=15,
            )

            if response.status_code == 200:
                self.rate_limiter.report_success(self.name)
                return self._parse_youtube_html(response.text, num_results)
            self.rate_limiter.report_failure(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)

        return []

    def _parse_youtube_html(self, html: str, max_results: int) -> List[SearchResult]:
        """Parse YouTube search results page"""
        results = []

        # Try to extract from ytInitialData JSON
        json_match = re.search(r'var ytInitialData\s*=\s*(\{.+?\});\s*</script>', html)
        if not json_match:
            json_match = re.search(r'ytInitialData\s*=\s*(\{.+?\});\s*', html)

        if json_match:
            try:
                data = json.loads(json_match.group(1))
                contents = data.get("contents", {}).get("twoColumnSearchResultsRenderer", {}).get(
                    "primaryContents", {}).get("sectionListRenderer", {}).get("contents", [])

                for section in contents:
                    items = section.get("itemSectionRenderer", {}).get("contents", [])
                    for item in items:
                        if len(results) >= max_results:
                            break

                        video = item.get("videoRenderer", {})
                        if not video:
                            continue

                        video_id = video.get("videoId", "")
                        title_runs = video.get("title", {}).get("runs", [])
                        title = title_runs[0]["text"] if title_runs else ""

                        channel = video.get("ownerText", {}).get("runs", [{}])[0].get("text", "")
                        length = video.get("lengthText", {}).get("simpleText", "")
                        views = video.get("viewCountText", {}).get("simpleText", "")
                        snippet = video.get("detailedMetadataSnippets", [{}])[0].get(
                            "snippetText", {}).get("runs", [{}])[0].get("text", "") if video.get("detailedMetadataSnippets") else ""

                        if video_id and title:
                            results.append(SearchResult(
                                title=title,
                                url=f"https://www.youtube.com/watch?v={video_id}",
                                snippet=f"👤 {channel} | ⏱️ {length} | 👁️ {views}",
                                source_engine=self.name,
                                position=len(results) + 1,
                                content_type="video",
                                metadata={
                                    "video_id": video_id,
                                    "channel": channel,
                                    "duration": length,
                                    "views": views,
                                },
                            ))
            except (json.JSONDecodeError, KeyError):
                pass

        # Fallback: regex extraction
        if not results:
            video_ids = re.findall(r'"videoId":"([a-zA-Z0-9_-]{11})"', html)
            titles = re.findall(r'"title":\{"runs":\[\{"text":"([^"]+)"\}', html)

            seen = set()
            for i, vid in enumerate(video_ids):
                if vid in seen or len(results) >= max_results:
                    continue
                seen.add(vid)
                title = titles[i] if i < len(titles) else f"Video {vid}"
                results.append(SearchResult(
                    title=title,
                    url=f"https://www.youtube.com/watch?v={vid}",
                    snippet="🎥 YouTube Video",
                    source_engine=self.name,
                    position=len(results) + 1,
                    content_type="video",
                    metadata={"video_id": vid},
                ))

        return results


class ArchiveEngine:
    """
    Wayback Machine / Archive.org Search — internet time machine ⏰📚
    """

    CDX_API = "https://web.archive.org/cdx/search/cdx"
    AVAILABLE_API = "https://archive.org/wayback/available"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "archive"

    def search(
        self,
        query: str,
        num_results: int = 10,
    ) -> List[SearchResult]:
        """Search for archived snapshots matching a URL pattern"""
        self.rate_limiter.wait(self.name)

        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        params = {
            "url": f"*{query}*",
            "output": "json",
            "limit": str(num_results),
            "fl": "timestamp,original,statuscode,mimetype",
            "filter": "statuscode:200",
            "collapse": "urlkey",
        }

        try:
            response = requests.get(
                self.CDX_API,
                params=params,
                headers=headers,
                timeout=20,
            )

            if response.status_code == 200:
                data = response.json()
                self.rate_limiter.report_success(self.name)

                results = []
                if len(data) > 1:  # First row is headers
                    headers_row = data[0]
                    for i, row in enumerate(data[1:num_results + 1]):
                        timestamp = row[0]
                        original_url = row[1]
                        status = row[2]
                        mime = row[3]

                        archive_url = f"https://web.archive.org/web/{timestamp}/{original_url}"
                        date_str = f"{timestamp[:4]}-{timestamp[4:6]}-{timestamp[6:8]}"

                        results.append(SearchResult(
                            title=f"Archived: {original_url}",
                            url=archive_url,
                            snippet=f"📅 {date_str} | 🏷️ {mime} | Status: {status}",
                            source_engine=self.name,
                            position=i + 1,
                            content_type="archive",
                            metadata={
                                "original_url": original_url,
                                "timestamp": timestamp,
                                "archive_url": archive_url,
                                "mime_type": mime,
                            },
                        ))

                return results
            self.rate_limiter.report_failure(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)

        return []

    def get_snapshot(self, url: str, timestamp: Optional[str] = None) -> Optional[Dict]:
        """Get the closest archived snapshot of a URL"""
        self.rate_limiter.wait(self.name)

        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        params = {"url": url}
        if timestamp:
            params["timestamp"] = timestamp

        try:
            response = requests.get(
                self.AVAILABLE_API,
                params=params,
                headers=headers,
                timeout=15,
            )
            data = response.json()
            self.rate_limiter.report_success(self.name)
            return data
        except Exception:
            self.rate_limiter.report_failure(self.name)
            return None


class YahooEngine:
    """
    Yahoo Search — another web search engine 🔴
    """

    BASE_URL = "https://search.yahoo.com/search"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "yahoo"

    def search(
        self,
        query: str,
        num_results: int = 10,
        time_range: Optional[str] = None,
    ) -> List[SearchResult]:
        self.rate_limiter.wait(self.name)

        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        params = {
            "p": query,
            "n": str(min(num_results, 30)),
        }

        if time_range:
            time_map = {"d": "1d", "w": "1w", "m": "1m"}
            params["age"] = time_map.get(time_range, "")

        try:
            response = requests.get(
                self.BASE_URL,
                params=params,
                headers=headers,
                proxies=self.privacy.get_proxy_dict(),
                timeout=15,
            )

            if response.status_code == 200:
                self.rate_limiter.report_success(self.name)
                return self._parse_results(response.text, num_results)
            self.rate_limiter.report_failure(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)

        return []

    def _parse_results(self, html: str, max_results: int) -> List[SearchResult]:
        results = []

        blocks = re.findall(
            r'<div class="[^"]*algo[^"]*">(.*?)</div>\s*</div>\s*</div>',
            html, re.DOTALL,
        )

        for i, block in enumerate(blocks[:max_results]):
            link_match = re.search(r'<a[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>', block, re.DOTALL)
            if not link_match:
                continue

            url = link_match.group(1)
            title = re.sub(r'<[^>]+>', '', link_match.group(2)).strip()

            snippet_match = re.search(r'<div class="[^"]*compText[^"]*">(.*?)</div>', block, re.DOTALL)
            snippet = re.sub(r'<[^>]+>', '', snippet_match.group(1)).strip() if snippet_match else ""

            if "yahoo.com" not in url and "search.yahoo" not in url and title:
                results.append(SearchResult(
                    title=title,
                    url=url,
                    snippet=snippet,
                    source_engine=self.name,
                    position=i + 1,
                    content_type="web",
                ))

        return results
