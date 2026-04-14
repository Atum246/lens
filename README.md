# 🔭 Lens — The Web God for AI Agents

```
  _                _
 | |    ___  ___  | |__   _____  __
 | |   / _ \/ _ \ | '_ \ / _ \ \/ /
 | |__|  __/  __/ | | | | (_) >  <
 |_____\___|\___| |_| |_|\___/_/\_\
 🔭 Give every AI agent eyes on the web
```

**Universal web search & research engine for AI agents. Free. Open Source. No API keys.**

---

## ✨ What is Lens?

Lens is a powerful, open-source tool that gives ANY AI agent the ability to search the web, extract content, and conduct deep research — **without paying for expensive API keys** 💸🚫

### 🎯 Core Abilities

| Feature | Description |
|---------|-------------|
| 🔍 **Multi-Engine Search** | DuckDuckGo, Wikipedia, Hacker News, Reddit, StackOverflow — all free, no keys needed |
| 📄 **Content Extraction** | Clean text from ANY webpage — strips ads, navbars, cookie banners |
| 🧠 **Deep Research** | Multi-search + content extraction + synthesis at configurable depth |
| 💾 **Smart Cache** | SQLite-backed cache with configurable TTL — blazing fast repeat queries |
| 📊 **Rate Limiting** | Auto-throttling + rotating user agents — never get blocked |
| 🔒 **Privacy First** | No tracking, no logging, fully self-hostable |
| 🖼️ **Multi-Media** | Search images, videos, news, academic papers |
| 📝 **Summarization** | Extractive summarization — get key points from any content |
| 🔗 **Link Intelligence** | Check if links are alive, extract metadata, detect content types |
| 📦 **PDF Support** | Extract and search content from PDF files |
| 🧪 **Dry Run Mode** | Test queries without hitting the web |

### 🔌 Universal Integration

Works with **every** AI agent framework:

```python
# Python SDK
from lens import Lens
results = Lens().search("open source AI agents")
```

```bash
# CLI
lens search "open source AI agents"
lens extract "https://example.com"
lens research "quantum computing" --depth deep
lens serve  # Start REST API + MCP server
```

```javascript
// Node.js SDK
const { Lens } = require('lens-sdk');
const results = await lens.search('open source AI agents');
```

```http
# REST API
GET /api/v1/search?q=open+source+AI+agents
POST /api/v1/extract {"url": "https://example.com"}
POST /api/v1/research {"query": "quantum computing", "depth": "deep"}
```

---

## 🚀 Installation

```bash
# Install from PyPI
pip install lens-sdk

# Or install from source
git clone https://github.com/john/lens.git
cd lens
pip install -e .

# That's it. That's the install. 🎤⬇️
```

---

## 🏃 Quick Start

### Python SDK

```python
from lens import Lens

lens = Lens()

# 🔍 Search
results = lens.search("best open source LLMs 2026")
for r in results:
    print(f"📌 {r.title}")
    print(f"🔗 {r.url}")
    print(f"📝 {r.snippet}\n")

# 📄 Extract content from any URL
content = lens.extract("https://example.com/article")
print(content.text)

# 🧠 Deep research
report = lens.research("latest developments in quantum computing", depth="deep")
print(report.summary)
for source in report.sources:
    print(f"📎 {source.title} — {source.url}")

# 🔗 Check links
status = lens.check_link("https://example.com")
print(f"{'✅ Alive' if status.alive else '💀 Dead'} ({status.status_code})")
```

### CLI

```bash
# 🔍 Search
lens search "machine learning papers 2026"

# 📄 Extract content
lens extract "https://example.com/article"

# 🧠 Research
lens research "AI safety" --depth deep --format json

# 🔗 Check links
lens check "https://example.com" "https://another.com"

# 📊 Get metadata
lens metadata "https://example.com"

# 🧪 Dry run
lens --dry-run search "test query"

# 🚀 Start the server
lens serve --port 8080
```

### REST API

```bash
# Start the server
lens serve --port 8080

# Now use it from anywhere
curl "http://localhost:8080/api/v1/search?q=AI+agents"
curl -X POST "http://localhost:8080/api/v1/extract" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'
curl -X POST "http://localhost:8080/api/v1/research" \
  -H "Content-Type: application/json" \
  -d '{"query": "quantum computing", "depth": "deep"}'

# Interactive docs at http://localhost:8080/docs
```

---

## 🧠 Deep Research Mode

Lens can do multi-step research for you:

```python
report = lens.research(
    query="What is the current state of AGI?",
    depth="deep",          # shallow | medium | deep
    max_sources=20,        # max URLs to read
    include_academic=True,  # include paper searches
    summarize=True         # generate summary
)

print(report.summary)     # 📝 Synthesized summary
print(report.key_points)  # 🎯 Bullet points
for s in report.sources:  # 📎 All sources used
    print(f"  {s.title}: {s.url}")
```

### Depth Levels

| Depth | Searches | Pages Read | Best For |
|-------|----------|------------|----------|
| 🏊 `shallow` | 1-2 | 3-5 | Quick facts, current events |
| 🤿 `medium` | 3-5 | 10-15 | General research, comparisons |
| 🧜 `deep` | 8-12 | 20-30 | Academic research, deep dives |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────┐
│                 🔭 LENS ENGINE                   │
│                                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────────┐  │
│  │ 🔍 Search│  │📄 Extract│  │ 🧠 Research  │  │
│  │ Engines  │  │  Engine  │  │   Engine     │  │
│  └────┬─────┘  └────┬─────┘  └──────┬───────┘  │
│       │              │               │           │
│  ┌────┴──────────────┴───────────────┴────────┐  │
│  │              🔧 Core Layer                  │  │
│  │  💾 Cache │ 📊 Rate Limiter │ 🔒 Privacy   │  │
│  └────────────────────┬───────────────────────┘  │
│                       │                          │
│  ┌────────────────────┴───────────────────────┐  │
│  │           🔌 Integration Layer              │  │
│  │  🌐 REST  │ 🔌 MCP  │ 💻 CLI │ 📦 SDK     │  │
│  └────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────┘
```

---

## 📖 API Reference

### Search Engines Available (No API Keys! 🆓)

| Engine | Content Type | Speed |
|--------|-------------|-------|
| 🦆 DuckDuckGo | Web, Images, News, Videos | ⚡ Fast |
| 📚 Wikipedia | Encyclopedia | ⚡ Fast |
| 💻 Hacker News | Tech News | ⚡ Fast |
| 📱 Reddit | Community Discussions | 🔄 Medium |
| 🧑‍💻 StackOverflow | Developer Q&A | ⚡ Fast |
| 📰 Google News | News Articles | 🔄 Medium |
| 🔬 Semantic Scholar | Academic Papers | 🔄 Medium |

### Configuration

```python
from lens import Lens

lens = Lens(
    cache_enabled=True,       # 💾 Enable smart cache
    cache_ttl=3600,           # 🕐 Cache TTL in seconds
    rate_limit=True,          # 📊 Enable rate limiting
    privacy_mode=True,        # 🔒 Extra privacy features
    timeout=30,               # ⏱️ Request timeout
    max_retries=3,            # 🔄 Retry failed requests
    user_agent_rotation=True  # 🎭 Rotate user agents
)
```

### Environment Variables

```bash
export LENS_CACHE_ENABLED=true      # 💾 Cache on/off
export LENS_CACHE_TTL=3600          # 🕐 Cache TTL
export LENS_RATE_LIMIT=true         # 📊 Rate limiting
export LENS_TIMEOUT=30              # ⏱️ Timeout
export LENS_LOG_LEVEL=INFO          # 📝 Log level
export LENS_PROXY=socks5://...      # 🧅 Optional proxy
```

---

## 🧪 Testing

```bash
# Run all tests
pytest

# Run specific test module
pytest tests/test_search.py

# Run with coverage
pytest --cov=lens --cov-report=html
```

---

## 🤝 Contributing

1. Fork it 🍴
2. Create your feature branch (`git checkout -b feature/amazing`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing`)
5. Open a Pull Request 🚀

---

## 📜 License

MIT — Use it, fork it, build on it, make it yours 🎉

---

## 🙏 Credits

Built with ❤️ by John & Neo

**Give every AI agent eyes on the web.** 🔭🌐✨
