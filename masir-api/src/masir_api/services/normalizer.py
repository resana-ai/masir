"""
Persian, Arabic, and Finglish text normalization service.

Standardizes user search input and role titles:
- Converts Arabic characters (ي/ك/ة/ۀ) to standard Persian equivalents (ی/ک/ه)
- Converts Persian and Arabic digits to Latin ASCII digits (۰-۹ / ٠-٩ -> 0-9)
- Normalizes Zero-Width Non-Joiner (ZWNJ / نیم‌فاصله, ‌)
- Strips Arabic/Persian diacritics (harakat / اعراب)
- Supports Finglish to phonetic Persian normalization and search term tokenization
"""

import re
import unicodedata
from typing import Any

from sqlalchemy import ColumnElement, and_, func, or_

# Arabic to Persian character mapping
ARABIC_TO_PERSIAN_CHARS = {
    "ي": "ی",
    "ى": "ی",
    "ئ": "ی",
    "ك": "ک",
    "ة": "ه",
    "ۀ": "ه",
    "ؤ": "و",
    "إ": "ا",
    "أ": "ا",
    "آ": "ا",
    "ٱ": "ا",
}

# Persian and Arabic digits to ASCII digits
DIGIT_MAPPING = {
    # Persian digits
    "۰": "0",
    "۱": "1",
    "۲": "2",
    "۳": "3",
    "۴": "4",
    "۵": "5",
    "۶": "6",
    "۷": "7",
    "۸": "8",
    "۹": "9",
    # Arabic-Indic digits
    "٠": "0",
    "١": "1",
    "٢": "2",
    "٣": "3",
    "٤": "4",
    "٥": "5",
    "٦": "6",
    "٧": "7",
    "٨": "8",
    "٩": "9",
}

# Common Finglish to Persian transliteration rules for career titles
FINGLISH_MAP = {
    "barnamehnevis": "برنامه‌نویس",
    "barname nevis": "برنامه‌نویس",
    "barnameh nevis": "برنامه‌نویس",
    "mali": "مالی",
    "tarah": "طراح",
    "modir": "مدیر",
    "hesabdar": "حسابدار",
    "dadeh": "داده",
    "karshenas": "کارشناس",
    "poshtiban": "پشتیبان",
    "forush": "فروش",
    "bazyab": "بازاریاب",
    "bazaryab": "بازاریاب",
    "shabakeh": "شبکه",
    "amnyat": "امنیت",
    "amniat": "امنیت",
    "developer": "توسعه‌دهنده",
    "data": "داده",
    "analyst": "تحلیلگر",
    "engineer": "مهندس",
    "designer": "طراح",
    "manager": "مدیر",
}


class TextNormalizer:
    """Provides fast, deterministic text normalization for search and indexing."""

    @classmethod
    def normalize_digits(cls, text: str) -> str:
        """Convert all Persian and Arabic digits to standard ASCII digits."""
        if not text:
            return ""
        return "".join(DIGIT_MAPPING.get(char, char) for char in text)

    @classmethod
    def normalize_persian_chars(cls, text: str) -> str:
        """Map Arabic letters to canonical Persian characters."""
        if not text:
            return ""
        return "".join(ARABIC_TO_PERSIAN_CHARS.get(char, char) for char in text)

    @classmethod
    def remove_diacritics(cls, text: str) -> str:
        """Strip Arabic/Persian vowels and accents (tanween, fatha, kasra, damma, etc.)."""
        if not text:
            return ""
        # Unicode range for Arabic combining marks: ً-ْ, ٰ
        return re.sub(r"[ً-ْٰ]", "", text)

    @classmethod
    def normalize_zwnj(cls, text: str) -> str:
        """
        Normalize Zero-Width Non-Joiner (\\u200c).
        - Remove duplicate consecutive ZWNJ
        - Remove ZWNJ at beginning/end of words or spaces
        """
        if not text:
            return ""
        # Collapse multiple ZWNJs into one
        text = re.sub(r"‌+", "‌", text)
        # Remove ZWNJ before or after whitespace
        text = re.sub(r"\s+‌|‌\s+", " ", text)
        # Remove leading/trailing ZWNJ
        return text.strip("‌")

    @classmethod
    def normalize(cls, text: str) -> str:
        """Apply all text normalization passes in canonical sequence."""
        if not text:
            return ""

        # Step 1: Unicode NFKC decomposition/composition
        res = unicodedata.normalize("NFKC", text)

        # Step 2: Normalize characters and digits
        res = cls.normalize_persian_chars(res)
        res = cls.normalize_digits(res)

        # Step 3: Remove diacritics
        res = cls.remove_diacritics(res)

        # Step 4: Normalize ZWNJ and spaces
        res = cls.normalize_zwnj(res)
        res = re.sub(r"[ \t]+", " ", res).strip()

        # Step 5: Lowercase for Latin characters
        res = res.lower()

        return res

    @classmethod
    def tokenize(cls, text: str) -> list[str]:
        """Tokenize normalized query text for flexible search matching."""
        normalized = cls.normalize(text)
        if not normalized:
            return []

        # Split on whitespace, hyphens, and non-alphanumeric punctuation
        tokens = re.split(r"[\s\-_/\\,،؛:.]+", normalized)
        # Filter empty strings and also add variants with/without ZWNJ
        expanded_tokens: list[str] = []
        for t in tokens:
            if not t:
                continue
            expanded_tokens.append(t)
            # If token contains ZWNJ, also add version without ZWNJ
            if "‌" in t:
                expanded_tokens.append(t.replace("‌", ""))
                expanded_tokens.append(t.replace("‌", " "))

        return list(dict.fromkeys(expanded_tokens))

    @classmethod
    def transliterate_finglish(cls, text: str) -> str:
        """Detect and translate common Finglish career terms to Persian."""
        cleaned = text.lower().strip()
        for finglish, persian in FINGLISH_MAP.items():
            cleaned = re.sub(rf"\b{re.escape(finglish)}\b", persian, cleaned)
        return cleaned

    @classmethod
    def slugify(cls, text: str) -> str:
        """Convert a title to a URL-friendly slug."""
        normalized = cls.normalize(text)
        # Replace ZWNJ with hyphen
        slug = normalized.replace("‌", "-")
        # Replace non-word chars (keeping unicode letters and digits) with hyphens
        slug = re.sub(r"[^\w\s-]", "", slug, flags=re.UNICODE)
        slug = re.sub(r"[\s_]+", "-", slug)
        slug = re.sub(r"-+", "-", slug).strip("-")
        return slug


def squeezed(text: str) -> str:
    """Letters and digits only, so «برنامه‌نویسی», «برنامه نویسی» and «برنامهنویسی» are found by each other."""
    return re.sub(r"[^\w+#]|_", "", TextNormalizer.normalize(text))


def folded(column: Any) -> ColumnElement[str]:
    """``squeezed`` in the database, for one column of a small table."""
    letters = "".join(ARABIC_TO_PERSIAN_CHARS) + "".join(DIGIT_MAPPING)
    plain = "".join(ARABIC_TO_PERSIAN_CHARS.values()) + "".join(DIGIT_MAPPING.values())
    signs = "\u200c\u0640\u0670 -_/\\.,:;()[]&'\"،؛«»" + "".join(map(chr, range(0x064B, 0x0653)))
    return func.lower(func.translate(func.coalesce(column, ""), letters + signs, plain))


def has_words(text: str, *columns: Any) -> ColumnElement[bool]:
    """Every word of the text stands in one of the columns, a part of a word included."""
    return and_(
        *(or_(*(folded(column).contains(word, autoescape=True) for column in columns)) for word in search_words(text))
    )


def search_words(text: str) -> list[str]:
    return [word for word in (squeezed(part) for part in re.split(r"[\s\u200c]+", text)) if word][:8]
