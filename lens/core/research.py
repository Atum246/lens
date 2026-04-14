"""
🧠 Research Engine — Deep multi-step research with synthesis 📚
The brain that coordinates search → extract → summarize → report
"""

import time
import re
from typing import List, Optional, Dict, Any
from concurrent.futures import ThreadPoolExecutor, as_completed

from lens.core.models import (
    SearchResult, ExtractResult, ResearchReport,
    SourceInfo, ResearchDepth, SearchType,
)
from lens.extractors.content import ContentExtractor
from lens.extractors.summarizer import Summarizer


# Research depth configurations
DEPTH_CONFIG = {
    ResearchDepth.SHALLOW: {
        "num_searches": 2,
        "max_pages": 5,
        "extract_content": True,
        "summarize": True,
        "search_engines": ["duckduckgo", "google", "wikipedia"],
        "refine_queries": False,
        "num_refinements": 0,
    },
    ResearchDepth.MEDIUM: {
        "num_searches": 5,
        "max_pages": 12,
        "extract_content": True,
        "summarize": True,
        "search_engines": ["duckduckgo", "google", "bing", "wikipedia", "hackernews"],
        "refine_queries": True,
        "num_refinements": 2,
    },
    ResearchDepth.DEEP: {
        "num_searches": 10,
        "max_pages": 25,
        "extract_content": True,
        "summarize": True,
        "search_engines": [
            "duckduckgo", "google", "bing", "brave", "yahoo",
            "wikipedia", "hackernews", "reddit", "academic", "arxiv",
        ],
        "refine_queries": True,
        "num_refinements": 4,
    },
}


class ResearchEngine:
    """
    Deep research engine that coordinates multi-step research.

    Process:
    1. 🔍 Initial search across multiple engines
    2. 📊 Score and rank results by relevance
    3. 📄 Extract content from top results
    4. 🔄 Refine queries based on findings (medium/deep)
    5. 🔍 Additional searches with refined queries
    6. 📄 Extract more content
    7. 📝 Summarize all findings
    8. 📋 Generate structured report

    Features:
    - Multi-engine aggregation
    - Query refinement based on initial findings
    - Concurrent content extraction
    - Source tracking with relevance scores
    - Structured output (summary, key points, sources)
    """

    def __init__(
        self,
        search_fn,  # Callable that takes (query, num_results, engine, search_type) -> List[SearchResult]
        extractor: ContentExtractor,
        summarizer: Summarizer,
    ):
        self.search_fn = search_fn
        self.extractor = extractor
        self.summarizer = summarizer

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
        start_time = time.time()
        depth_enum = ResearchDepth(depth) if isinstance(depth, str) else depth
        config = DEPTH_CONFIG[depth_enum]

        if max_sources is None:
            max_sources = config["max_pages"]

        all_search_results: List[SearchResult] = []
        all_extracted: List[ExtractResult] = []

        # ═══════════════════════════════════════
        # PHASE 1: Initial Search 🔍
        # ═══════════════════════════════════════
        initial_results = self._multi_search(
            query,
            num_results=config["num_searches"] * 3,
            engines=config["search_engines"],
            time_range=time_range,
        )
        all_search_results.extend(initial_results)

        # ═══════════════════════════════════════
        # PHASE 2: Score & Rank Results 📊
        # ═══════════════════════════════════════
        scored_results = self._score_results(query, initial_results)
        top_urls = [r.url for r in scored_results[:max_sources]]

        # ═══════════════════════════════════════
        # PHASE 3: Extract Content from Top Results 📄
        # ═══════════════════════════════════════
        if config["extract_content"]:
            extracted = self._extract_concurrent(top_urls)
            all_extracted.extend(extracted)

        # ═══════════════════════════════════════
        # PHASE 4: Query Refinement & Additional Search 🔄
        # ═══════════════════════════════════════
        if config["refine_queries"]:
            refined_queries = self._generate_refined_queries(query, all_extracted)
            for refined_q in refined_queries[:config["num_refinements"]]:
                additional = self._multi_search(
                    refined_q,
                    num_results=3,
                    engines=config["search_engines"][:2],
                    time_range=time_range,
                )
                all_search_results.extend(additional)

                # Extract from additional results
                additional_urls = [
                    r.url for r in additional[:3]
                    if r.url not in top_urls
                ]
                if additional_urls:
                    additional_extracted = self._extract_concurrent(additional_urls)
                    all_extracted.extend(additional_extracted)

        # ═══════════════════════════════════════
        # PHASE 5: Academic Search (if enabled) 🔬
        # ═══════════════════════════════════════
        if include_academic and depth_enum in [ResearchDepth.MEDIUM, ResearchDepth.DEEP]:
            academic_results = self.search_fn(
                query,
                num_results=5,
                engine="academic",
                search_type=SearchType.ACADEMIC,
            )
            all_search_results.extend(academic_results)

        # ═══════════════════════════════════════
        # PHASE 6: Build Report 📋
        # ═══════════════════════════════════════

        # Build sources list
        sources = []
        seen_urls = set()
        for result in all_search_results:
            if result.url not in seen_urls:
                seen_urls.add(result.url)
                # Find extracted content for this URL
                extracted = next((e for e in all_extracted if e.url == result.url), None)
                sources.append(SourceInfo(
                    title=result.title,
                    url=result.url,
                    snippet=result.snippet,
                    relevance_score=0.0,
                    content_type=result.content_type,
                    word_count=extracted.word_count if extracted else 0,
                ))

        # Re-score sources
        scored_sources = self._score_sources(query, sources, all_extracted)

        # Generate summary and key points
        summary = ""
        key_points = []

        if summarize and all_extracted:
            all_texts = [e.text for e in all_extracted if e.text and len(e.text) > 100]
            if all_texts:
                length = "detailed" if depth_enum == ResearchDepth.DEEP else "standard"
                summary_result = self.summarizer.summarize_multiple(all_texts, length=length)
                summary = summary_result.summary
                key_points = [s for s in summary_result.key_sentences[:10]]

        return ResearchReport(
            query=query,
            depth=depth,
            summary=summary,
            key_points=key_points,
            sources=scored_sources[:max_sources],
            raw_contents=all_extracted[:max_sources],
            search_results=all_search_results,
            total_searches=len(set(r.source_engine for r in all_search_results)),
            total_pages_read=len(all_extracted),
            research_time=round(time.time() - start_time, 2),
        )

    def _multi_search(
        self,
        query: str,
        num_results: int,
        engines: List[str],
        time_range: Optional[str] = None,
    ) -> List[SearchResult]:
        """Search across multiple engines"""
        all_results = []
        per_engine = max(3, num_results // len(engines))

        for engine in engines:
            try:
                results = self.search_fn(
                    query,
                    num_results=per_engine,
                    engine=engine,
                    search_type=SearchType.WEB,
                    time_range=time_range,
                )
                all_results.extend(results)
            except Exception:
                continue

        return all_results

    def _score_results(self, query: str, results: List[SearchResult]) -> List[SearchResult]:
        """Score and rank results by relevance to query"""
        query_words = set(re.findall(r'\b\w+\b', query.lower()))

        for result in results:
            score = 0.0
            title_words = set(re.findall(r'\b\w+\b', result.title.lower()))
            snippet_words = set(re.findall(r'\b\w+\b', result.snippet.lower()))

            # Title overlap
            title_overlap = len(query_words & title_words) / max(len(query_words), 1)
            score += title_overlap * 3.0

            # Snippet overlap
            snippet_overlap = len(query_words & snippet_words) / max(len(query_words), 1)
            score += snippet_overlap * 1.0

            # Source engine bonus
            engine_bonus = {
                "wikipedia": 0.3,
                "academic": 0.4,
                "duckduckgo": 0.1,
                "hackernews": 0.2,
                "stackoverflow": 0.2,
                "reddit": 0.1,
                "google_news": 0.15,
            }
            score += engine_bonus.get(result.source_engine, 0)

            result.metadata["_relevance_score"] = score

        # Sort by score descending
        results.sort(key=lambda r: r.metadata.get("_relevance_score", 0), reverse=True)
        return results

    def _extract_concurrent(self, urls: List[str], max_workers: int = 5) -> List[ExtractResult]:
        """Extract content from multiple URLs concurrently"""
        results = []
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(self.extractor.extract, url): url for url in urls}
            for future in as_completed(futures):
                try:
                    result = future.result(timeout=60)
                    results.append(result)
                except Exception:
                    continue
        return results

    def _generate_refined_queries(self, original_query: str, extracted: List[ExtractResult]) -> List[str]:
        """Generate refined search queries based on extracted content"""
        # Collect all text
        all_text = " ".join(e.text for e in extracted if e.text)

        # Get top keywords from content
        keywords = self.summarizer._extract_keywords(all_text, top_n=15)

        # Generate refined queries
        refined = []
        query_words = set(original_query.lower().split())

        # Add keyword-based refinements
        for word, count in keywords[:5]:
            if word not in query_words and len(word) > 3:
                refined.append(f"{original_query} {word}")

        # Add "how to" / "what is" style refinements
        if "what is" not in original_query.lower():
            refined.append(f"what is {original_query}")
        if "how to" not in original_query.lower() and "how" not in original_query.lower():
            refined.append(f"how {original_query}")

        # Add specific aspects from extracted titles
        for e in extracted[:3]:
            if e.title:
                # Extract unique words from titles
                title_words = set(re.findall(r'\b\w+\b', e.title.lower()))
                new_words = title_words - query_words
                if new_words:
                    refined.append(f"{original_query} {' '.join(list(new_words)[:3])}")

        return refined[:5]

    def _score_sources(
        self,
        query: str,
        sources: List[SourceInfo],
        extracted: List[ExtractResult],
    ) -> List[SourceInfo]:
        """Score sources by relevance and content quality"""
        query_words = set(re.findall(r'\b\w+\b', query.lower()))

        for source in sources:
            score = 0.0
            title_words = set(re.findall(r'\b\w+\b', source.title.lower()))

            # Title relevance
            score += len(query_words & title_words) / max(len(query_words), 1) * 5.0

            # Content quality (word count as proxy)
            if source.word_count > 1000:
                score += 1.0
            elif source.word_count > 500:
                score += 0.5

            # Source type bonus
            type_bonus = {
                "academic": 0.5,
                "encyclopedia": 0.4,
                "developer_qa": 0.3,
                "tech_news": 0.2,
                "article": 0.3,
            }
            score += type_bonus.get(source.content_type, 0)

            source.relevance_score = round(score, 2)

        sources.sort(key=lambda s: s.relevance_score, reverse=True)
        return sources
