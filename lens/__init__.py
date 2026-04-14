"""
🔭 Lens — The Web God for AI Agents
Universal web search & research engine. Free. Open Source. No API keys.
"""

__version__ = "1.0.0"
__author__ = "John & Neo"
__license__ = "MIT"

from lens.core.engine import Lens
from lens.core.models import SearchResult, ExtractResult, ResearchReport, LinkStatus, Metadata

__all__ = [
    "Lens",
    "SearchResult",
    "ExtractResult",
    "ResearchReport",
    "LinkStatus",
    "Metadata",
]
