"""
Unit tests for Persian/Arabic/Finglish character normalization.
"""


from masir_api.services.normalizer import TextNormalizer


def test_arabic_to_persian_character_mapping():
    """Verify Arabic characters (ي/ك/ة/أ/إ) are normalized to Persian equivalents."""
    raw = "كتاب آموزشي با برنامه‌نويسي پيشرفته"
    result = TextNormalizer.normalize(raw)
    assert "ک" in result
    assert "ك" not in result
    assert "ی" in result
    assert "ي" not in result


def test_persian_and_arabic_digit_conversion():
    """Verify Persian and Arabic-Indic digits convert to ASCII digits."""
    persian_digits = "سال ۱۴۰۵ ماه ۰۷ روز ۱۰"
    assert TextNormalizer.normalize_digits(persian_digits) == "سال 1405 ماه 07 روز 10"

    arabic_digits = "سنة ١٤٠٥ شهر ٠٧ يوم ١٠"
    assert TextNormalizer.normalize_digits(arabic_digits) == "سنة 1405 شهر 07 يوم 10"


def test_zwnj_normalization():
    """Verify Zero-Width Non-Joiner (نیم‌فاصله) handling and deduplication."""
    # Double ZWNJ
    double_zwnj = "برنامه‌‌نویس"
    normalized = TextNormalizer.normalize_zwnj(double_zwnj)
    assert normalized == "برنامه‌نویس"

    # Leading / trailing ZWNJ
    edge_zwnj = "‌مهندس داده‌"
    normalized = TextNormalizer.normalize_zwnj(edge_zwnj)
    assert normalized == "مهندس داده"


def test_diacritic_removal():
    """Verify Arabic/Persian harakat/tanween are stripped."""
    with_harakat = "مُهَنْدِسُ الدَّانِشْ"
    cleaned = TextNormalizer.remove_diacritics(with_harakat)
    assert cleaned == "مهندس الدانش"


def test_finglish_transliteration():
    """Verify Finglish terms map to Persian equivalents."""
    query = "karshenas data analyst"
    transliterated = TextNormalizer.transliterate_finglish(query)
    assert "کارشناس" in transliterated
    assert "داده" in transliterated


def test_full_pipeline_normalize():
    """Verify complete end-to-end normalization pipeline."""
    sample = "  تَوسِعِه‌دهَندهٔ   بَرنامه‌نِوِيسي Python ۳.۱۴  "
    normalized = TextNormalizer.normalize(sample)
    assert "توسعه دهنده" in normalized or "توسعه‌دهنده" in normalized
    assert "برنامه نویسی" in normalized or "برنامه‌نویسی" in normalized
    assert "python 3.14" in normalized
    assert "ي" not in normalized


def test_slugify():
    """Verify slug generation from Persian and English text."""
    slug_fa = TextNormalizer.slugify("مهندس داده ارشد")
    assert slug_fa == "مهندس-داده-ارشد"

    slug_mixed = TextNormalizer.slugify("Junior Data Analyst - تهران")
    assert slug_mixed == "junior-data-analyst-تهران"
