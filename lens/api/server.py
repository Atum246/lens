"""
🌐 REST API — FastAPI server for Lens
Full Swagger docs at /docs 📖
"""

import json
import time
import os
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from lens.core.engine import Lens


# ══════════════════════════════════════════
# 📦 Pydantic Models
# ══════════════════════════════════════════

class SearchRequest(BaseModel):
    query: str = Field(..., description="🔍 Search query", examples=["quantum computing 2026"])
    num_results: int = Field(10, ge=1, le=50, description="Number of results")
    engine: Optional[str] = Field(None, description="Search engine (duckduckgo, wikipedia, hackernews, reddit, stackoverflow, academic, google_news)")
    search_type: str = Field("web", description="Search type (web, images, news, videos, academic)")
    time_range: Optional[str] = Field(None, description="Time filter (d=day, w=week, m=month, y=year)")
    use_cache: bool = Field(True, description="Use cached results")

    class Config:
        json_schema_extra = {
            "example": {
                "query": "quantum computing latest developments",
                "num_results": 10,
                "engine": None,
                "search_type": "web",
            }
        }


class ExtractRequest(BaseModel):
    url: str = Field(..., description="📄 URL to extract content from", examples=["https://example.com/article"])
    include_html: bool = Field(False, description="Include cleaned HTML")
    include_images: bool = Field(True, description="Extract image URLs")
    use_cache: bool = Field(True, description="Use cached results")


class ResearchRequest(BaseModel):
    query: str = Field(..., description="🧠 Research query", examples=["What is the current state of AGI?"])
    depth: str = Field("medium", description="Research depth (shallow, medium, deep)")
    max_sources: Optional[int] = Field(None, ge=1, le=50, description="Max sources to read")
    include_academic: bool = Field(False, description="Include academic paper search")
    summarize: bool = Field(True, description="Generate summary")
    time_range: Optional[str] = Field(None, description="Time filter")


class CheckLinksRequest(BaseModel):
    urls: List[str] = Field(..., description="🔗 List of URLs to check")


class SummarizeRequest(BaseModel):
    text: str = Field(..., description="📝 Text to summarize")
    length: str = Field("standard", description="Summary length (brief, standard, detailed)")
    max_sentences: Optional[int] = Field(None, description="Max sentences")
    max_words: Optional[int] = Field(None, description="Max words")


class MetadataRequest(BaseModel):
    url: str = Field(..., description="🏷️ URL to extract metadata from")


# ══════════════════════════════════════════
# 🚀 App Factory
# ══════════════════════════════════════════

def create_app(
    cache_enabled: bool = True,
    cache_ttl: int = 3600,
    rate_limit: bool = True,
    privacy_mode: bool = True,
    timeout: int = 30,
    proxy: Optional[str] = None,
) -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns:
        Configured FastAPI app with all endpoints
    """

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Startup
        app.state.lens = Lens(
            cache_enabled=cache_enabled,
            cache_ttl=cache_ttl,
            rate_limit=rate_limit,
            privacy_mode=privacy_mode,
            timeout=timeout,
            proxy=proxy,
        )
        yield
        # Shutdown
        pass

    app = FastAPI(
        title="🔭 Lens — The Web God for AI Agents",
        description="""
## Universal Web Search & Research Engine 🌐

**Lens** gives any AI agent the ability to search the web, extract content, and conduct deep research — **completely free, no API keys required** 🆓

### 🔑 Key Features

- 🔍 **Multi-Engine Search** — DuckDuckGo, Wikipedia, Hacker News, Reddit, StackOverflow, Academic Papers
- 📄 **Content Extraction** — Clean text from any URL, stripped of ads and junk
- 🧠 **Deep Research** — Multi-step research with synthesis and source tracking
- 📝 **Summarization** — Extractive summarization without any AI model
- 🔗 **Link Intelligence** — Check link status, extract metadata
- 💾 **Smart Cache** — SQLite-backed caching with TTL
- 🔒 **Privacy First** — No tracking, self-hostable, proxy support

### 📦 Integration

Works with every AI agent framework via REST API, MCP, CLI, Python SDK, or Node.js SDK.

```python
from lens import Lens
lens = Lens()
results = lens.search("your query here")
```
        """,
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ═══════════════════════════════════════
    # 🔍 SEARCH ENDPOINTS
    # ═══════════════════════════════════════

    @app.get("/api/v1/search", tags=["🔍 Search"], summary="Search the web (GET)")
    async def search_get(
        q: str = Query(..., description="Search query"),
        n: int = Query(10, ge=1, le=50, description="Number of results"),
        engine: Optional[str] = Query(None, description="Search engine"),
        type: str = Query("web", description="Search type"),
        time_range: Optional[str] = Query(None, description="Time filter"),
        cache: bool = Query(True, description="Use cache"),
    ):
        """🔍 Search the web using multiple engines. No API key needed!"""
        lens: Lens = app.state.lens
        results = lens.search(
            query=q,
            num_results=n,
            engine=engine,
            search_type=type,
            time_range=time_range,
            use_cache=cache,
        )
        return {
            "query": q,
            "total_results": len(results),
            "results": [r.to_dict() for r in results],
        }

    @app.post("/api/v1/search", tags=["🔍 Search"], summary="Search the web (POST)")
    async def search_post(req: SearchRequest):
        """🔍 Search the web using POST with full options"""
        lens: Lens = app.state.lens
        results = lens.search(
            query=req.query,
            num_results=req.num_results,
            engine=req.engine,
            search_type=req.search_type,
            time_range=req.time_range,
            use_cache=req.use_cache,
        )
        return {
            "query": req.query,
            "total_results": len(results),
            "results": [r.to_dict() for r in results],
        }

    # ═══════════════════════════════════════
    # 📄 EXTRACT ENDPOINTS
    # ═══════════════════════════════════════

    @app.get("/api/v1/extract", tags=["📄 Extract"], summary="Extract content from URL (GET)")
    async def extract_get(
        url: str = Query(..., description="URL to extract"),
        html: bool = Query(False, description="Include HTML"),
        images: bool = Query(True, description="Include images"),
        cache: bool = Query(True, description="Use cache"),
    ):
        """📄 Extract clean, readable content from any URL. Strips ads, navbars, cookie banners."""
        lens: Lens = app.state.lens
        result = lens.extract(url=url, include_html=html, include_images=images, use_cache=cache)
        return result.to_dict()

    @app.post("/api/v1/extract", tags=["📄 Extract"], summary="Extract content from URL (POST)")
    async def extract_post(req: ExtractRequest):
        """📄 Extract content using POST with full options"""
        lens: Lens = app.state.lens
        result = lens.extract(
            url=req.url,
            include_html=req.include_html,
            include_images=req.include_images,
            use_cache=req.use_cache,
        )
        return result.to_dict()

    @app.post("/api/v1/extract/batch", tags=["📄 Extract"], summary="Extract content from multiple URLs")
    async def extract_batch(urls: List[str], html: bool = False):
        """📄 Extract content from multiple URLs concurrently"""
        lens: Lens = app.state.lens
        results = lens.extract_multiple(urls, include_html=html)
        return {
            "total": len(results),
            "results": [r.to_dict() for r in results],
        }

    # ═══════════════════════════════════════
    # 🧠 RESEARCH ENDPOINTS
    # ═══════════════════════════════════════

    @app.post("/api/v1/research", tags=["🧠 Research"], summary="Deep research on a topic")
    async def research_post(req: ResearchRequest):
        """🧠 Conduct multi-step deep research with synthesis. Searches multiple engines, extracts content, and generates a report."""
        lens: Lens = app.state.lens
        report = lens.research(
            query=req.query,
            depth=req.depth,
            max_sources=req.max_sources,
            include_academic=req.include_academic,
            summarize=req.summarize,
            time_range=req.time_range,
        )
        return report.to_dict()

    @app.get("/api/v1/research", tags=["🧠 Research"], summary="Deep research (GET shortcut)")
    async def research_get(
        q: str = Query(..., description="Research query"),
        depth: str = Query("medium", description="Research depth"),
        academic: bool = Query(False, description="Include academic"),
    ):
        """🧠 Quick research via GET"""
        lens: Lens = app.state.lens
        report = lens.research(query=q, depth=depth, include_academic=academic)
        return report.to_dict()

    # ═══════════════════════════════════════
    # 🔗 LINK INTELLIGENCE ENDPOINTS
    # ═══════════════════════════════════════

    @app.get("/api/v1/check", tags=["🔗 Links"], summary="Check if a URL is alive")
    async def check_get(url: str = Query(..., description="URL to check")):
        """🔗 Check if a single URL is alive and responsive"""
        lens: Lens = app.state.lens
        status = lens.check_link(url)
        return status.to_dict()

    @app.post("/api/v1/check", tags=["🔗 Links"], summary="Check multiple URLs")
    async def check_post(req: CheckLinksRequest):
        """🔗 Check multiple URLs concurrently — alive or dead?"""
        lens: Lens = app.state.lens
        statuses = lens.check_links(req.urls)
        return {
            "total": len(statuses),
            "alive": sum(1 for s in statuses if s.alive),
            "dead": sum(1 for s in statuses if not s.alive),
            "results": [s.to_dict() for s in statuses],
        }

    @app.get("/api/v1/metadata", tags=["🏷️ Metadata"], summary="Extract metadata from URL (GET)")
    async def metadata_get(url: str = Query(..., description="URL to analyze")):
        """🏷️ Extract metadata: title, description, OG tags, Twitter cards, favicon, and more"""
        lens: Lens = app.state.lens
        meta = lens.metadata(url)
        return meta.to_dict()

    @app.post("/api/v1/metadata", tags=["🏷️ Metadata"], summary="Extract metadata from URL (POST)")
    async def metadata_post(req: MetadataRequest):
        """🏷️ Extract metadata using POST"""
        lens: Lens = app.state.lens
        meta = lens.metadata(req.url)
        return meta.to_dict()

    # ═══════════════════════════════════════
    # 📝 SUMMARIZE ENDPOINTS
    # ═══════════════════════════════════════

    @app.post("/api/v1/summarize", tags=["📝 Summarize"], summary="Summarize text")
    async def summarize_post(req: SummarizeRequest):
        """📝 Extractive text summarization — no AI model needed! Get key points from any text."""
        lens: Lens = app.state.lens
        result = lens.summarize(
            text=req.text,
            length=req.length,
            max_sentences=req.max_sentences,
            max_words=req.max_words,
        )
        return result.to_dict()

    # ═══════════════════════════════════════
    # 💾 CACHE ENDPOINTS
    # ═══════════════════════════════════════

    @app.get("/api/v1/cache/stats", tags=["💾 Cache"], summary="Get cache statistics")
    async def cache_stats():
        """💾 View cache stats — entries, size, categories"""
        lens: Lens = app.state.lens
        return lens.cache_stats()

    @app.delete("/api/v1/cache", tags=["💾 Cache"], summary="Clear cache")
    async def cache_clear(category: Optional[str] = Query(None, description="Category to clear")):
        """💾 Clear cache entries. Optionally clear by category."""
        lens: Lens = app.state.lens
        lens.cache_clear(category)
        return {"status": "ok", "message": f"Cache cleared{f' (category: {category})' if category else ''}"}

    @app.post("/api/v1/cache/cleanup", tags=["💾 Cache"], summary="Clean up expired entries")
    async def cache_cleanup():
        """💾 Remove expired cache entries"""
        lens: Lens = app.state.lens
        deleted = lens.cache_cleanup()
        return {"status": "ok", "expired_removed": deleted}

    # ═══════════════════════════════════════
    # 🔧 SYSTEM ENDPOINTS
    # ═══════════════════════════════════════

    @app.get("/", tags=["🔧 System"], summary="API root")
    async def root():
        """🔭 Welcome to Lens — The Web God for AI Agents"""
        return {
            "name": "🔭 Lens",
            "version": "1.0.0",
            "description": "The Web God for AI Agents",
            "tagline": "Give every AI agent eyes on the web 🌐",
            "docs": "/docs",
            "endpoints": {
                "search": "/api/v1/search",
                "extract": "/api/v1/extract",
                "research": "/api/v1/research",
                "check": "/api/v1/check",
                "metadata": "/api/v1/metadata",
                "summarize": "/api/v1/summarize",
                "cache": "/api/v1/cache/stats",
            },
            "features": [
                "🔍 Multi-Engine Search (no API keys!)",
                "📄 Content Extraction from ANY URL",
                "🧠 Deep Research with Synthesis",
                "📝 Extractive Summarization",
                "🔗 Link Intelligence",
                "🏷️ Metadata Extraction",
                "💾 Smart Caching",
                "📊 Rate Limiting",
                "🔒 Privacy First",
            ],
        }

    @app.get("/api/v1/health", tags=["🔧 System"], summary="Health check")
    async def health():
        """🔧 Health check endpoint"""
        return {"status": "healthy", "timestamp": time.time()}

    @app.get("/api/v1/engines", tags=["🔧 System"], summary="List available engines")
    async def engines():
        """🔧 List all available search engines"""
        lens: Lens = app.state.lens
        return {
            "engines": list(lens.engines.keys()),
            "total": len(lens.engines),
        }

    return app


# Default app instance
app = create_app()
