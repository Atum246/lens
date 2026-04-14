"""
🧪 Example: Using Lens Python SDK
"""

from lens import Lens

def main():
    # Initialize Lens
    lens = Lens()
    print("🔭 Lens initialized!\n")

    # ═══════════════════════════════════════
    # 🔍 Search
    # ═══════════════════════════════════════
    print("═" * 60)
    print("🔍 SEARCH EXAMPLE")
    print("═" * 60)

    results = lens.search("best open source LLMs 2026", num_results=5)
    for r in results:
        print(f"\n  📌 {r.title}")
        print(f"  🔗 {r.url}")
        print(f"  📝 {r.snippet[:100]}...")
        print(f"  🏷️ Engine: {r.source_engine}")

    # ═══════════════════════════════════════
    # 📄 Extract
    # ═══════════════════════════════════════
    print(f"\n{'═' * 60}")
    print("📄 EXTRACT EXAMPLE")
    print("═" * 60)

    content = lens.extract("https://example.com")
    print(f"\n  📌 Title: {content.title}")
    print(f"  📊 Words: {content.word_count}")
    print(f"  🏷️ Type: {content.content_type}")
    print(f"  ⏱️ Time: {content.extraction_time}s")
    print(f"  📝 Text: {content.text[:200]}...")

    # ═══════════════════════════════════════
    # 🧠 Research
    # ═══════════════════════════════════════
    print(f"\n{'═' * 60}")
    print("🧠 RESEARCH EXAMPLE")
    print("═" * 60)

    report = lens.research("latest developments in quantum computing", depth="shallow")
    print(f"\n  📝 Summary: {report.summary[:300]}...")
    print(f"  🎯 Key Points:")
    for pt in report.key_points[:3]:
        print(f"    • {pt[:100]}")
    print(f"  📎 Sources: {len(report.sources)}")
    print(f"  ⏱️ Time: {report.research_time}s")

    # ═══════════════════════════════════════
    # 🔗 Check Links
    # ═══════════════════════════════════════
    print(f"\n{'═' * 60}")
    print("🔗 LINK CHECK EXAMPLE")
    print("═" * 60)

    urls = ["https://example.com", "https://httpstat.us/404"]
    statuses = lens.check_links(urls)
    for s in statuses:
        icon = "✅" if s.alive else "💀"
        print(f"\n  {icon} {s.url}")
        print(f"     Status: {s.status_code} | Time: {s.response_time}s")

    # ═══════════════════════════════════════
    # 📝 Summarize
    # ═══════════════════════════════════════
    print(f"\n{'═' * 60}")
    print("📝 SUMMARIZE EXAMPLE")
    print("═" * 60)

    long_text = """
    Artificial intelligence has made remarkable progress in recent years.
    Large language models have transformed how we interact with technology.
    These models can understand and generate human-like text with impressive accuracy.
    The applications span from customer service to creative writing.
    However, concerns about bias, hallucination, and energy consumption persist.
    Researchers are actively working on making AI more reliable and efficient.
    The open source community has been instrumental in democratizing AI access.
    Tools like Hugging Face, Ollama, and vLLM have made deployment easier.
    The future of AI will likely involve more specialized models for specific domains.
    Regulatory frameworks are being developed worldwide to govern AI use.
    """

    summary = lens.summarize(long_text, length="brief")
    print(f"\n  📝 Summary: {summary.summary}")
    print(f"  🏷️ Top Keywords: {[w for w, _ in summary.top_keywords[:5]]}")

    # ═══════════════════════════════════════
    # 💾 Cache Stats
    # ═══════════════════════════════════════
    print(f"\n{'═' * 60}")
    print("💾 CACHE STATS")
    print("═" * 60)

    stats = lens.cache_stats()
    print(f"\n  📊 Active entries: {stats.get('active_entries', 0)}")
    print(f"  📊 Total size: {stats.get('total_size_bytes', 0)} bytes")

    print(f"\n{'═' * 60}")
    print("✅ All examples completed!")
    print("═" * 60)


if __name__ == "__main__":
    main()
