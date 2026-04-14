"""
🧪 Example: Using Lens REST API with curl / httpie
"""

# ═══════════════════════════════════════
# Start the server first:
#   lens serve --port 8080
# ═══════════════════════════════════════

EXAMPLES = """
# ══════════════════════════════════════════
# 🔭 LENS REST API EXAMPLES
# ══════════════════════════════════════════

# ──────────────────────────────────────────
# 🔍 SEARCH
# ──────────────────────────────────────────

# Simple search
curl "http://localhost:8080/api/v1/search?q=quantum+computing"

# Search with options
curl "http://localhost:8080/api/v1/search?q=AI+agents&n=20&engine=wikipedia&type=web"

# Search with POST
curl -X POST "http://localhost:8080/api/v1/search" \\
  -H "Content-Type: application/json" \\
  -d '{"query": "machine learning", "num_results": 10, "engine": "duckduckgo"}'

# Search news
curl "http://localhost:8080/api/v1/search?q=tech+news&type=news&time_range=w"

# Search academic papers
curl -X POST "http://localhost:8080/api/v1/search" \\
  -H "Content-Type: application/json" \\
  -d '{"query": "transformer architecture", "engine": "academic", "num_results": 5}'

# ──────────────────────────────────────────
# 📄 EXTRACT
# ──────────────────────────────────────────

# Extract content from URL
curl "http://localhost:8080/api/v1/extract?url=https://example.com/article"

# Extract with POST
curl -X POST "http://localhost:8080/api/v1/extract" \\
  -H "Content-Type: application/json" \\
  -d '{"url": "https://example.com/article", "include_images": true}'

# Batch extract
curl -X POST "http://localhost:8080/api/v1/extract/batch" \\
  -H "Content-Type: application/json" \\
  -d '["https://example.com/1", "https://example.com/2"]'

# ──────────────────────────────────────────
# 🧠 RESEARCH
# ──────────────────────────────────────────

# Shallow research
curl -X POST "http://localhost:8080/api/v1/research" \\
  -H "Content-Type: application/json" \\
  -d '{"query": "What is AGI?", "depth": "shallow"}'

# Deep research with academic papers
curl -X POST "http://localhost:8080/api/v1/research" \\
  -H "Content-Type: application/json" \\
  -d '{"query": "quantum computing applications", "depth": "deep", "include_academic": true, "max_sources": 20}'

# ──────────────────────────────────────────
# 🔗 CHECK LINKS
# ──────────────────────────────────────────

# Check single link
curl "http://localhost:8080/api/v1/check?url=https://example.com"

# Check multiple links
curl -X POST "http://localhost:8080/api/v1/check" \\
  -H "Content-Type: application/json" \\
  -d '{"urls": ["https://example.com", "https://github.com", "https://dead-link-xyz.com"]}'

# ──────────────────────────────────────────
# 🏷️ METADATA
# ──────────────────────────────────────────

curl "http://localhost:8080/api/v1/metadata?url=https://github.com"

# ──────────────────────────────────────────
# 📝 SUMMARIZE
# ──────────────────────────────────────────

curl -X POST "http://localhost:8080/api/v1/summarize" \\
  -H "Content-Type: application/json" \\
  -d '{"text": "Your long text here...", "length": "brief"}'

# ──────────────────────────────────────────
# 💾 CACHE MANAGEMENT
# ──────────────────────────────────────────

# Cache stats
curl "http://localhost:8080/api/v1/cache/stats"

# Clear all cache
curl -X DELETE "http://localhost:8080/api/v1/cache"

# Clear specific category
curl -X DELETE "http://localhost:8080/api/v1/cache?category=search"

# Cleanup expired entries
curl -X POST "http://localhost:8080/api/v1/cache/cleanup"

# ──────────────────────────────────────────
# 🔧 SYSTEM
# ──────────────────────────────────────────

# API info
curl "http://localhost:8080/"

# Health check
curl "http://localhost:8080/api/v1/health"

# List engines
curl "http://localhost:8080/api/v1/engines"
"""

print(EXAMPLES)
