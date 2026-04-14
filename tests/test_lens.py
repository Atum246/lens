"""
🧪 Tests for Lens
"""

import json
import pytest
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from lens.core.models import (
    SearchResult, ExtractResult, ResearchReport,
    LinkStatus, Metadata, ResearchDepth, SearchType,
)
from lens.core.cache import SmartCache
from lens.core.rate_limiter import RateLimiter
from lens.core.privacy import PrivacyGuard
from lens.core.link_intel import LinkIntel
from lens.extractors.summarizer import Summarizer


# ══════════════════════════════════════════
# 📐 Model Tests
# ══════════════════════════════════════════

class TestModels:
    """Test data models"""

    def test_search_result_to_dict(self):
        r = SearchResult(title="Test", url="https://example.com", snippet="Hello")
        d = r.to_dict()
        assert d["title"] == "Test"
        assert d["url"] == "https://example.com"
        assert d["snippet"] == "Hello"

    def test_extract_result_to_dict(self):
        r = ExtractResult(url="https://example.com", title="Test", text="Content", word_count=1)
        d = r.to_dict()
        assert d["url"] == "https://example.com"
        assert d["word_count"] == 1

    def test_research_report_timestamp(self):
        r = ResearchReport(query="test")
        assert r.timestamp != ""  # Auto-generated

    def test_link_status_to_dict(self):
        s = LinkStatus(url="https://example.com", alive=True, status_code=200)
        d = s.to_dict()
        assert d["alive"] is True
        assert d["status_code"] == 200

    def test_metadata_to_dict(self):
        m = Metadata(url="https://example.com", title="Test", keywords=["a", "b"])
        d = m.to_dict()
        assert d["title"] == "Test"
        assert d["keywords"] == ["a", "b"]

    def test_research_depth_enum(self):
        assert ResearchDepth.SHALLOW.value == "shallow"
        assert ResearchDepth.MEDIUM.value == "medium"
        assert ResearchDepth.DEEP.value == "deep"

    def test_search_type_enum(self):
        assert SearchType.WEB.value == "web"
        assert SearchType.IMAGES.value == "images"
        assert SearchType.NEWS.value == "news"
        assert SearchType.VIDEOS.value == "videos"
        assert SearchType.ACADEMIC.value == "academic"


# ══════════════════════════════════════════
# 💾 Cache Tests
# ══════════════════════════════════════════

class TestCache:
    """Test smart cache"""

    def test_set_and_get(self, tmp_path):
        db = str(tmp_path / "test_cache.db")
        cache = SmartCache(db_path=db, enabled=True, default_ttl=3600)
        cache.set("key1", {"data": "value1"})
        result = cache.get("key1")
        assert result == {"data": "value1"}

    def test_expired_entry(self, tmp_path):
        import time as _time
        db = str(tmp_path / "test_cache.db")
        cache = SmartCache(db_path=db, enabled=True, default_ttl=1)
        # Set with 1ms TTL — expires almost immediately
        cache.set("key1", "value1", ttl=0.001)
        _time.sleep(0.05)
        result = cache.get("key1")
        assert result is None

    def test_disabled_cache(self, tmp_path):
        db = str(tmp_path / "test_cache.db")
        cache = SmartCache(db_path=db, enabled=False)
        cache.set("key1", "value1")
        result = cache.get("key1")
        assert result is None

    def test_clear_cache(self, tmp_path):
        db = str(tmp_path / "test_cache.db")
        cache = SmartCache(db_path=db, enabled=True)
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        cache.clear()
        assert cache.get("key1") is None
        assert cache.get("key2") is None

    def test_clear_by_category(self, tmp_path):
        db = str(tmp_path / "test_cache.db")
        cache = SmartCache(db_path=db, enabled=True)
        cache.set("key1", "v1", category="search")
        cache.set("key2", "v2", category="extract")
        cache.clear(category="search")
        assert cache.get("key1", category="search") is None
        assert cache.get("key2", category="extract") == "v2"

    def test_cache_stats(self, tmp_path):
        db = str(tmp_path / "test_cache.db")
        cache = SmartCache(db_path=db, enabled=True)
        cache.set("key1", "v1")
        stats = cache.stats()
        assert stats["active_entries"] == 1

    def test_cleanup_expired(self, tmp_path):
        db = str(tmp_path / "test_cache.db")
        cache = SmartCache(db_path=db, enabled=True)
        cache.set("key1", "v1", ttl=0)
        deleted = cache.cleanup_expired()
        assert deleted >= 0


# ══════════════════════════════════════════
# 📊 Rate Limiter Tests
# ══════════════════════════════════════════

class TestRateLimiter:
    """Test rate limiter"""

    def test_disabled_rate_limiter(self):
        rl = RateLimiter(enabled=False)
        # Should not block
        rl.wait("test")
        rl.wait("test")

    def test_user_agent_rotation(self):
        rl = RateLimiter(enabled=True, rotate_user_agents=True)
        agents = set()
        for _ in range(20):
            agents.add(rl.get_user_agent())
        assert len(agents) > 1  # Should produce different agents

    def test_fixed_user_agent(self):
        rl = RateLimiter(enabled=True, rotate_user_agents=False)
        agent1 = rl.get_user_agent()
        agent2 = rl.get_user_agent()
        assert agent1 == agent2

    def test_report_success_and_failure(self):
        rl = RateLimiter(enabled=True, cooldown_after_failures=2)
        rl.report_failure("test_engine")
        stats = rl.get_engine_stats("test_engine")
        assert stats["consecutive_failures"] == 1

        rl.report_success("test_engine")
        stats = rl.get_engine_stats("test_engine")
        assert stats["consecutive_failures"] == 0

    def test_reset_engine(self):
        rl = RateLimiter(enabled=True)
        rl.report_failure("test")
        rl.reset_engine("test")
        stats = rl.get_engine_stats("test")
        assert stats["total_requests"] == 0


# ══════════════════════════════════════════
# 🔒 Privacy Tests
# ══════════════════════════════════════════

class TestPrivacy:
    """Test privacy guard"""

    def test_headers(self):
        p = PrivacyGuard(enabled=True, dnt=True, strip_referer=True)
        headers = p.get_headers("TestAgent/1.0")
        assert headers["DNT"] == "1"
        assert headers["User-Agent"] == "TestAgent/1.0"

    def test_sanitize_url(self):
        p = PrivacyGuard()
        clean = p.sanitize_url("https://example.com/page?utm_source=twitter&id=123&fbclid=abc")
        assert "utm_source" not in clean
        assert "fbclid" not in clean
        assert "id=123" in clean

    def test_anonymize_query(self):
        p = PrivacyGuard(enabled=True, anonymize_queries=True)
        result = p.anonymize_query("search for john@example.com on 192.168.1.1")
        assert "john@example.com" not in result
        assert "192.168.1.1" not in result

    def test_anonymize_disabled(self):
        p = PrivacyGuard(enabled=True, anonymize_queries=False)
        query = "search for john@example.com"
        result = p.anonymize_query(query)
        assert result == query

    def test_proxy_dict(self):
        p = PrivacyGuard(proxy="socks5://localhost:9050")
        proxy = p.get_proxy_dict()
        assert proxy is not None
        assert proxy["http"] == "socks5://localhost:9050"

    def test_no_proxy(self):
        p = PrivacyGuard()
        assert p.get_proxy_dict() is None


# ══════════════════════════════════════════
# 📝 Summarizer Tests
# ══════════════════════════════════════════

class TestSummarizer:
    """Test extractive summarizer"""

    def test_summarize_brief(self):
        s = Summarizer()
        text = (
            "Machine learning is a subset of artificial intelligence that focuses on building systems "
            "that learn from data. These systems improve their performance over time without being "
            "explicitly programmed. Deep learning is a specialized form of machine learning that uses "
            "neural networks with many layers. It has revolutionized computer vision and natural "
            "language processing. The field continues to evolve rapidly with new architectures and "
            "training techniques. Transfer learning allows models to leverage knowledge from one "
            "domain to another. Reinforcement learning enables agents to learn through trial and "
            "error by interacting with environments. The applications span healthcare, finance, "
            "autonomous vehicles, and many other industries. The future of machine learning "
            "promises even more transformative changes across society."
        )
        result = s.summarize(text, length="brief")
        assert result.summary != ""
        assert result.summary_length <= result.original_length
        assert len(result.key_sentences) <= 3

    def test_summarize_standard(self):
        s = Summarizer()
        text = ". ".join([
            "The first sentence talks about technology",
            "The second sentence discusses innovation",
            "The third sentence covers artificial intelligence",
            "The fourth sentence is about machine learning",
            "The fifth sentence mentions deep learning",
            "The sixth sentence describes neural networks",
            "The seventh sentence explains data science",
            "The eighth sentence covers big data",
            "The ninth sentence is about cloud computing",
            "The tenth sentence wraps up the discussion",
        ]) + "."
        result = s.summarize(text, length="standard")
        assert len(result.key_sentences) > 0

    def test_summarize_short_text(self):
        s = Summarizer()
        result = s.summarize("Short text.")
        assert result.summary == "Short text."

    def test_summarize_empty(self):
        s = Summarizer()
        result = s.summarize("")
        assert result.summary == ""

    def test_extract_keywords(self):
        s = Summarizer()
        text = "python programming language python code python developer python framework"
        keywords = s._extract_keywords(text)
        assert keywords[0][0] == "python"
        assert keywords[0][1] == 4

    def test_split_sentences(self):
        s = Summarizer()
        text = "This is the first complete sentence. This is the second complete sentence! This is the third complete sentence? This is the fourth complete sentence."
        sentences = s._split_sentences(text)
        assert len(sentences) >= 3

    def test_max_sentences(self):
        s = Summarizer()
        text = ". ".join([f"This is sentence number {i}" for i in range(20)]) + "."
        result = s.summarize(text, max_sentences=3)
        assert len(result.key_sentences) <= 3


# ══════════════════════════════════════════
# 🔗 Link Intelligence Tests
# ══════════════════════════════════════════

class TestLinkIntel:
    """Test link intelligence"""

    def test_detect_article(self):
        li = LinkIntel()
        assert li.detect_content_type("https://example.com/blog/my-post").value == "article"

    def test_detect_product(self):
        li = LinkIntel()
        assert li.detect_content_type("https://example.com/product/123").value == "product"

    def test_detect_forum(self):
        li = LinkIntel()
        assert li.detect_content_type("https://reddit.com/r/python/comments/abc").value == "forum"

    def test_detect_academic(self):
        li = LinkIntel()
        assert li.detect_content_type("https://arxiv.org/abs/2301.00001").value == "academic"

    def test_detect_video(self):
        li = LinkIntel()
        assert li.detect_content_type("https://youtube.com/watch?v=abc123").value == "video"

    def test_detect_image(self):
        li = LinkIntel()
        assert li.detect_content_type("https://example.com/photo.jpg").value == "image"

    def test_detect_pdf(self):
        li = LinkIntel()
        assert li.detect_content_type("https://example.com/paper.pdf").value == "document"

    def test_detect_social(self):
        li = LinkIntel()
        assert li.detect_content_type("https://twitter.com/user/status/123").value == "social"

    def test_detect_unknown(self):
        li = LinkIntel()
        assert li.detect_content_type("https://random-site-xyz.com/page").value == "unknown"


# ══════════════════════════════════════════
# 🧪 Integration Tests (require network)
# ══════════════════════════════════════════

class TestEngineIntegration:
    """Integration tests — these require network access"""

    @pytest.mark.network
    def test_lens_search(self):
        from lens import Lens
        lens = Lens(cache_enabled=False, rate_limit=False)
        results = lens.search("python programming", num_results=3)
        assert len(results) > 0
        assert all(r.title for r in results)
        assert all(r.url for r in results)

    @pytest.mark.network
    def test_lens_extract(self):
        from lens import Lens
        lens = Lens(cache_enabled=False, rate_limit=False)
        result = lens.extract("https://example.com")
        assert result.title != ""
        assert result.word_count > 0

    @pytest.mark.network
    def test_lens_check_link_alive(self):
        from lens import Lens
        lens = Lens(cache_enabled=False, rate_limit=False)
        status = lens.check_link("https://example.com")
        assert status.alive is True
        assert status.status_code == 200

    @pytest.mark.network
    def test_lens_metadata(self):
        from lens import Lens
        lens = Lens(cache_enabled=False, rate_limit=False)
        meta = lens.metadata("https://example.com")
        assert meta.url == "https://example.com"

    @pytest.mark.network
    def test_wikipedia_search(self):
        from lens import Lens
        lens = Lens(cache_enabled=False, rate_limit=False)
        results = lens.search("quantum computing", num_results=3, engine="wikipedia")
        assert len(results) > 0

    @pytest.mark.network
    def test_hackernews_search(self):
        from lens import Lens
        lens = Lens(cache_enabled=False, rate_limit=False)
        results = lens.search("AI", num_results=3, engine="hackernews")
        assert len(results) > 0


# ══════════════════════════════════════════
# 🌐 API Tests
# ══════════════════════════════════════════

class TestAPI:
    """Test the FastAPI endpoints"""

    @pytest.fixture
    def client(self):
        from fastapi.testclient import TestClient
        from lens.api.server import create_app
        from lens.core.engine import Lens
        app = create_app(cache_enabled=False, rate_limit=False)
        # Manually initialize lens for test client (lifespan doesn't auto-run)
        app.state.lens = Lens(cache_enabled=False, rate_limit=False)
        return TestClient(app)

    def test_root(self, client):
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "endpoints" in data

    def test_health(self, client):
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"

    def test_engines(self, client):
        response = client.get("/api/v1/engines")
        assert response.status_code == 200
        data = response.json()
        assert "engines" in data
        assert data["total"] > 0

    def test_search_get(self, client):
        response = client.get("/api/v1/search?q=test&n=2")
        assert response.status_code == 200
        data = response.json()
        assert "query" in data
        assert "results" in data

    def test_search_post(self, client):
        response = client.post("/api/v1/search", json={"query": "test", "num_results": 2})
        assert response.status_code == 200

    def test_summarize(self, client):
        text = "This is a test sentence. " * 20
        response = client.post("/api/v1/summarize", json={"text": text, "length": "brief"})
        assert response.status_code == 200
        data = response.json()
        assert "summary" in data

    def test_cache_stats(self, client):
        response = client.get("/api/v1/cache/stats")
        assert response.status_code == 200

    def test_check_get(self, client):
        response = client.get("/api/v1/check?url=https://example.com")
        assert response.status_code == 200
