"""
📐 Core data models for Lens
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class ContentType(Enum):
    """Detected content types for URLs"""
    ARTICLE = "article"
    PRODUCT = "product"
    FORUM = "forum"
    VIDEO = "video"
    IMAGE = "image"
    DOCUMENT = "document"
    ACADEMIC = "academic"
    SOCIAL = "social"
    HOMEPAGE = "homepage"
    UNKNOWN = "unknown"


class ResearchDepth(Enum):
    """Research depth levels"""
    SHALLOW = "shallow"
    MEDIUM = "medium"
    DEEP = "deep"


class SearchType(Enum):
    """Search content types"""
    WEB = "web"
    IMAGES = "images"
    NEWS = "news"
    VIDEOS = "videos"
    ACADEMIC = "academic"


@dataclass
class SearchResult:
    """A single search result"""
    title: str
    url: str
    snippet: str = ""
    source_engine: str = ""
    position: int = 0
    content_type: str = "web"
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "url": self.url,
            "snippet": self.snippet,
            "source_engine": self.source_engine,
            "position": self.position,
            "content_type": self.content_type,
            "metadata": self.metadata,
        }


@dataclass
class ExtractResult:
    """Extracted content from a URL"""
    url: str
    title: str = ""
    text: str = ""
    html: str = ""
    author: str = ""
    publish_date: str = ""
    language: str = ""
    images: List[str] = field(default_factory=list)
    links: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    content_type: str = "unknown"
    word_count: int = 0
    extraction_time: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "url": self.url,
            "title": self.title,
            "text": self.text,
            "author": self.author,
            "publish_date": self.publish_date,
            "language": self.language,
            "images": self.images,
            "links": self.links,
            "metadata": self.metadata,
            "content_type": self.content_type,
            "word_count": self.word_count,
            "extraction_time": self.extraction_time,
        }


@dataclass
class SourceInfo:
    """Information about a research source"""
    title: str
    url: str
    snippet: str = ""
    relevance_score: float = 0.0
    content_type: str = "unknown"
    word_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "url": self.url,
            "snippet": self.snippet,
            "relevance_score": self.relevance_score,
            "content_type": self.content_type,
            "word_count": self.word_count,
        }


@dataclass
class ResearchReport:
    """Full research report with synthesis"""
    query: str
    depth: str = "medium"
    summary: str = ""
    key_points: List[str] = field(default_factory=list)
    sources: List[SourceInfo] = field(default_factory=list)
    raw_contents: List[ExtractResult] = field(default_factory=list)
    search_results: List[SearchResult] = field(default_factory=list)
    total_searches: int = 0
    total_pages_read: int = 0
    research_time: float = 0.0
    timestamp: str = ""

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.utcnow().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "query": self.query,
            "depth": self.depth,
            "summary": self.summary,
            "key_points": self.key_points,
            "sources": [s.to_dict() for s in self.sources],
            "total_searches": self.total_searches,
            "total_pages_read": self.total_pages_read,
            "research_time": self.research_time,
            "timestamp": self.timestamp,
        }


@dataclass
class LinkStatus:
    """Status of a URL check"""
    url: str
    alive: bool = False
    status_code: int = 0
    redirect_url: str = ""
    response_time: float = 0.0
    content_type_header: str = ""
    error: str = ""
    checked_at: str = ""

    def __post_init__(self):
        if not self.checked_at:
            self.checked_at = datetime.utcnow().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "url": self.url,
            "alive": self.alive,
            "status_code": self.status_code,
            "redirect_url": self.redirect_url,
            "response_time": self.response_time,
            "content_type_header": self.content_type_header,
            "error": self.error,
            "checked_at": self.checked_at,
        }


@dataclass
class Metadata:
    """Extracted metadata from a URL"""
    url: str
    title: str = ""
    description: str = ""
    author: str = ""
    publish_date: str = ""
    language: str = ""
    keywords: List[str] = field(default_factory=list)
    og_title: str = ""
    og_description: str = ""
    og_image: str = ""
    og_type: str = ""
    twitter_card: str = ""
    twitter_title: str = ""
    twitter_description: str = ""
    twitter_image: str = ""
    favicon: str = ""
    content_type: str = "unknown"
    word_count: int = 0
    has_images: bool = False
    has_video: bool = False
    has_forms: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "url": self.url,
            "title": self.title,
            "description": self.description,
            "author": self.author,
            "publish_date": self.publish_date,
            "language": self.language,
            "keywords": self.keywords,
            "og": {
                "title": self.og_title,
                "description": self.og_description,
                "image": self.og_image,
                "type": self.og_type,
            },
            "twitter": {
                "card": self.twitter_card,
                "title": self.twitter_title,
                "description": self.twitter_description,
                "image": self.twitter_image,
            },
            "favicon": self.favicon,
            "content_type": self.content_type,
            "word_count": self.word_count,
            "has_images": self.has_images,
            "has_video": self.has_video,
            "has_forms": self.has_forms,
        }
