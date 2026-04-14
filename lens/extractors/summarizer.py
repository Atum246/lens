"""
📝 Summarizer — Extractive text summarization 📋
No AI model needed — pure algorithmic summarization! ⚡
"""

import re
import math
from typing import List, Optional, Dict, Tuple
from collections import Counter
from dataclasses import dataclass


@dataclass
class SummaryResult:
    """Summarization result"""
    original_length: int
    summary_length: int
    compression_ratio: float
    summary: str
    key_sentences: List[str]
    top_keywords: List[Tuple[str, int]]

    def to_dict(self) -> Dict:
        return {
            "original_length": self.original_length,
            "summary_length": self.summary_length,
            "compression_ratio": round(self.compression_ratio, 2),
            "summary": self.summary,
            "key_sentences": self.key_sentences,
            "top_keywords": self.top_keywords[:20],
        }


# Common English stop words
STOP_WORDS = {
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "is", "are", "was", "were", "be", "been",
    "being", "have", "has", "had", "do", "does", "did", "will", "would",
    "could", "should", "may", "might", "shall", "can", "need", "dare",
    "ought", "used", "it", "its", "this", "that", "these", "those",
    "i", "you", "he", "she", "we", "they", "me", "him", "her", "us", "them",
    "my", "your", "his", "her", "our", "their", "mine", "yours", "hers",
    "ours", "theirs", "myself", "himself", "herself", "itself", "ourselves",
    "themselves", "what", "which", "who", "whom", "whose", "where", "when",
    "why", "how", "all", "each", "every", "both", "few", "more", "most",
    "other", "some", "such", "no", "nor", "not", "only", "own", "same",
    "so", "than", "too", "very", "just", "because", "as", "until", "while",
    "about", "between", "through", "during", "before", "after", "above",
    "below", "up", "down", "out", "off", "over", "under", "again", "further",
    "then", "once", "also", "if", "else", "any", "many", "much", "still",
    "already", "yet", "ever", "never", "always", "often", "sometimes",
    "usually", "however", "therefore", "thus", "hence", "accordingly",
    "consequently", "moreover", "furthermore", "additionally", "besides",
    "meanwhile", "nevertheless", "nonetheless", "instead", "otherwise",
    "there", "here", "now", "well", "even", "back", "still", "way",
    "like", "since", "while", "ago", "get", "got", "go", "going", "went",
    "come", "came", "make", "made", "take", "took", "give", "gave",
    "know", "knew", "think", "thought", "say", "said", "tell", "told",
    "see", "saw", "look", "find", "found", "want", "use", "used",
    "work", "call", "try", "ask", "put", "keep", "let", "seem",
    "show", "hear", "play", "run", "move", "live", "believe",
    "hold", "bring", "happen", "must", "something", "thing",
}


class Summarizer:
    """
    Extractive text summarizer.

    Uses TF-IDF scoring and sentence position weighting to extract
    the most important sentences from text. No ML model needed! ⚡

    Features:
    - TF-IDF sentence scoring
    - Position weighting (intro/conclusion sentences scored higher)
    - Keyword extraction
    - Configurable summary length
    - Support for different summary formats
    """

    def summarize(
        self,
        text: str,
        length: str = "standard",
        max_sentences: Optional[int] = None,
        max_words: Optional[int] = None,
        language: str = "en",
    ) -> SummaryResult:
        """
        Summarize text using extractive summarization.

        Args:
            text: Text to summarize
            length: Summary length — 'brief' (2-3 sentences), 'standard' (5-7), 'detailed' (10-15)
            max_sentences: Override max sentences
            max_words: Override max words
            language: Language code (affects stop words)

        Returns:
            SummaryResult with summary, key sentences, and keywords
        """
        if not text or len(text.strip()) < 100:
            return SummaryResult(
                original_length=len(text),
                summary_length=0,
                compression_ratio=0,
                summary=text,
                key_sentences=[],
                top_keywords=[],
            )

        # Determine max sentences
        if max_sentences:
            num_sentences = max_sentences
        elif length == "brief":
            num_sentences = 3
        elif length == "detailed":
            num_sentences = 15
        else:  # standard
            num_sentences = 7

        # Split into sentences
        sentences = self._split_sentences(text)
        if len(sentences) <= num_sentences:
            return SummaryResult(
                original_length=len(text),
                summary_length=len(text),
                compression_ratio=1.0,
                summary=text,
                key_sentences=sentences,
                top_keywords=self._extract_keywords(text),
            )

        # Score sentences
        scored = self._score_sentences(sentences, text)

        # Select top sentences
        top_indices = sorted(
            [idx for _, idx in scored[:num_sentences]],
        )

        key_sentences = [sentences[idx] for idx in top_indices]
        summary = " ".join(key_sentences)

        # Apply max word limit
        if max_words:
            words = summary.split()
            if len(words) > max_words:
                summary = " ".join(words[:max_words]) + "..."

        return SummaryResult(
            original_length=len(text),
            summary_length=len(summary),
            compression_ratio=round(len(summary) / len(text), 2) if text else 0,
            summary=summary,
            key_sentences=key_sentences,
            top_keywords=self._extract_keywords(text),
        )

    def _split_sentences(self, text: str) -> List[str]:
        """Split text into sentences"""
        # Handle common abbreviations
        text = re.sub(r'(?<=[A-Z])\.(?=[A-Z])', '@@ABBREV@@', text)
        text = re.sub(r'\b(Mr|Mrs|Ms|Dr|Prof|Jr|Sr|Inc|Ltd|Corp|etc|vs|e\.g|i\.e)\.', r'\1@@ABBREV@@', text)

        # Split on sentence boundaries
        sentences = re.split(r'(?<=[.!?])\s+', text)

        # Restore abbreviations
        sentences = [s.replace('@@ABBREV@@', '.') for s in sentences]

        # Clean and filter
        cleaned = []
        for s in sentences:
            s = s.strip()
            if len(s) > 20 and len(s.split()) > 3:  # Filter very short "sentences"
                cleaned.append(s)

        return cleaned

    def _score_sentences(self, sentences: List[str], full_text: str) -> List[Tuple[float, int]]:
        """Score sentences using TF-IDF and position weighting"""
        # Compute word frequencies
        words = re.findall(r'\b[a-zA-Z]{3,}\b', full_text.lower())
        word_freq = Counter(w for w in words if w not in STOP_WORDS)

        if not word_freq:
            return [(0, i) for i in range(len(sentences))]

        # Normalize frequencies
        max_freq = max(word_freq.values())
        for word in word_freq:
            word_freq[word] /= max_freq

        # Score each sentence
        scored = []
        total = len(sentences)

        for i, sentence in enumerate(sentences):
            sent_words = re.findall(r'\b[a-zA-Z]{3,}\b', sentence.lower())
            if not sent_words:
                scored.append((0, i))
                continue

            # TF score
            tf_score = sum(word_freq.get(w, 0) for w in sent_words if w not in STOP_WORDS) / len(sent_words)

            # Position score — first and last sentences get bonus
            position_score = 0
            if i == 0:
                position_score = 0.3  # First sentence
            elif i == 1:
                position_score = 0.15  # Second sentence
            elif i == total - 1:
                position_score = 0.2  # Last sentence
            elif i < total * 0.2:
                position_score = 0.1  # Early sentences
            elif i > total * 0.8:
                position_score = 0.05  # Late sentences

            # Length penalty — very short or very long sentences penalized
            word_count = len(sent_words)
            length_score = 0
            if 10 <= word_count <= 30:
                length_score = 0.1
            elif word_count < 5:
                length_score = -0.2
            elif word_count > 50:
                length_score = -0.05

            # Number/keyword bonus
            keyword_bonus = 0
            if re.search(r'\d', sentence):
                keyword_bonus += 0.05
            if any(w[0].isupper() for w in sentence.split()[1:] if len(w) > 2):
                keyword_bonus += 0.03  # Proper nouns

            total_score = tf_score + position_score + length_score + keyword_bonus
            scored.append((total_score, i))

        # Sort by score descending
        scored.sort(key=lambda x: x[0], reverse=True)
        return scored

    def _extract_keywords(self, text: str, top_n: int = 20) -> List[Tuple[str, int]]:
        """Extract top keywords from text"""
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
        filtered = [w for w in words if w not in STOP_WORDS and len(w) > 2]
        return Counter(filtered).most_common(top_n)

    def summarize_multiple(self, texts: List[str], length: str = "standard") -> SummaryResult:
        """Combine and summarize multiple texts"""
        combined = "\n\n".join(texts)
        return self.summarize(combined, length=length)

    def __repr__(self):
        return "<Summarizer extractive>"
