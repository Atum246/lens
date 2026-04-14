"""
🔒 Privacy Module — Privacy-enhancing features
"""

import random
import re
from typing import Optional, Dict, Any
from urllib.parse import urlparse, urlencode


class PrivacyGuard:
    """
    Privacy-enhancing features for Lens.

    Features:
    - Query anonymization
    - URL sanitization
    - Referer stripping
    - Optional proxy support
    - Cookie rejection
    - DNT headers
    """

    def __init__(
        self,
        enabled: bool = True,
        strip_referer: bool = True,
        reject_cookies: bool = True,
        dnt: bool = True,
        proxy: Optional[str] = None,
        anonymize_queries: bool = False,
    ):
        self.enabled = enabled
        self.strip_referer = strip_referer
        self.reject_cookies = reject_cookies
        self.dnt = dnt
        self.proxy = proxy
        self.anonymize_queries = anonymize_queries

    def get_headers(self, user_agent: str = "") -> Dict[str, str]:
        """Get privacy-enhanced headers"""
        headers = {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        }

        if user_agent:
            headers["User-Agent"] = user_agent

        if self.strip_referer:
            # Send a generic referer or none at all
            headers["Referer"] = ""

        if self.dnt:
            headers["DNT"] = "1"

        if self.reject_cookies:
            headers["Cookie"] = ""

        return headers

    def get_proxy_dict(self) -> Optional[Dict[str, str]]:
        """Get proxy configuration for requests library"""
        if not self.proxy:
            return None
        return {
            "http": self.proxy,
            "https": self.proxy,
        }

    def sanitize_url(self, url: str) -> str:
        """Remove tracking parameters from URLs"""
        tracking_params = {
            "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
            "fbclid", "gclid", "gclsrc", "dclid", "msclkid",
            "mc_cid", "mc_eid",
            "ref", "referrer", "source",
            "_ga", "_gl", "yclid",
        }

        parsed = urlparse(url)
        if not parsed.query:
            return url

        # Parse query parameters
        params = parsed.query.split("&")
        clean_params = []
        for param in params:
            if "=" in param:
                key = param.split("=")[0].lower()
                if key not in tracking_params:
                    clean_params.append(param)
            else:
                clean_params.append(param)

        clean_query = "&".join(clean_params)
        clean_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
        if clean_query:
            clean_url += f"?{clean_query}"
        if parsed.fragment:
            clean_url += f"#{parsed.fragment}"

        return clean_url

    def anonymize_query(self, query: str) -> str:
        """Optionally anonymize a search query"""
        if not self.anonymize_queries:
            return query
        # Remove personal identifiers
        # Strip email patterns
        query = re.sub(r'\S+@\S+\.\S+', '[REDACTED]', query)
        # Strip phone numbers
        query = re.sub(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b', '[REDACTED]', query)
        # Strip IP addresses
        query = re.sub(r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', '[REDACTED]', query)
        return query

    def __repr__(self):
        return f"<PrivacyGuard enabled={self.enabled} proxy={'yes' if self.proxy else 'no'}>"
