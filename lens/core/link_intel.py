"""
🔗 Link Intelligence — Check link status, detect content types
"""

import time
import re
from typing import List, Optional, Dict
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

from lens.core.models import LinkStatus, ContentType, Metadata
from lens.core.rate_limiter import RateLimiter
from lens.core.privacy import PrivacyGuard


# Patterns for content type detection
CONTENT_TYPE_PATTERNS = {
    ContentType.ARTICLE: [
        r"/blog/", r"/post/", r"/article/", r"/news/", r"/story/",
        r"/\d{4}/\d{2}/", r"/\d{4}/\d{2}/\d{2}/",
    ],
    ContentType.PRODUCT: [
        r"/product/", r"/item/", r"/dp/", r"/p/", r"/shop/",
        r"/buy/", r"/listing/", r"/offer/",
    ],
    ContentType.FORUM: [
        r"/forum/", r"/thread/", r"/discussion/", r"/topic/",
        r"/question/", r"/ask/", r"/r/", r"/comments/",
    ],
    ContentType.VIDEO: [
        r"youtube\.com/watch", r"youtu\.be/", r"vimeo\.com/",
        r"twitch\.tv/", r"/video/", r"/watch/",
    ],
    ContentType.IMAGE: [
        r"\.(jpg|jpeg|png|gif|webp|svg|bmp|ico)(\?|$)",
        r"/image/", r"/img/", r"/photo/", r"/gallery/",
    ],
    ContentType.DOCUMENT: [
        r"\.(pdf|doc|docx|xls|xlsx|ppt|pptx|csv|txt|md)(\?|$)",
        r"/document/", r"/download/", r"/file/",
    ],
    ContentType.ACADEMIC: [
        r"/paper/", r"/paper", r"/abstract/", r"/doi/",
        r"arxiv\.org/abs/", r"scholar\.google",
        r"researchgate\.net/", r"academia\.edu/",
    ],
    ContentType.SOCIAL: [
        r"twitter\.com/", r"x\.com/", r"facebook\.com/",
        r"linkedin\.com/", r"instagram\.com/", r"mastodon\.",
    ],
}


class LinkIntel:
    """
    Link intelligence engine.

    Features:
    - Batch link checking (alive/dead)
    - Content type detection
    - Metadata extraction
    - Concurrent checking for speed
    - Response time tracking
    """

    def __init__(
        self,
        rate_limiter: Optional[RateLimiter] = None,
        privacy: Optional[PrivacyGuard] = None,
        timeout: int = 15,
        max_workers: int = 10,
    ):
        self.rate_limiter = rate_limiter or RateLimiter(enabled=False)
        self.privacy = privacy or PrivacyGuard(enabled=False)
        self.timeout = timeout
        self.max_workers = max_workers

    def check_link(self, url: str) -> LinkStatus:
        """Check if a single link is alive"""
        start_time = time.time()

        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())
        proxies = self.privacy.get_proxy_dict()

        try:
            response = requests.head(
                url,
                headers=headers,
                proxies=proxies,
                timeout=self.timeout,
                allow_redirects=True,
            )

            elapsed = time.time() - start_time
            redirect_url = ""
            if response.url != url:
                redirect_url = response.url

            return LinkStatus(
                url=url,
                alive=response.status_code < 400,
                status_code=response.status_code,
                redirect_url=redirect_url,
                response_time=round(elapsed, 3),
                content_type_header=response.headers.get("Content-Type", ""),
            )
        except requests.exceptions.Timeout:
            return LinkStatus(url=url, alive=False, error="Timeout", response_time=round(time.time() - start_time, 3))
        except requests.exceptions.ConnectionError:
            return LinkStatus(url=url, alive=False, error="Connection error", response_time=round(time.time() - start_time, 3))
        except requests.exceptions.TooManyRedirects:
            return LinkStatus(url=url, alive=False, error="Too many redirects", response_time=round(time.time() - start_time, 3))
        except Exception as e:
            return LinkStatus(url=url, alive=False, error=str(e), response_time=round(time.time() - start_time, 3))

    def check_links(self, urls: List[str]) -> List[LinkStatus]:
        """Check multiple links concurrently"""
        results = []
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {executor.submit(self.check_link, url): url for url in urls}
            for future in as_completed(futures):
                results.append(future.result())

        # Sort by original order
        url_order = {url: i for i, url in enumerate(urls)}
        results.sort(key=lambda r: url_order.get(r.url, 0))
        return results

    def detect_content_type(self, url: str) -> ContentType:
        """Detect the content type of a URL based on patterns"""
        url_lower = url.lower()

        for content_type, patterns in CONTENT_TYPE_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, url_lower):
                    return content_type

        # Check domain-level detection
        domain = urlparse(url).netloc.lower()
        if any(d in domain for d in ["arxiv.org", "pubmed", "ieee.org", "acm.org", "springer.com"]):
            return ContentType.ACADEMIC
        if any(d in domain for d in ["youtube.com", "youtu.be", "vimeo.com", "twitch.tv"]):
            return ContentType.VIDEO
        if any(d in domain for d in ["twitter.com", "x.com", "facebook.com", "reddit.com"]):
            return ContentType.SOCIAL

        return ContentType.UNKNOWN

    def extract_metadata(self, url: str) -> Metadata:
        """Extract metadata from a URL"""
        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())
        proxies = self.privacy.get_proxy_dict()

        try:
            response = requests.get(
                url,
                headers=headers,
                proxies=proxies,
                timeout=self.timeout,
            )
            html = response.text

            metadata = Metadata(url=url, content_type=self.detect_content_type(url).value)

            # Extract title
            title_match = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
            if title_match:
                metadata.title = self._clean_text(title_match.group(1))

            # Extract meta description
            desc_match = re.search(r'<meta[^>]*name=["\']description["\'][^>]*content=["\'](.*?)["\']', html, re.IGNORECASE)
            if not desc_match:
                desc_match = re.search(r'<meta[^>]*content=["\'](.*?)["\'][^>]*name=["\']description["\']', html, re.IGNORECASE)
            if desc_match:
                metadata.description = self._clean_text(desc_match.group(1))

            # Extract author
            author_match = re.search(r'<meta[^>]*name=["\']author["\'][^>]*content=["\'](.*?)["\']', html, re.IGNORECASE)
            if not author_match:
                author_match = re.search(r'<meta[^>]*content=["\'](.*?)["\'][^>]*name=["\']author["\']', html, re.IGNORECASE)
            if author_match:
                metadata.author = self._clean_text(author_match.group(1))

            # Extract language
            lang_match = re.search(r'<html[^>]*lang=["\'](.*?)["\']', html, re.IGNORECASE)
            if lang_match:
                metadata.language = lang_match.group(1)

            # Extract keywords
            kw_match = re.search(r'<meta[^>]*name=["\']keywords["\'][^>]*content=["\'](.*?)["\']', html, re.IGNORECASE)
            if kw_match:
                metadata.keywords = [k.strip() for k in kw_match.group(1).split(",")]

            # Open Graph
            for og_prop, attr_name in [("og:title", "og_title"), ("og:description", "og_description"),
                                        ("og:image", "og_image"), ("og:type", "og_type")]:
                og_match = re.search(rf'<meta[^>]*property=["\']{{}}["\'][^>]*content=["\'](.*?)["\']'.format(re.escape(og_prop)), html, re.IGNORECASE)
                if og_match:
                    setattr(metadata, attr_name, self._clean_text(og_match.group(1)))

            # Twitter Card
            for tw_name, attr_name in [("twitter:card", "twitter_card"), ("twitter:title", "twitter_title"),
                                        ("twitter:description", "twitter_description"), ("twitter:image", "twitter_image")]:
                tw_match = re.search(rf'<meta[^>]*name=["\']{{}}["\'][^>]*content=["\'](.*?)["\']'.format(re.escape(tw_name)), html, re.IGNORECASE)
                if tw_match:
                    setattr(metadata, attr_name, self._clean_text(tw_match.group(1)))

            # Favicon
            favicon_match = re.search(r'<link[^>]*rel=["\'](?:shortcut )?icon["\'][^>]*href=["\'](.*?)["\']', html, re.IGNORECASE)
            if favicon_match:
                metadata.favicon = favicon_match.group(1)

            # Content indicators
            metadata.has_images = bool(re.search(r'<img\s', html, re.IGNORECASE))
            metadata.has_video = bool(re.search(r'<video|<iframe[^>]*youtube|<iframe[^>]*vimeo', html, re.IGNORECASE))
            metadata.has_forms = bool(re.search(r'<form\s', html, re.IGNORECASE))

            # Word count from visible text
            text_only = re.sub(r'<[^>]+>', ' ', html)
            text_only = re.sub(r'\s+', ' ', text_only).strip()
            metadata.word_count = len(text_only.split())

            return metadata

        except Exception as e:
            return Metadata(url=url, title=f"Error: {str(e)}")

    def _clean_text(self, text: str) -> str:
        """Clean extracted text"""
        text = re.sub(r'<[^>]+>', '', text)
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    def __repr__(self):
        return f"<LinkIntel timeout={self.timeout}>"
