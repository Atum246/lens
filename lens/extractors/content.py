"""
📄 Content Extractor — Clean text extraction from ANY webpage 🌐
The "Web God" core — strips ads, navbars, cookie banners, all the junk 🗑️
"""

import re
import time
import hashlib
from typing import Optional, List, Dict, Any
from urllib.parse import urlparse, urljoin

import requests
from bs4 import BeautifulSoup

from lens.core.models import ExtractResult, ContentType
from lens.core.rate_limiter import RateLimiter
from lens.core.privacy import PrivacyGuard
from lens.core.link_intel import LinkIntel


# 🗑️ Junk selectors to remove — ads, navbars, cookie banners, sidebars
JUNK_SELECTORS = [
    # Ad containers
    '[class*="ad-"]', '[class*="ads-"]', '[id*="ad-"]', '[id*="ads-"]',
    '[class*="advert"]', '[class*="banner"]', '[class*="sponsor"]',
    '[class*="promo"]', '[class*="marketing"]',
    # Cookie/consent banners
    '[class*="cookie"]', '[id*="cookie"]', '[class*="consent"]',
    '[class*="gdpr"]', '[class*="privacy-banner"]', '[class*="cc-"]',
    '[id*="consent"]', '[id*="gdpr"]',
    # Navigation and layout
    'nav', 'header', 'footer', '[class*="nav"]', '[class*="menu"]',
    '[class*="sidebar"]', '[class*="widget"]', '[class*="aside"]',
    '[class*="breadcrumb"]',
    # Social widgets
    '[class*="social"]', '[class*="share"]', '[class*="follow"]',
    '[class*="subscribe"]', '[class*="newsletter"]', '[class*="signup"]',
    # Popups and modals
    '[class*="popup"]', '[class*="modal"]', '[class*="overlay"]',
    '[class*="lightbox"]', '[class*="dialog"]',
    # Related/Recommended
    '[class*="related"]', '[class*="recommended"]', '[class*="trending"]',
    '[class*="popular"]', '[class*="more-stories"]',
    # Comments (usually not useful for extraction)
    '[class*="comment"]', '[id*="comment"]',
    # Scripts and styles
    'script', 'style', 'noscript', 'iframe',
]


class ContentExtractor:
    """
    Extract clean, readable content from any URL.

    Features:
    - Intelligent content detection (article body vs junk)
    - Ad/navbar/cookie banner removal
    - Metadata extraction (title, author, date, language)
    - Link and image collection
    - Content type detection
    - PDF support
    - Word count and reading time
    """

    def __init__(
        self,
        rate_limiter: Optional[RateLimiter] = None,
        privacy: Optional[PrivacyGuard] = None,
        link_intel: Optional[LinkIntel] = None,
        timeout: int = 30,
        max_content_length: int = 10_000_000,  # 10MB
    ):
        self.rate_limiter = rate_limiter or RateLimiter(enabled=False)
        self.privacy = privacy or PrivacyGuard(enabled=False)
        self.link_intel = link_intel or LinkIntel(rate_limiter=self.rate_limiter, privacy=self.privacy)
        self.timeout = timeout
        self.max_content_length = max_content_length

    def extract(self, url: str, include_html: bool = False, include_images: bool = True) -> ExtractResult:
        """
        Extract clean content from a URL.

        Args:
            url: URL to extract content from
            include_html: Include cleaned HTML in result
            include_images: Extract image URLs

        Returns:
            ExtractResult with clean text, metadata, images, links
        """
        start_time = time.time()

        # Check if it's a PDF
        if url.lower().endswith('.pdf') or '.pdf' in url.lower():
            return self._extract_pdf(url, start_time)

        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())
        proxies = self.privacy.get_proxy_dict()

        try:
            response = requests.get(
                url,
                headers=headers,
                proxies=proxies,
                timeout=self.timeout,
                stream=True,
                allow_redirects=True,
            )
            response.raise_for_status()

            # Check content type
            content_type_header = response.headers.get("Content-Type", "")
            if "application/pdf" in content_type_header:
                return self._extract_pdf(url, start_time)
            if "image/" in content_type_header:
                return ExtractResult(
                    url=url,
                    title="Image",
                    text=f"[Image: {url}]",
                    content_type="image",
                    extraction_time=round(time.time() - start_time, 3),
                )

            html = response.text[:self.max_content_length]
            self.rate_limiter.report_success("extractor")
        except Exception as e:
            self.rate_limiter.report_failure("extractor")
            return ExtractResult(
                url=url,
                title="Error",
                text=f"Failed to extract: {str(e)}",
                extraction_time=round(time.time() - start_time, 3),
            )

        return self._parse_html(url, html, start_time, include_html, include_images)

    def _parse_html(
        self,
        url: str,
        html: str,
        start_time: float,
        include_html: bool = False,
        include_images: bool = True,
    ) -> ExtractResult:
        """Parse HTML and extract clean content"""
        soup = BeautifulSoup(html, "html.parser")

        # Remove junk elements
        for selector in JUNK_SELECTORS:
            for element in soup.select(selector):
                element.decompose()

        # Remove empty elements
        for element in soup.find_all():
            if len(element.get_text(strip=True)) == 0 and element.name not in ['img', 'br', 'hr']:
                element.decompose()

        # Extract title
        title = ""
        og_title = soup.find("meta", property="og:title")
        if og_title and og_title.get("content"):
            title = og_title["content"]
        elif soup.title and soup.title.string:
            title = soup.title.string.strip()
        else:
            h1 = soup.find("h1")
            if h1:
                title = h1.get_text(strip=True)

        # Extract author
        author = ""
        author_meta = soup.find("meta", attrs={"name": "author"})
        if author_meta:
            author = author_meta.get("content", "")
        if not author:
            author_og = soup.find("meta", property="article:author")
            if author_og:
                author = author_og.get("content", "")
        if not author:
            # Try common author patterns
            for selector in ['[class*="author"]', '[rel="author"]', '[itemprop="author"]']:
                el = soup.select_one(selector)
                if el:
                    author = el.get_text(strip=True)
                    break

        # Extract publish date
        pub_date = ""
        date_meta = soup.find("meta", property="article:published_time")
        if date_meta:
            pub_date = date_meta.get("content", "")
        if not pub_date:
            date_meta = soup.find("meta", attrs={"name": "date"})
            if date_meta:
                pub_date = date_meta.get("content", "")
        if not pub_date:
            time_el = soup.find("time", datetime=True)
            if time_el:
                pub_date = time_el.get("datetime", "")

        # Extract language
        language = ""
        html_tag = soup.find("html")
        if html_tag:
            language = html_tag.get("lang", "")

        # Extract the main content — try multiple strategies
        text = self._extract_main_content(soup)

        # Extract images
        images = []
        if include_images:
            for img in soup.find_all("img", src=True):
                src = img["src"]
                if src and not src.startswith("data:"):
                    # Convert relative URLs
                    if src.startswith("//"):
                        src = "https:" + src
                    elif src.startswith("/"):
                        src = urljoin(url, src)
                    images.append(src)

            # Also check og:image
            og_image = soup.find("meta", property="og:image")
            if og_image and og_image.get("content"):
                images.insert(0, og_image["content"])

        # Extract links
        links = []
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if href.startswith("http"):
                links.append(href)
            elif href.startswith("/"):
                links.append(urljoin(url, href))

        # Deduplicate
        images = list(dict.fromkeys(images))[:50]
        links = list(dict.fromkeys(links))[:100]

        # Detect content type
        content_type = self.link_intel.detect_content_type(url).value

        # Count words
        word_count = len(text.split())

        # Clean HTML if requested
        clean_html = ""
        if include_html:
            clean_html = str(soup)

        return ExtractResult(
            url=url,
            title=title,
            text=text,
            html=clean_html,
            author=author,
            publish_date=pub_date,
            language=language,
            images=images,
            links=links,
            metadata={
                "content_type_header": "",
                "final_url": url,
            },
            content_type=content_type,
            word_count=word_count,
            extraction_time=round(time.time() - start_time, 3),
        )

    def _extract_main_content(self, soup: BeautifulSoup) -> str:
        """
        Extract the main content from a page using multiple strategies.

        Strategy 1: Look for <article> tag
        Strategy 2: Look for common content containers
        Strategy 3: Largest text block heuristic
        Strategy 4: Fallback to body text
        """

        # Strategy 1: <article> tag
        article = soup.find("article")
        if article:
            text = article.get_text(separator="\n", strip=True)
            if len(text) > 200:
                return self._clean_extracted_text(text)

        # Strategy 2: Common content containers
        content_selectors = [
            '[class*="article-body"]', '[class*="article-content"]',
            '[class*="post-content"]', '[class*="entry-content"]',
            '[class*="story-body"]', '[class*="content-body"]',
            '[class*="main-content"]', '[id*="content"]',
            '[class*="post-body"]', '[itemprop="articleBody"]',
            'main', '[role="main"]',
        ]

        for selector in content_selectors:
            container = soup.select_one(selector)
            if container:
                text = container.get_text(separator="\n", strip=True)
                if len(text) > 200:
                    return self._clean_extracted_text(text)

        # Strategy 3: Largest text block
        best_text = ""
        for tag in soup.find_all(["div", "section", "main"]):
            text = tag.get_text(separator="\n", strip=True)
            if len(text) > len(best_text) and len(text) > 200:
                # Skip if it's likely navigation or footer
                tag_class = " ".join(tag.get("class", []))
                tag_id = tag.get("id", "")
                combined = f"{tag_class} {tag_id}".lower()
                if not any(skip in combined for skip in ["nav", "footer", "header", "sidebar", "menu"]):
                    best_text = text

        if best_text:
            return self._clean_extracted_text(best_text)

        # Strategy 4: Fallback — get all paragraphs
        paragraphs = soup.find_all("p")
        text = "\n".join(p.get_text(strip=True) for p in paragraphs if len(p.get_text(strip=True)) > 30)

        if text:
            return self._clean_extracted_text(text)

        # Last resort
        body = soup.find("body")
        if body:
            return self._clean_extracted_text(body.get_text(separator="\n", strip=True))

        return ""

    def _clean_extracted_text(self, text: str) -> str:
        """Clean extracted text"""
        # Remove excessive whitespace
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r' {2,}', ' ', text)
        # Remove common artifacts
        text = re.sub(r'\[Advertisement\]', '', text)
        text = re.sub(r'\[Sponsored\]', '', text)
        text = re.sub(r'Subscribe to our newsletter', '', text, flags=re.IGNORECASE)
        text = re.sub(r'Sign up for our daily newsletter', '', text, flags=re.IGNORECASE)
        text = re.sub(r'Follow us on (Twitter|Facebook|Instagram)', '', text, flags=re.IGNORECASE)
        return text.strip()

    def _extract_pdf(self, url: str, start_time: float) -> ExtractResult:
        """Extract text from a PDF"""
        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())
        proxies = self.privacy.get_proxy_dict()

        try:
            response = requests.get(
                url,
                headers=headers,
                proxies=proxies,
                timeout=self.timeout,
            )
            response.raise_for_status()

            # Try PyPDF2/pdfplumber if available
            try:
                import io
                from PyPDF2 import PdfReader

                pdf_file = io.BytesIO(response.content)
                reader = PdfReader(pdf_file)

                text_parts = []
                for page in reader.pages[:100]:  # Max 100 pages
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)

                text = "\n\n".join(text_parts)
                title = reader.metadata.title if reader.metadata else ""
                author = reader.metadata.author if reader.metadata else ""

                return ExtractResult(
                    url=url,
                    title=title or "PDF Document",
                    text=text,
                    author=author,
                    content_type="document",
                    word_count=len(text.split()),
                    extraction_time=round(time.time() - start_time, 3),
                    metadata={
                        "pages": len(reader.pages),
                        "format": "pdf",
                    },
                )
            except ImportError:
                # Fallback — return basic info
                return ExtractResult(
                    url=url,
                    title="PDF Document",
                    text="[PDF content — install PyPDF2 or pdfplumber for full extraction]",
                    content_type="document",
                    extraction_time=round(time.time() - start_time, 3),
                    metadata={
                        "format": "pdf",
                        "size_bytes": len(response.content),
                        "note": "Install PyPDF2 for full PDF extraction: pip install PyPDF2",
                    },
                )
        except Exception as e:
            return ExtractResult(
                url=url,
                title="Error",
                text=f"Failed to extract PDF: {str(e)}",
                extraction_time=round(time.time() - start_time, 3),
            )

    def extract_multiple(self, urls: List[str], max_workers: int = 5) -> List[ExtractResult]:
        """Extract content from multiple URLs concurrently"""
        from concurrent.futures import ThreadPoolExecutor, as_completed

        results = []
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(self.extract, url): url for url in urls}
            for future in as_completed(futures):
                results.append(future.result())

        # Sort by original URL order
        url_order = {url: i for i, url in enumerate(urls)}
        results.sort(key=lambda r: url_order.get(r.url, 0))
        return results

    def __repr__(self):
        return f"<ContentExtractor timeout={self.timeout}>"
