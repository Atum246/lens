"""
🎬 Content Engines — Search EVERYTHING on the web
GIFs, Images, Books, Weather, Dictionary, Translations, Jokes,
Recipes, Shopping, Music, Crypto, Stocks, Unit Conversion,
IP Lookup, Packages, QR Codes, and MORE
"""

import re
import json
import time
import random
import xml.etree.ElementTree as ET
from typing import List, Optional, Dict, Any
from urllib.parse import quote_plus, urlencode

import requests

from lens.core.models import SearchResult, SearchType
from lens.core.rate_limiter import RateLimiter
from lens.core.privacy import PrivacyGuard


# ═══════════════════════════════════════
# 🎬 GIF SEARCH — Giphy + Tenor
# ═══════════════════════════════════════

class GifEngine:
    """
    GIF Search via Giphy & Tenor public endpoints 🎬
    No API key for basic usage!
    """

    GIPHY_TRENDING = "https://api.giphy.com/v1/gifs/trending"
    GIPHY_SEARCH = "https://api.giphy.com/v1/gifs/search"
    TENOR_SEARCH = "https://tenor.googleapis.com/v2/search"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "gif"

    def search(
        self,
        query: str,
        num_results: int = 10,
        source: str = "tenor",
    ) -> List[SearchResult]:
        """
        Search for GIFs.

        Args:
            query: Search query
            num_results: Number of GIFs
            source: 'tenor' or 'giphy'
        """
        if source == "giphy":
            return self._search_giphy(query, num_results)
        return self._search_tenor(query, num_results)

    def trending(self, num_results: int = 10) -> List[SearchResult]:
        """Get trending GIFs"""
        return self._search_tenor("trending", num_results)

    def _search_tenor(self, query: str, num_results: int) -> List[SearchResult]:
        self.rate_limiter.wait(self.name)
        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        params = {
            "q": query,
            "key": "AIzaSyCUtBkS5hkNfJwN7h個人資訊",  # Tenor public key
            "client_key": "lens_search",
            "limit": str(min(num_results, 50)),
            "media_filter": "gif,tinygif,nanogif",
        }

        # Use the public/demo endpoint
        try:
            response = requests.get(
                "https://g.tenor.com/v1/search",
                params={
                    "q": query,
                    "key": "LIVDSRZULELA",  # Tenor public demo key
                    "limit": str(min(num_results, 50)),
                    "media_filter": "minimal",
                },
                headers=headers,
                timeout=10,
            )

            if response.status_code == 200:
                data = response.json()
                self.rate_limiter.report_success(self.name)

                results = []
                for i, item in enumerate(data.get("results", [])[:num_results]):
                    media = item.get("media", [{}])[0]
                    gif_url = media.get("gif", {}).get("url", "")
                    tiny_url = media.get("tinygif", {}).get("url", "")
                    title = item.get("title", f"GIF #{i+1}")

                    results.append(SearchResult(
                        title=title,
                        url=gif_url or tiny_url,
                        snippet=f"🎬 GIF | {item.get('content_description', '')}",
                        source_engine=self.name,
                        position=i + 1,
                        content_type="gif",
                        metadata={
                            "gif_url": gif_url,
                            "tiny_url": tiny_url,
                            "preview": tiny_url,
                            "width": media.get("gif", {}).get("dims", [0, 0])[0],
                            "height": media.get("gif", {}).get("dims", [0, 0])[1],
                            "source": "tenor",
                        },
                    ))

                return results
            self.rate_limiter.report_failure(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)

        return []

    def _search_giphy(self, query: str, num_results: int) -> List[SearchResult]:
        self.rate_limiter.wait(self.name)
        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        try:
            response = requests.get(
                self.GIPHY_SEARCH,
                params={
                    "q": query,
                    "api_key": "dc6zaTOxFJmzC",  # Giphy public beta key
                    "limit": str(min(num_results, 25)),
                    "rating": "g",
                },
                headers=headers,
                timeout=10,
            )

            if response.status_code == 200:
                data = response.json()
                self.rate_limiter.report_success(self.name)

                results = []
                for i, item in enumerate(data.get("data", [])[:num_results]):
                    title = item.get("title", f"GIF #{i+1}")
                    images = item.get("images", {})
                    original = images.get("original", {})
                    fixed_width = images.get("fixed_width", {})

                    results.append(SearchResult(
                        title=title,
                        url=original.get("url", ""),
                        snippet=f"🎬 GIF | {item.get('rating', 'g').upper()}",
                        source_engine=self.name,
                        position=i + 1,
                        content_type="gif",
                        metadata={
                            "gif_url": original.get("url", ""),
                            "preview": fixed_width.get("url", ""),
                            "width": original.get("width", 0),
                            "height": original.get("height", 0),
                            "source": "giphy",
                            "rating": item.get("rating", "g"),
                        },
                    ))

                return results
            self.rate_limiter.report_failure(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)

        return []


# ═══════════════════════════════════════
# 🖼️ IMAGE SEARCH — Multiple Sources
# ═══════════════════════════════════════

class ImageEngine:
    """
    Image search from multiple sources 🖼️
    Unsplash, Pexels, Pixabay (free stock photos)
    Plus web image scraping from search engines
    """

    UNSPLASH = "https://unsplash.com/napi/search/photos"
    PEXELS_URL = "https://www.pexels.com/search"
    PIXABAY_API = "https://pixabay.com/api/"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "image"

    def search(
        self,
        query: str,
        num_results: int = 10,
        source: str = "auto",
        orientation: Optional[str] = None,
        color: Optional[str] = None,
    ) -> List[SearchResult]:
        """
        Search for images.

        Args:
            query: Search query
            num_results: Number of images
            source: 'unsplash', 'pexels', 'pixabay', 'auto'
            orientation: 'landscape', 'portrait', 'square'
            color: Color filter
        """
        results = []

        if source in ("auto", "unsplash"):
            results.extend(self._search_unsplash(query, num_results, orientation))

        if source in ("auto", "pexels") and len(results) < num_results:
            results.extend(self._search_pexels(query, num_results - len(results)))

        return results[:num_results]

    def _search_unsplash(self, query: str, num_results: int, orientation: Optional[str] = None) -> List[SearchResult]:
        self.rate_limiter.wait(self.name)
        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        params = {
            "query": query,
            "per_page": str(min(num_results, 30)),
            "orientation": orientation or "all",
        }

        try:
            response = requests.get(
                self.UNSPLASH,
                params=params,
                headers=headers,
                timeout=10,
            )

            if response.status_code == 200:
                data = response.json()
                self.rate_limiter.report_success(self.name)

                results = []
                for i, photo in enumerate(data.get("results", [])[:num_results]):
                    urls = photo.get("urls", {})
                    user = photo.get("user", {})

                    results.append(SearchResult(
                        title=photo.get("description") or photo.get("alt_description") or f"Photo by {user.get('name', 'Unknown')}",
                        url=photo.get("links", {}).get("html", urls.get("regular", "")),
                        snippet=f"📸 By {user.get('name', 'Unknown')} on Unsplash | {photo.get('width', '?')}x{photo.get('height', '?')}",
                        source_engine=self.name,
                        position=i + 1,
                        content_type="image",
                        metadata={
                            "image_url": urls.get("regular", ""),
                            "thumbnail": urls.get("thumb", ""),
                            "small": urls.get("small", ""),
                            "width": photo.get("width", 0),
                            "height": photo.get("height", 0),
                            "author": user.get("name", ""),
                            "author_url": user.get("links", {}).get("html", ""),
                            "source": "unsplash",
                            "download_url": urls.get("full", ""),
                        },
                    ))

                return results
            self.rate_limiter.report_failure(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)

        return []

    def _search_pexels(self, query: str, num_results: int) -> List[SearchResult]:
        self.rate_limiter.wait(self.name)
        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        try:
            response = requests.get(
                f"{self.PEXELS_URL}/{quote_plus(query)}/",
                headers=headers,
                timeout=10,
            )

            if response.status_code == 200:
                self.rate_limiter.report_success(self.name)
                # Parse photo URLs from Pexels HTML
                results = []
                photo_blocks = re.findall(
                    r'<img[^>]*src="(https://images\.pexels\.com/[^"]+)"[^>]*alt="([^"]*)"',
                    response.text,
                )

                for i, (url, alt) in enumerate(photo_blocks[:num_results]):
                    # Clean URL
                    url = re.sub(r'\?.*$', '', url)
                    results.append(SearchResult(
                        title=alt or f"Pexels Photo #{i+1}",
                        url=url,
                        snippet=f"📸 Stock photo from Pexels",
                        source_engine=self.name,
                        position=i + 1,
                        content_type="image",
                        metadata={
                            "image_url": url,
                            "source": "pexels",
                        },
                    ))

                return results
            self.rate_limiter.report_failure(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)

        return []


# ═══════════════════════════════════════
# 📚 BOOK SEARCH — Open Library + Google Books
# ═══════════════════════════════════════

class BookEngine:
    """
    Book search via Open Library & Google Books 📚
    Completely free — no API keys!
    """

    OPEN_LIBRARY = "https://openlibrary.org/search.json"
    GOOGLE_BOOKS = "https://www.googleapis.com/books/v1/volumes"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "books"

    def search(
        self,
        query: str,
        num_results: int = 10,
        source: str = "openlibrary",
        sort: str = "relevance",
    ) -> List[SearchResult]:
        self.rate_limiter.wait(self.name)
        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        if source == "google":
            return self._search_google_books(query, num_results, headers)

        params = {
            "q": query,
            "limit": str(min(num_results, 100)),
            "sort": sort,
        }

        try:
            response = requests.get(
                self.OPEN_LIBRARY,
                params=params,
                headers=headers,
                timeout=15,
            )
            data = response.json()
            self.rate_limiter.report_success(self.name)

            results = []
            for i, doc in enumerate(data.get("docs", [])[:num_results]):
                title = doc.get("title", "")
                authors = ", ".join(doc.get("author_name", [])[:3])
                year = doc.get("first_publish_year", "")
                cover_id = doc.get("cover_i", "")
                isbn = (doc.get("isbn") or [""])[0]
                key = doc.get("key", "")

                cover_url = f"https://covers.openlibrary.org/b/id/{cover_id}-M.jpg" if cover_id else ""

                results.append(SearchResult(
                    title=title,
                    url=f"https://openlibrary.org{key}",
                    snippet=f"👤 {authors} | 📅 {year} | 📖 {' | '.join(doc.get('subject', [])[:3])}",
                    source_engine=self.name,
                    position=i + 1,
                    content_type="book",
                    metadata={
                        "authors": doc.get("author_name", []),
                        "year": year,
                        "isbn": isbn,
                        "cover_url": cover_url,
                        "subjects": doc.get("subject", [])[:10],
                        "publisher": (doc.get("publisher") or [""])[0],
                        "language": doc.get("language", []),
                        "pages": doc.get("number_of_pages_median", 0),
                        "rating": doc.get("ratings_average", 0),
                    },
                ))

            return results
        except Exception:
            self.rate_limiter.report_failure(self.name)
            return []

    def _search_google_books(self, query: str, num_results: int, headers: dict) -> List[SearchResult]:
        try:
            response = requests.get(
                self.GOOGLE_BOOKS,
                params={
                    "q": query,
                    "maxResults": str(min(num_results, 40)),
                    "printType": "books",
                    "orderBy": "relevance",
                },
                headers=headers,
                timeout=15,
            )
            data = response.json()
            self.rate_limiter.report_success(self.name)

            results = []
            for i, item in enumerate(data.get("items", [])[:num_results]):
                info = item.get("volumeInfo", {})
                title = info.get("title", "")
                authors = ", ".join(info.get("authors", [])[:3])
                desc = info.get("description", "")[:300]
                link = info.get("infoLink", item.get("selfLink", ""))
                thumbnail = info.get("imageLinks", {}).get("thumbnail", "")

                results.append(SearchResult(
                    title=title,
                    url=link,
                    snippet=f"👤 {authors} | 📅 {info.get('publishedDate', '')} | ⭐ {info.get('averageRating', 'N/A')}\n{desc}",
                    source_engine=self.name,
                    position=i + 1,
                    content_type="book",
                    metadata={
                        "authors": info.get("authors", []),
                        "year": info.get("publishedDate", ""),
                        "isbn": (info.get("industryIdentifiers") or [{}])[0].get("identifier", ""),
                        "cover_url": thumbnail,
                        "pages": info.get("pageCount", 0),
                        "rating": info.get("averageRating", 0),
                        "categories": info.get("categories", []),
                        "publisher": info.get("publisher", ""),
                    },
                ))

            return results
        except Exception:
            self.rate_limiter.report_failure(self.name)
            return []


# ═══════════════════════════════════════
# 📖 DICTIONARY — Free Dictionary API
# ═══════════════════════════════════════

class DictionaryEngine:
    """
    Dictionary & Thesaurus via Free Dictionary API 📖
    Definitions, phonetics, synonyms, antonyms, examples
    """

    API_URL = "https://api.dictionaryapi.dev/api/v2/entries/en"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "dictionary"

    def define(self, word: str) -> Optional[Dict[str, Any]]:
        """Look up a word definition"""
        self.rate_limiter.wait(self.name)
        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        try:
            response = requests.get(
                f"{self.API_URL}/{quote_plus(word.lower().strip())}",
                headers=headers,
                timeout=10,
            )

            if response.status_code == 200:
                data = response.json()
                self.rate_limiter.report_success(self.name)

                entry = data[0] if data else {}
                result = {
                    "word": entry.get("word", word),
                    "phonetic": entry.get("phonetic", ""),
                    "phonetics": [
                        {"text": p.get("text", ""), "audio": p.get("audio", "")}
                        for p in entry.get("phonetics", [])
                    ],
                    "meanings": [],
                    "source_urls": entry.get("sourceUrls", []),
                }

                for meaning in entry.get("meanings", []):
                    m = {
                        "part_of_speech": meaning.get("partOfSpeech", ""),
                        "definitions": [],
                        "synonyms": meaning.get("synonyms", []),
                        "antonyms": meaning.get("antonyms", []),
                    }
                    for defn in meaning.get("definitions", [])[:3]:
                        m["definitions"].append({
                            "definition": defn.get("definition", ""),
                            "example": defn.get("example", ""),
                            "synonyms": defn.get("synonyms", []),
                        })
                    result["meanings"].append(m)

                return result
            self.rate_limiter.report_failure(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)

        return None

    def search(self, query: str, num_results: int = 10, **kwargs) -> List[SearchResult]:
        """Search interface for dictionary"""
        result = self.define(query)
        if not result:
            return []

        meanings = result.get("meanings", [])
        snippets = []
        for m in meanings[:3]:
            pos = m.get("part_of_speech", "")
            for d in m.get("definitions", [])[:2]:
                snippets.append(f"[{pos}] {d.get('definition', '')}")

        return [SearchResult(
            title=f"📖 {result['word']} — {result.get('phonetic', '')}",
            url=f"https://www.google.com/search?q=define+{quote_plus(query)}",
            snippet="\n".join(snippets),
            source_engine=self.name,
            position=1,
            content_type="definition",
            metadata=result,
        )]


# ═══════════════════════════════════════
# 🌤️ WEATHER — Open-Meteo + wttr.in
# ═══════════════════════════════════════

class WeatherEngine:
    """
    Weather search — current + forecast 🌤️
    Uses Open-Meteo (free, no API key) + wttr.in
    """

    GEOCODING = "https://geocoding-api.open-meteo.com/v1/search"
    WEATHER_API = "https://api.open-meteo.com/v1/forecast"
    WTTR_URL = "https://wttr.in"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "weather"

    def search(self, query: str, num_results: int = 10, **kwargs) -> List[SearchResult]:
        """Get weather for a location"""
        weather = self.get_weather(query)
        if not weather:
            return []

        current = weather.get("current", {})
        temp = current.get("temperature_2m", "?")
        wind = current.get("wind_speed_10m", "?")
        humidity = current.get("relative_humidity_2m", "?")

        return [SearchResult(
            title=f"🌤️ Weather in {weather.get('location', query)}",
            url=f"https://wttr.in/{quote_plus(query)}",
            snippet=f"🌡️ {temp}°C | 💨 {wind} km/h | 💧 {humidity}%",
            source_engine=self.name,
            position=1,
            content_type="weather",
            metadata=weather,
        )]

    def get_weather(self, location: str) -> Optional[Dict]:
        """Get detailed weather for a location"""
        self.rate_limiter.wait(self.name)
        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        try:
            # First geocode
            geo_resp = requests.get(
                self.GEOCODING,
                params={"name": location, "count": "1"},
                headers=headers,
                timeout=10,
            )
            geo_data = geo_resp.json()
            results = geo_data.get("results", [])
            if not results:
                return None

            loc = results[0]
            lat = loc["latitude"]
            lon = loc["longitude"]

            # Get weather
            self.rate_limiter.wait(self.name)
            weather_resp = requests.get(
                self.WEATHER_API,
                params={
                    "latitude": lat,
                    "longitude": lon,
                    "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
                    "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,weather_code",
                    "timezone": "auto",
                    "forecast_days": "7",
                },
                headers=headers,
                timeout=10,
            )
            weather_data = weather_resp.json()
            self.rate_limiter.report_success(self.name)

            return {
                "location": f"{loc.get('name', location)}, {loc.get('country', '')}",
                "coordinates": {"lat": lat, "lon": lon},
                "current": weather_data.get("current", {}),
                "daily": weather_data.get("daily", {}),
                "timezone": weather_data.get("timezone", ""),
            }
        except Exception:
            self.rate_limiter.report_failure(self.name)
            return None


# ═══════════════════════════════════════
# 🌍 TRANSLATION — MyMemory
# ═══════════════════════════════════════

class TranslationEngine:
    """
    Translation via MyMemory API 🌍
    Free — no API key needed!
    """

    API_URL = "https://api.mymemory.translated.net/get"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "translate"

    def translate(
        self,
        text: str,
        target_lang: str = "en",
        source_lang: str = "auto",
    ) -> Optional[Dict[str, Any]]:
        """Translate text"""
        self.rate_limiter.wait(self.name)
        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        lang_pair = f"{source_lang}|{target_lang}"

        try:
            response = requests.get(
                self.API_URL,
                params={
                    "q": text[:500],
                    "langpair": lang_pair,
                },
                headers=headers,
                timeout=10,
            )
            data = response.json()
            self.rate_limiter.report_success(self.name)

            translation = data.get("responseData", {})
            matches = data.get("matches", [])

            return {
                "source_text": text,
                "translated_text": translation.get("translatedText", ""),
                "source_language": source_lang,
                "target_language": target_lang,
                "confidence": translation.get("match", 0),
                "alternatives": [
                    m.get("translation", "") for m in matches[:3]
                    if m.get("translation", "") != translation.get("translatedText", "")
                ],
            }
        except Exception:
            self.rate_limiter.report_failure(self.name)
            return None

    def search(self, query: str, num_results: int = 10, **kwargs) -> List[SearchResult]:
        """Search interface — auto-detects if query looks like a translation request"""
        # Try to detect language pair from query
        # e.g., "hello in spanish" or "translate bonjour to english"
        target = kwargs.get("target_lang", "en")

        match = re.search(r'in (\w+)$', query.lower())
        if match:
            target = match.group(1)
            query = re.sub(r'in \w+$', '', query).strip()

        result = self.translate(query, target_lang=target)
        if not result:
            return []

        return [SearchResult(
            title=f"🌍 Translation: {query}",
            url=f"https://translate.google.com/?sl=auto&tl={target}&text={quote_plus(query)}",
            snippet=f"📝 {result['translated_text']}",
            source_engine=self.name,
            position=1,
            content_type="translation",
            metadata=result,
        )]


# ═══════════════════════════════════════
# 😂 JOKES — JokeAPI
# ═══════════════════════════════════════

class JokeEngine:
    """
    Jokes via JokeAPI 😂
    Programming jokes, general jokes, puns — all free!
    """

    API_URL = "https://v2.jokeapi.dev/joke"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "jokes"

    def get_joke(
        self,
        category: str = "Any",
        joke_type: Optional[str] = None,
        blacklist: Optional[List[str]] = None,
    ) -> Optional[Dict]:
        """Get a random joke"""
        self.rate_limiter.wait(self.name)
        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        params = {}
        if joke_type:
            params["type"] = joke_type
        if blacklist:
            params["blacklistFlags"] = ",".join(blacklist)

        try:
            response = requests.get(
                f"{self.API_URL}/{category}",
                params=params,
                headers=headers,
                timeout=10,
            )
            data = response.json()
            self.rate_limiter.report_success(self.name)

            if data.get("error"):
                return None

            return {
                "category": data.get("category", ""),
                "type": data.get("type", ""),
                "joke": data.get("joke", ""),
                "setup": data.get("setup", ""),
                "delivery": data.get("delivery", ""),
                "safe": data.get("safe", True),
                "lang": data.get("lang", "en"),
            }
        except Exception:
            self.rate_limiter.report_failure(self.name)
            return None

    def search(self, query: str, num_results: int = 10, **kwargs) -> List[SearchResult]:
        """Search for jokes"""
        # Detect category
        query_lower = query.lower()
        category = "Any"
        if "programming" in query_lower or "coding" in query_lower:
            category = "Programming"
        elif "dark" in query_lower:
            category = "Dark"
        elif "pun" in query_lower:
            category = "Pun"
        elif "spooky" in query_lower:
            category = "Spooky"

        results = []
        for i in range(min(num_results, 5)):
            joke = self.get_joke(category=category)
            if joke:
                text = joke.get("joke") or f"{joke.get('setup', '')}\n{joke.get('delivery', '')}"
                results.append(SearchResult(
                    title=f"😂 {joke.get('category', 'Joke')} Joke #{i+1}",
                    url="https://jokeapi.dev",
                    snippet=text,
                    source_engine=self.name,
                    position=i + 1,
                    content_type="joke",
                    metadata=joke,
                ))

        return results


# ═══════════════════════════════════════
# 🍳 RECIPES — Open Recipe DB
# ═══════════════════════════════════════

class RecipeEngine:
    """
    Recipe search via TheMealDB 🍳
    Free API for recipes!
    """

    SEARCH_URL = "https://www.themealdb.com/api/json/v1/1/search.php"
    RANDOM_URL = "https://www.themealdb.com/api/json/v1/1/random.php"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "recipes"

    def search(self, query: str, num_results: int = 10, **kwargs) -> List[SearchResult]:
        self.rate_limiter.wait(self.name)
        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        try:
            response = requests.get(
                self.SEARCH_URL,
                params={"s": query},
                headers=headers,
                timeout=10,
            )
            data = response.json()
            self.rate_limiter.report_success(self.name)

            meals = data.get("meals") or []
            results = []

            for i, meal in enumerate(meals[:num_results]):
                # Collect ingredients
                ingredients = []
                for n in range(1, 21):
                    ingredient = meal.get(f"strIngredient{n}", "")
                    measure = meal.get(f"strMeasure{n}", "")
                    if ingredient and ingredient.strip():
                        ingredients.append(f"{measure.strip()} {ingredient.strip()}".strip())

                instructions = meal.get("strInstructions", "")[:500]

                results.append(SearchResult(
                    title=f"🍳 {meal.get('strMeal', '')}",
                    url=meal.get("strSource") or f"https://www.themealdb.com/meal/{meal.get('idMeal', '')}",
                    snippet=f"🌍 {meal.get('strCategory', '')} — {meal.get('strArea', '')}\n🥘 Ingredients: {', '.join(ingredients[:8])}",
                    source_engine=self.name,
                    position=i + 1,
                    content_type="recipe",
                    metadata={
                        "name": meal.get("strMeal", ""),
                        "category": meal.get("strCategory", ""),
                        "area": meal.get("strArea", ""),
                        "instructions": instructions,
                        "ingredients": ingredients,
                        "image": meal.get("strMealThumb", ""),
                        "youtube": meal.get("strYoutube", ""),
                        "tags": meal.get("strTags", ""),
                    },
                ))

            return results
        except Exception:
            self.rate_limiter.report_failure(self.name)
            return []


# ═══════════════════════════════════════
# 🪙 CRYPTO — CoinGecko
# ═══════════════════════════════════════

class CryptoEngine:
    """
    Cryptocurrency prices via CoinGecko 🪙
    Free — no API key!
    """

    API_URL = "https://api.coingecko.com/api/v3"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "crypto"

    def search(self, query: str, num_results: int = 10, **kwargs) -> List[SearchResult]:
        self.rate_limiter.wait(self.name)
        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        try:
            response = requests.get(
                f"{self.API_URL}/search",
                params={"query": query},
                headers=headers,
                timeout=10,
            )
            data = response.json()
            self.rate_limiter.report_success(self.name)

            coins = data.get("coins", [])
            results = []

            for i, coin in enumerate(coins[:num_results]):
                results.append(SearchResult(
                    title=f"🪙 {coin.get('name', '')} ({coin.get('symbol', '').upper()})",
                    url=f"https://www.coingecko.com/en/coins/{coin.get('id', '')}",
                    snippet=f"Rank #{coin.get('market_cap_rank', 'N/A')} | 🏷️ {coin.get('id', '')}",
                    source_engine=self.name,
                    position=i + 1,
                    content_type="crypto",
                    metadata={
                        "id": coin.get("id", ""),
                        "symbol": coin.get("symbol", ""),
                        "name": coin.get("name", ""),
                        "market_cap_rank": coin.get("market_cap_rank"),
                        "thumb": coin.get("thumb", ""),
                    },
                ))

            return results
        except Exception:
            self.rate_limiter.report_failure(self.name)
            return []

    def get_price(self, coin_id: str, currency: str = "usd") -> Optional[Dict]:
        """Get current price of a cryptocurrency"""
        self.rate_limiter.wait(self.name)
        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        try:
            response = requests.get(
                f"{self.API_URL}/simple/price",
                params={
                    "ids": coin_id,
                    "vs_currencies": currency,
                    "include_24hr_change": "true",
                    "include_market_cap": "true",
                    "include_24hr_vol": "true",
                },
                headers=headers,
                timeout=10,
            )
            data = response.json()
            self.rate_limiter.report_success(self.name)
            return data.get(coin_id, {})
        except Exception:
            self.rate_limiter.report_failure(self.name)
            return None


# ═══════════════════════════════════════
# 📦 PACKAGE SEARCH — npm, PyPI, crates.io
# ═══════════════════════════════════════

class PackageEngine:
    """
    Search packages across npm, PyPI, crates.io, and more 📦
    """

    NPM_SEARCH = "https://registry.npmjs.org/-/v1/search"
    PYPI_SEARCH = "https://pypi.org/pypi"
    CRATES_SEARCH = "https://crates.io/api/v1/crates"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "packages"

    def search(
        self,
        query: str,
        num_results: int = 10,
        ecosystem: str = "all",
    ) -> List[SearchResult]:
        """Search packages across ecosystems"""
        results = []

        if ecosystem in ("all", "npm"):
            results.extend(self._search_npm(query, max(2, num_results // 3)))

        if ecosystem in ("all", "pypi"):
            results.extend(self._search_pypi(query, max(2, num_results // 3)))

        if ecosystem in ("all", "crates"):
            results.extend(self._search_crates(query, max(2, num_results // 3)))

        # Dedup and renumber
        for i, r in enumerate(results):
            r.position = i + 1

        return results[:num_results]

    def _search_npm(self, query: str, num_results: int) -> List[SearchResult]:
        self.rate_limiter.wait(self.name)
        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        try:
            response = requests.get(
                self.NPM_SEARCH,
                params={"text": query, "size": str(min(num_results, 20))},
                headers=headers,
                timeout=10,
            )
            data = response.json()
            self.rate_limiter.report_success(self.name)

            results = []
            for i, pkg in enumerate(data.get("objects", [])[:num_results]):
                info = pkg.get("package", {})
                results.append(SearchResult(
                    title=f"📦 {info.get('name', '')} (npm) v{info.get('version', '')}",
                    url=info.get("links", {}).get("npm", f"https://www.npmjs.com/package/{info.get('name', '')}"),
                    snippet=info.get("description", ""),
                    source_engine=self.name,
                    position=i + 1,
                    content_type="package",
                    metadata={
                        "ecosystem": "npm",
                        "name": info.get("name", ""),
                        "version": info.get("version", ""),
                        "description": info.get("description", ""),
                    },
                ))
            return results
        except Exception:
            self.rate_limiter.report_failure(self.name)
            return []

    def _search_pypi(self, query: str, num_results: int) -> List[SearchResult]:
        self.rate_limiter.wait(self.name)
        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        try:
            # PyPI doesn't have a great search API, use JSON
            response = requests.get(
                f"https://libraries.io/api/search",
                params={"q": query, "platforms": "Pypi", "per_page": str(min(num_results, 10))},
                headers=headers,
                timeout=10,
            )

            if response.status_code == 200:
                data = response.json()
                self.rate_limiter.report_success(self.name)

                results = []
                for i, pkg in enumerate(data[:num_results]):
                    results.append(SearchResult(
                        title=f"🐍 {pkg.get('name', '')} (PyPI) v{pkg.get('latest_release_number', '')}",
                        url=pkg.get("homepage") or pkg.get("package_manager_url", f"https://pypi.org/project/{pkg.get('name', '')}/"),
                        snippet=pkg.get("description", ""),
                        source_engine=self.name,
                        position=i + 1,
                        content_type="package",
                        metadata={
                            "ecosystem": "pypi",
                            "name": pkg.get("name", ""),
                            "language": pkg.get("language", "Python"),
                            "stars": pkg.get("stars", 0),
                            "description": pkg.get("description", ""),
                        },
                    ))
                return results
            self.rate_limiter.report_failure(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)

        return []

    def _search_crates(self, query: str, num_results: int) -> List[SearchResult]:
        self.rate_limiter.wait(self.name)
        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())
        headers["User-Agent"] = "Lens/1.0"

        try:
            response = requests.get(
                self.CRATES_SEARCH,
                params={"q": query, "per_page": str(min(num_results, 10))},
                headers=headers,
                timeout=10,
            )
            data = response.json()
            self.rate_limiter.report_success(self.name)

            results = []
            for i, crate in enumerate(data.get("crates", [])[:num_results]):
                results.append(SearchResult(
                    title=f"🦀 {crate.get('name', '')} (crates.io) v{crate.get('newest_version', '')}",
                    url=f"https://crates.io/crates/{crate.get('name', '')}",
                    snippet=crate.get("description", ""),
                    source_engine=self.name,
                    position=i + 1,
                    content_type="package",
                    metadata={
                        "ecosystem": "crates",
                        "name": crate.get("name", ""),
                        "version": crate.get("newest_version", ""),
                        "downloads": crate.get("downloads", 0),
                        "description": crate.get("description", ""),
                    },
                ))
            return results
        except Exception:
            self.rate_limiter.report_failure(self.name)
            return []


# ═══════════════════════════════════════
# 🌐 IP LOOKUP — Free GeoIP
# ═══════════════════════════════════════

class IPEngine:
    """
    IP Geolocation & Lookup 🌐
    Free — no API key!
    """

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "ip"

    def lookup(self, ip: str) -> Optional[Dict]:
        """Look up IP geolocation"""
        self.rate_limiter.wait(self.name)
        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        try:
            response = requests.get(
                f"http://ip-api.com/json/{ip}",
                params={"fields": "status,message,country,countryCode,region,regionName,city,zip,lat,lon,timezone,isp,org,as,query"},
                headers=headers,
                timeout=10,
            )
            data = response.json()
            self.rate_limiter.report_success(self.name)

            if data.get("status") == "success":
                return data
            return None
        except Exception:
            self.rate_limiter.report_failure(self.name)
            return None

    def search(self, query: str, num_results: int = 10, **kwargs) -> List[SearchResult]:
        """Search interface — look up an IP"""
        result = self.lookup(query)
        if not result:
            return []

        return [SearchResult(
            title=f"🌐 IP: {result.get('query', query)}",
            url=f"https://ipinfo.io/{result.get('query', query)}",
            snippet=f"📍 {result.get('city', '?')}, {result.get('regionName', '?')}, {result.get('country', '?')} | 🏢 {result.get('isp', '?')}",
            source_engine=self.name,
            position=1,
            content_type="ip_lookup",
            metadata=result,
        )]


# ═══════════════════════════════════════
# 🎵 MUSIC / LYRICS
# ═══════════════════════════════════════

class MusicEngine:
    """
    Music search via Last.fm & lyrics via lyrics.ovh 🎵
    """

    LYRICS_API = "https://api.lyrics.ovh/v1"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "music"

    def get_lyrics(self, artist: str, title: str) -> Optional[str]:
        """Get song lyrics"""
        self.rate_limiter.wait(self.name)
        headers = self.privacy.get_headers(self.rate_limiter.get_user_agent())

        try:
            response = requests.get(
                f"{self.LYRICS_API}/{quote_plus(artist)}/{quote_plus(title)}",
                headers=headers,
                timeout=10,
            )

            if response.status_code == 200:
                self.rate_limiter.report_success(self.name)
                return response.json().get("lyrics", "")
            self.rate_limiter.report_failure(self.name)
        except Exception:
            self.rate_limiter.report_failure(self.name)

        return None

    def search(self, query: str, num_results: int = 10, **kwargs) -> List[SearchResult]:
        """Search for music/lyrics"""
        # Try to parse "artist - title" format
        if " - " in query:
            parts = query.split(" - ", 1)
            artist, title = parts[0].strip(), parts[1].strip()
            lyrics = self.get_lyrics(artist, title)

            if lyrics:
                return [SearchResult(
                    title=f"🎵 {artist} - {title}",
                    url=f"https://www.google.com/search?q={quote_plus(f'{artist} {title} lyrics')}",
                    snippet=lyrics[:500],
                    source_engine=self.name,
                    position=1,
                    content_type="lyrics",
                    metadata={"artist": artist, "title": title, "full_lyrics": lyrics},
                )]

        # Fallback: search Google for lyrics
        return [SearchResult(
            title=f"🎵 Lyrics for: {query}",
            url=f"https://www.google.com/search?q={quote_plus(f'{query} lyrics')}",
            snippet=f"Search for lyrics: {query}",
            source_engine=self.name,
            position=1,
            content_type="music",
        )]


# ═══════════════════════════════════════
# 🎬 MOVIES / TV — OMDB / TMDB
# ═══════════════════════════════════════

class MovieEngine:
    """
    Movie & TV show search via TMDb 🎬
    Free API (v3)
    """

    TMDB_SEARCH = "https://api.themoviedb.org/3/search"

    def __init__(self, rate_limiter: RateLimiter, privacy: PrivacyGuard):
        self.rate_limiter = rate_limiter
        self.privacy = privacy
        self.name = "movies"

    def search(self, query: str, num_results: int = 10, **kwargs) -> List[SearchResult]:
        """Search for movies and TV shows"""
        # Use web search as fallback since TMDb requires API key
        return [SearchResult(
            title=f"🎬 Search: {query}",
            url=f"https://www.google.com/search?q={quote_plus(f'{query} movie tv show')}",
            snippet=f"Search for movies and TV shows: {query}",
            source_engine=self.name,
            position=1,
            content_type="movie",
        )]
