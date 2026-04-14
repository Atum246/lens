"""
🔭 Lens Engine — The main entry point
Orchestrates all engines, extractors, and features
"""

import os
import re
import time
from typing import List, Optional, Dict, Any, Union
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import quote_plus

from lens.core.models import (
    SearchResult, ExtractResult, ResearchReport,
    LinkStatus, Metadata, SearchType, ResearchDepth,
)
from lens.core.cache import SmartCache
from lens.core.rate_limiter import RateLimiter
from lens.core.privacy import PrivacyGuard
from lens.core.link_intel import LinkIntel
from lens.core.research import ResearchEngine
from lens.engines.duckduckgo import DuckDuckGoEngine
from lens.engines.wikipedia import WikipediaEngine
from lens.engines.hackernews import HackerNewsEngine
from lens.engines.reddit import RedditEngine
from lens.engines.stackoverflow import StackOverflowEngine
from lens.engines.academic import SemanticScholarEngine
from lens.engines.news import GoogleNewsEngine
from lens.engines.omni import (
    GoogleEngine, BingEngine, BraveEngine,
    GitHubEngine, ArxivEngine, PubMedEngine,
    YouTubeEngine, ArchiveEngine, YahooEngine,
)
from lens.engines.content import (
    GifEngine, ImageEngine, BookEngine, DictionaryEngine,
    WeatherEngine, TranslationEngine, JokeEngine, RecipeEngine,
    CryptoEngine, PackageEngine, IPEngine, MusicEngine, MovieEngine,
)
from lens.extractors.content import ContentExtractor
from lens.extractors.summarizer import Summarizer


class Lens:
    """
    🔭 Lens — The Web God for AI Agents

    Universal web search and research engine. Free, open source, no API keys.

    Usage:
        lens = Lens()

        # Search
        results = lens.search("quantum computing")

        # Extract
        content = lens.extract("https://example.com/article")

        # Research
        report = lens.research("AI safety", depth="deep")

        # Check links
        status = lens.check_link("https://example.com")

        # Get metadata
        meta = lens.metadata("https://example.com")

        # Summarize
        summary = lens.summarize(long_text)
    """

    def __init__(
        self,
        cache_enabled: bool = True,
        cache_ttl: int = 3600,
        cache_path: Optional[str] = None,
        rate_limit: bool = True,
        privacy_mode: bool = True,
        timeout: int = 30,
        max_retries: int = 3,
        user_agent_rotation: bool = True,
        proxy: Optional[str] = None,
    ):
        """
        Initialize Lens.

        Args:
            cache_enabled: Enable smart caching
            cache_ttl: Default cache TTL in seconds
            cache_path: Path for cache database
            rate_limit: Enable rate limiting
            privacy_mode: Enable privacy features
            timeout: Request timeout in seconds
            max_retries: Maximum retries for failed requests
            user_agent_rotation: Rotate user agents
            proxy: Optional proxy URL (socks5://, http://)
        """
        # Load from environment
        cache_enabled = self._env_bool("LENS_CACHE_ENABLED", cache_enabled)
        cache_ttl = int(os.environ.get("LENS_CACHE_TTL", cache_ttl))
        rate_limit = self._env_bool("LENS_RATE_LIMIT", rate_limit)
        timeout = int(os.environ.get("LENS_TIMEOUT", timeout))
        proxy = proxy or os.environ.get("LENS_PROXY", None)

        # Initialize core components
        self.cache = SmartCache(
            db_path=cache_path or os.environ.get("LENS_CACHE_PATH", "lens_cache.db"),
            enabled=cache_enabled,
            default_ttl=cache_ttl,
        )
        self.rate_limiter = RateLimiter(
            enabled=rate_limit,
            min_delay=0.3,
            max_delay=1.5,
            requests_per_minute=30,
            rotate_user_agents=user_agent_rotation,
        )
        self.privacy = PrivacyGuard(
            enabled=privacy_mode,
            proxy=proxy,
        )
        self.timeout = timeout
        self.max_retries = max_retries

        # Initialize engines — ALL OF THEM 🌐🔥
        self.engines = {
            # Web Search Engines
            "duckduckgo": DuckDuckGoEngine(self.rate_limiter, self.privacy),
            "google": GoogleEngine(self.rate_limiter, self.privacy),
            "bing": BingEngine(self.rate_limiter, self.privacy),
            "brave": BraveEngine(self.rate_limiter, self.privacy),
            "yahoo": YahooEngine(self.rate_limiter, self.privacy),
            "wikipedia": WikipediaEngine(self.rate_limiter, self.privacy),
            "hackernews": HackerNewsEngine(self.rate_limiter, self.privacy),
            "reddit": RedditEngine(self.rate_limiter, self.privacy),
            "stackoverflow": StackOverflowEngine(self.rate_limiter, self.privacy),
            "academic": SemanticScholarEngine(self.rate_limiter, self.privacy),
            "arxiv": ArxivEngine(self.rate_limiter, self.privacy),
            "pubmed": PubMedEngine(self.rate_limiter, self.privacy),
            "google_news": GoogleNewsEngine(self.rate_limiter, self.privacy),
            "youtube": YouTubeEngine(self.rate_limiter, self.privacy),
            "github": GitHubEngine(self.rate_limiter, self.privacy),
            "archive": ArchiveEngine(self.rate_limiter, self.privacy),
            # Content-Specific Engines
            "gif": GifEngine(self.rate_limiter, self.privacy),
            "image": ImageEngine(self.rate_limiter, self.privacy),
            "books": BookEngine(self.rate_limiter, self.privacy),
            "dictionary": DictionaryEngine(self.rate_limiter, self.privacy),
            "weather": WeatherEngine(self.rate_limiter, self.privacy),
            "translate": TranslationEngine(self.rate_limiter, self.privacy),
            "jokes": JokeEngine(self.rate_limiter, self.privacy),
            "recipes": RecipeEngine(self.rate_limiter, self.privacy),
            "crypto": CryptoEngine(self.rate_limiter, self.privacy),
            "packages": PackageEngine(self.rate_limiter, self.privacy),
            "ip": IPEngine(self.rate_limiter, self.privacy),
            "music": MusicEngine(self.rate_limiter, self.privacy),
            "movies": MovieEngine(self.rate_limiter, self.privacy),
        }

        # Initialize extractors and tools
        self.extractor = ContentExtractor(
            rate_limiter=self.rate_limiter,
            privacy=self.privacy,
            link_intel=LinkIntel(self.rate_limiter, self.privacy, timeout=timeout),
            timeout=timeout,
        )
        self.summarizer = Summarizer()
        self.link_intel = self.extractor.link_intel

        # Initialize research engine
        self.research_engine = ResearchEngine(
            search_fn=self._search_dispatch,
            extractor=self.extractor,
            summarizer=self.summarizer,
        )

    # ══════════════════════════════════════════
    # 🔍 SEARCH
    # ══════════════════════════════════════════

    def search(
        self,
        query: str,
        num_results: int = 10,
        engine: Optional[str] = None,
        search_type: str = "web",
        time_range: Optional[str] = None,
        use_cache: bool = True,
    ) -> List[SearchResult]:
        """
        Search the web.

        Args:
            query: Search query
            num_results: Number of results to return
            engine: Specific engine ('duckduckgo', 'wikipedia', 'hackernews',
                    'reddit', 'stackoverflow', 'academic', 'google_news')
                    None = search all engines and combine
            search_type: Type of search ('web', 'images', 'news', 'videos', 'academic')
            time_range: Time filter ('d'=day, 'w'=week, 'm'=month, 'y'=year)
            use_cache: Use cached results if available

        Returns:
            List of SearchResult objects
        """
        # Check cache
        if use_cache:
            cache_key = {"q": query, "n": num_results, "e": engine, "t": search_type, "tr": time_range}
            cached = self.cache.get(cache_key, category="search")
            if cached:
                return [SearchResult(**r) for r in cached]

        search_type_enum = SearchType(search_type) if search_type in [s.value for s in SearchType] else SearchType.WEB

        results = self._search_dispatch(
            query=query,
            num_results=num_results,
            engine=engine,
            search_type=search_type_enum,
            time_range=time_range,
        )

        # Cache results
        if use_cache and results:
            cache_key = {"q": query, "n": num_results, "e": engine, "t": search_type, "tr": time_range}
            self.cache.set(cache_key, [r.to_dict() for r in results], category="search")

        return results

    def _search_dispatch(
        self,
        query: str,
        num_results: int = 10,
        engine: Optional[str] = None,
        search_type: SearchType = SearchType.WEB,
        time_range: Optional[str] = None,
    ) -> List[SearchResult]:
        """Dispatch search to appropriate engine(s)"""
        if engine and engine in self.engines:
            return self._call_engine(
                self.engines[engine], query, num_results, search_type, time_range
            )

        # 🔥 Smart engine selection — prioritize fast, reliable API-based engines
        all_results = []

        if search_type == SearchType.ACADEMIC:
            engines_to_use = ["arxiv", "pubmed", "academic", "wikipedia"]
        elif search_type == SearchType.NEWS:
            engines_to_use = ["hackernews", "google_news"]
        elif search_type == SearchType.VIDEOS:
            engines_to_use = ["youtube"]
        elif search_type == SearchType.IMAGES:
            engines_to_use = ["image"]
        else:
            # WEB — Fast API-based engines that work from any IP 🌐
            # Tier 1: Fast, reliable, always work
            # Tier 2: Scraping-based, may be blocked from datacenter IPs
            engines_to_use = [
                "wikipedia", "hackernews", "stackoverflow", "arxiv",
            ]

        per_engine = max(2, num_results // max(len(engines_to_use), 1))

        with ThreadPoolExecutor(max_workers=len(engines_to_use)) as executor:
            futures = {}
            for eng_name in engines_to_use:
                if eng_name in self.engines:
                    futures[executor.submit(
                        self._call_engine,
                        self.engines[eng_name], query, per_engine, search_type, time_range,
                    )] = eng_name

            for future in as_completed(futures):
                try:
                    results = future.result(timeout=15)
                    all_results.extend(results)
                except Exception:
                    continue

        # Deduplicate by URL
        seen_urls = set()
        unique_results = []
        for r in all_results:
            if r.url not in seen_urls:
                seen_urls.add(r.url)
                unique_results.append(r)

        # Re-number positions
        for i, r in enumerate(unique_results):
            r.position = i + 1

        return unique_results[:num_results]

    def _call_engine(self, engine, query: str, num_results: int, search_type: SearchType, time_range: Optional[str]) -> List[SearchResult]:
        """Call an engine's search method, handling different signatures gracefully"""
        import inspect
        sig = inspect.signature(engine.search)
        params = set(sig.parameters.keys())

        kwargs = {"query": query, "num_results": num_results}

        # Only pass params the engine actually accepts
        if "search_type" in params:
            kwargs["search_type"] = search_type
        if "time_range" in params:
            kwargs["time_range"] = time_range

        return engine.search(**kwargs)

    # ══════════════════════════════════════════
    # 📄 EXTRACT
    # ══════════════════════════════════════════

    def extract(
        self,
        url: str,
        include_html: bool = False,
        include_images: bool = True,
        use_cache: bool = True,
    ) -> ExtractResult:
        """
        Extract clean content from a URL.

        Args:
            url: URL to extract content from
            include_html: Include cleaned HTML in result
            include_images: Extract image URLs
            use_cache: Use cached results if available

        Returns:
            ExtractResult with clean text, metadata, images, links
        """
        if use_cache:
            cache_key = {"url": url, "html": include_html, "img": include_images}
            cached = self.cache.get(cache_key, category="extract")
            if cached:
                return ExtractResult(**cached)

        result = self.extractor.extract(url, include_html=include_html, include_images=include_images)

        if use_cache and result.text:
            cache_key = {"url": url, "html": include_html, "img": include_images}
            self.cache.set(cache_key, result.to_dict(), category="extract")

        return result

    def extract_multiple(
        self,
        urls: List[str],
        include_html: bool = False,
        max_workers: int = 5,
    ) -> List[ExtractResult]:
        """Extract content from multiple URLs concurrently"""
        return self.extractor.extract_multiple(urls, max_workers=max_workers)

    # ══════════════════════════════════════════
    # 🧠 RESEARCH
    # ══════════════════════════════════════════

    def research(
        self,
        query: str,
        depth: str = "medium",
        max_sources: Optional[int] = None,
        include_academic: bool = False,
        summarize: bool = True,
        time_range: Optional[str] = None,
    ) -> ResearchReport:
        """
        Conduct deep research on a topic.

        Args:
            query: Research query/question
            depth: Research depth — 'shallow', 'medium', 'deep'
            max_sources: Maximum number of sources to read
            include_academic: Include academic paper searches
            summarize: Generate a summary of findings
            time_range: Time filter for searches

        Returns:
            ResearchReport with summary, key points, and sources
        """
        return self.research_engine.research(
            query=query,
            depth=depth,
            max_sources=max_sources,
            include_academic=include_academic,
            summarize=summarize,
            time_range=time_range,
        )

    # ══════════════════════════════════════════
    # 🔗 LINK INTELLIGENCE
    # ══════════════════════════════════════════

    def check_link(self, url: str) -> LinkStatus:
        """Check if a single link is alive"""
        return self.link_intel.check_link(url)

    def check_links(self, urls: List[str]) -> List[LinkStatus]:
        """Check multiple links concurrently"""
        return self.link_intel.check_links(urls)

    def metadata(self, url: str) -> Metadata:
        """Extract metadata from a URL"""
        return self.link_intel.extract_metadata(url)

    def link_intel_check(self, urls: Union[str, List[str]]) -> Union[LinkStatus, List[LinkStatus]]:
        """
        🔗 Link intelligence — check one or more URLs

        Args:
            urls: Single URL string or list of URLs

        Returns:
            LinkStatus for single URL, list of LinkStatus for multiple
        """
        if isinstance(urls, str):
            return self.link_intel.check_link(urls)
        return self.link_intel.check_links(urls)

    # ══════════════════════════════════════════
    # 📝 SUMMARIZE
    # ══════════════════════════════════════════

    def summarize(
        self,
        text: str,
        length: str = "standard",
        max_sentences: Optional[int] = None,
        max_words: Optional[int] = None,
    ):
        """
        Summarize text using extractive summarization.

        Args:
            text: Text to summarize
            length: 'brief' (2-3 sentences), 'standard' (5-7), 'detailed' (10-15)
            max_sentences: Override max sentences
            max_words: Override max words

        Returns:
            SummaryResult with summary, key sentences, and keywords
        """
        return self.summarizer.summarize(
            text=text,
            length=length,
            max_sentences=max_sentences,
            max_words=max_words,
        )

    # ══════════════════════════════════════════
    # 🎬 CONTENT-SPECIFIC SEARCHES
    # ══════════════════════════════════════════

    def search_gifs(self, query: str, num_results: int = 10, source: str = "tenor") -> List[SearchResult]:
        """🎬 Search for GIFs"""
        return self.engines["gif"].search(query, num_results, source=source)

    def search_images(self, query: str, num_results: int = 10, orientation: Optional[str] = None) -> List[SearchResult]:
        """🖼️ Search for images (Unsplash, Pexels)"""
        return self.engines["image"].search(query, num_results, orientation=orientation)

    def search_books(self, query: str, num_results: int = 10) -> List[SearchResult]:
        """📚 Search for books (Open Library, Google Books)"""
        return self.engines["books"].search(query, num_results)

    def define(self, word: str) -> Optional[Dict[str, Any]]:
        """📖 Look up a word definition"""
        return self.engines["dictionary"].define(word)

    def translate(self, text: str, target_lang: str = "en", source_lang: str = "auto") -> Optional[Dict[str, Any]]:
        """🌍 Translate text between languages"""
        return self.engines["translate"].translate(text, target_lang, source_lang)

    def weather(self, location: str) -> Optional[Dict[str, Any]]:
        """🌤️ Get weather for a location"""
        return self.engines["weather"].get_weather(location)

    def joke(self, category: str = "Any") -> Optional[Dict]:
        """😂 Get a random joke"""
        return self.engines["jokes"].get_joke(category)

    def recipe(self, query: str, num_results: int = 10) -> List[SearchResult]:
        """🍳 Search for recipes"""
        return self.engines["recipes"].search(query, num_results)

    def crypto_price(self, coin: str, currency: str = "usd") -> Optional[Dict]:
        """🪙 Get cryptocurrency price"""
        return self.engines["crypto"].get_price(coin, currency)

    def search_packages(self, query: str, ecosystem: str = "all", num_results: int = 10) -> List[SearchResult]:
        """📦 Search packages (npm, PyPI, crates.io)"""
        return self.engines["packages"].search(query, num_results, ecosystem=ecosystem)

    def ip_lookup(self, ip: str) -> Optional[Dict]:
        """🌐 IP geolocation lookup"""
        return self.engines["ip"].lookup(ip)

    def lyrics(self, artist: str, title: str) -> Optional[str]:
        """🎵 Get song lyrics"""
        return self.engines["music"].get_lyrics(artist, title)

    def search_github(self, query: str, num_results: int = 10, search_type: str = "repositories") -> List[SearchResult]:
        """🐙 Search GitHub repos, code, issues"""
        return self.engines["github"].search(query, num_results, search_type=search_type)

    def search_arxiv(self, query: str, num_results: int = 10) -> List[SearchResult]:
        """📄 Search ArXiv preprint papers"""
        return self.engines["arxiv"].search(query, num_results)

    def search_pubmed(self, query: str, num_results: int = 10) -> List[SearchResult]:
        """🏥 Search PubMed biomedical literature"""
        return self.engines["pubmed"].search(query, num_results)

    def search_videos(self, query: str, num_results: int = 10) -> List[SearchResult]:
        """🎥 Search videos (YouTube)"""
        return self.engines["youtube"].search(query, num_results)

    def search_youtube(self, query: str, num_results: int = 10) -> List[SearchResult]:
        """🎥 Search YouTube specifically"""
        return self.engines["youtube"].search(query, num_results)

    def archive(self, query: str, num_results: int = 10) -> List[SearchResult]:
        """⏰ Search Wayback Machine / Archive.org"""
        return self.engines["archive"].search(query, num_results)

    # ══════════════════════════════════════════
    # 🌐 OMNI SEARCH — Auto-detect content type
    # ══════════════════════════════════════════

    def omni(self, query: str, num_results: int = 10) -> List[SearchResult]:
        """
        🌐 OMNI SEARCH — Automatically detects what you're looking for

        Detects:
        - "weather in Tokyo" → Weather
        - "define serendipity" → Dictionary
        - "translate hello to spanish" → Translation
        - "funny cat gif" → GIFs
        - "cute puppies images" → Images
        - "The Great Gatsby book" → Books
        - "tell me a joke" → Jokes
        - "chocolate cake recipe" → Recipes
        - "bitcoin price" → Crypto
        - "lodash npm" → Packages
        - "8.8.8.8" → IP Lookup
        - "Bohemian Rhapsody lyrics" → Lyrics
        - "cat videos" → YouTube
        - "machine learning arxiv" → ArXiv
        - "cancer research pubmed" → PubMed
        - "react github" → GitHub
        - "funny memes" → GIFs/Images
        - Everything else → All web engines
        """
        query_lower = query.lower().strip()

        # 🌤️ Weather
        if re.search(r'\b(weather|forecast|temperature)\b', query_lower):
            location = re.sub(r'\b(weather|forecast|temperature|in|for|of|what is the|how is the)\b', '', query_lower).strip()
            if location:
                weather_data = self.weather(location)
                if weather_data:
                    current = weather_data.get("current", {})
                    return [SearchResult(
                        title=f"🌤️ Weather in {weather_data.get('location', location)}",
                        url=f"https://wttr.in/{quote_plus(location)}",
                        snippet=f"🌡️ {current.get('temperature_2m', '?')}°C | 💨 {current.get('wind_speed_10m', '?')} km/h | 💧 {current.get('relative_humidity_2m', '?')}%",
                        source_engine="weather",
                        content_type="weather",
                        metadata=weather_data,
                    )]

        # 📖 Dictionary
        if re.search(r'\b(define|definition|meaning|what does .* mean)\b', query_lower):
            word = re.sub(r'\b(define|definition|meaning|what does|mean|what is the meaning of)\b', '', query_lower).strip().strip('?')
            result = self.define(word)
            if result:
                snippets = []
                for m in result.get("meanings", [])[:2]:
                    for d in m.get("definitions", [])[:1]:
                        snippets.append(f"[{m.get('part_of_speech', '')}] {d.get('definition', '')}")
                return [SearchResult(
                    title=f"📖 {result['word']} — {result.get('phonetic', '')}",
                    url=f"https://www.google.com/search?q=define+{quote_plus(word)}",
                    snippet="\n".join(snippets),
                    source_engine="dictionary",
                    content_type="definition",
                    metadata=result,
                )]

        # 🌍 Translation
        trans_match = re.search(r'translate\s+(.+?)\s+(?:to|into)\s+(\w+)', query_lower)
        if trans_match:
            text, lang = trans_match.group(1), trans_match.group(2)
            result = self.translate(text, target_lang=lang)
            if result:
                return [SearchResult(
                    title=f"🌍 Translation: {text}",
                    url=f"https://translate.google.com/?sl=auto&tl={lang}&text={quote_plus(text)}",
                    snippet=f"📝 {result['translated_text']}",
                    source_engine="translate",
                    content_type="translation",
                    metadata=result,
                )]

        # 🎬 GIFs
        if re.search(r'\b(gif|gifs|animated|meme|meme)\b', query_lower):
            clean_query = re.sub(r'\b(gif|gifs|animated|funny|search for)\b', '', query_lower).strip()
            return self.search_gifs(clean_query or query, num_results)

        # 🖼️ Images
        if re.search(r'\b(image|images|photo|photos|picture|pictures|wallpaper|stock photo|png|jpg)\b', query_lower):
            clean_query = re.sub(r'\b(image|images|photo|photos|picture|pictures|wallpaper|stock photo|of|find|search)\b', '', query_lower).strip()
            return self.search_images(clean_query or query, num_results)

        # 📚 Books
        if re.search(r'\b(book|novel|read|author|literature)\b', query_lower):
            clean_query = re.sub(r'\b(book|novel|read|by|author|find|search for)\b', '', query_lower).strip()
            return self.search_books(clean_query or query, num_results)

        # 😂 Jokes
        if re.search(r'\b(joke|jokes|funny|laugh|humor|humour)\b', query_lower):
            category = "Programming" if re.search(r'program|code|develop', query_lower) else "Any"
            return self.engines["jokes"].search(query, num_results)

        # 🍳 Recipes
        if re.search(r'\b(recipe|cook|bake|ingredient|dish|meal)\b', query_lower):
            clean_query = re.sub(r'\b(recipe|recipes|cook|cooking|how to make|how to cook|bake|baking)\b', '', query_lower).strip()
            return self.recipe(clean_query or query, num_results)

        # 🪙 Crypto
        if re.search(r'\b(crypto|bitcoin|btc|ethereum|eth|price|coin|token)\b', query_lower):
            coin = re.sub(r'\b(crypto|price|coin|token|of|what is|how much is)\b', '', query_lower).strip()
            return self.engines["crypto"].search(coin or query, num_results)

        # 📦 Packages
        if re.search(r'\b(npm|pip|pypi|crate|package|library|module)\b', query_lower):
            return self.search_packages(query, num_results)

        # 🌐 IP Lookup
        if re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$', query.strip()):
            result = self.ip_lookup(query.strip())
            if result:
                return [SearchResult(
                    title=f"🌐 IP: {result.get('query', query)}",
                    url=f"https://ipinfo.io/{result.get('query', query)}",
                    snippet=f"📍 {result.get('city', '?')}, {result.get('regionName', '?')}, {result.get('country', '?')} | 🏢 {result.get('isp', '?')}",
                    source_engine="ip",
                    content_type="ip_lookup",
                    metadata=result,
                )]

        # 🎵 Lyrics
        if re.search(r'\b(lyric|lyrics|song words|sing along)\b', query_lower):
            clean_query = re.sub(r'\b(lyric|lyrics|song words|of|the)\b', '', query_lower).strip()
            return self.engines["music"].search(clean_query or query, num_results)

        # 🎥 Videos
        if re.search(r'\b(video|videos|watch|youtube|clip|footage)\b', query_lower):
            clean_query = re.sub(r'\b(video|videos|watch|youtube|clip|footage|of|find|search)\b', '', query_lower).strip()
            return self.search_videos(clean_query or query, num_results)

        # 🐙 GitHub
        if re.search(r'\b(github|repo|repository|open source|code)\b', query_lower):
            return self.search_github(query, num_results)

        # 📄 ArXiv
        if re.search(r'\b(arxiv|paper|preprint|research paper)\b', query_lower):
            clean_query = re.sub(r'\b(arxiv|paper|preprint|research paper|on|about)\b', '', query_lower).strip()
            return self.search_arxiv(clean_query or query, num_results)

        # 🏥 PubMed
        if re.search(r'\b(pubmed|medical|health|clinical|biomedical)\b', query_lower):
            clean_query = re.sub(r'\b(pubmed|medical|health|clinical|biomedical|study|research)\b', '', query_lower).strip()
            return self.search_pubmed(clean_query or query, num_results)

        # 🎓 Academic
        if re.search(r'\b(academic|scholar|research|study|journal|peer reviewed)\b', query_lower):
            return self.search(query, num_results, search_type="academic")

        # 📰 News
        if re.search(r'\b(news|latest|breaking|headline)\b', query_lower):
            return self.search(query, num_results, search_type="news")

        # ⏰ Archive
        if re.search(r'\b(archive|wayback|old version|cached|snapshot)\b', query_lower):
            clean_query = re.sub(r'\b(archive|wayback|old version|cached|snapshot|of)\b', '', query_lower).strip()
            return self.archive(clean_query or query, num_results)

        # 🌐 Default — search ALL web engines
        return self.search(query, num_results)

    # ══════════════════════════════════════════
    # 💾 CACHE MANAGEMENT
    # ══════════════════════════════════════════

    def cache_clear(self, category: Optional[str] = None):
        """Clear cache"""
        self.cache.clear(category)

    def cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        return self.cache.stats()

    def cache_cleanup(self) -> int:
        """Clean up expired cache entries"""
        return self.cache.cleanup_expired()

    # ══════════════════════════════════════════
    # 🔧 UTILITIES
    # ══════════════════════════════════════════

    def _env_bool(self, key: str, default: bool) -> bool:
        """Parse boolean from environment variable"""
        val = os.environ.get(key, str(default)).lower()
        return val in ("true", "1", "yes", "on")

    def __repr__(self):
        return f"<Lens engines={list(self.engines.keys())} cache={self.cache.enabled}>"
