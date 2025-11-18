import re

MOJIBAKE_MAP = {
    # German characters
    "Ã?Â¶": "ö",
    "Ã?Â¤": "ä",
    "Ã?Â¼": "ü",
    "Ã¼": "ü",
    "Ã?ÂŸ": "ß",
    "Ã?Â–": "Ö",
    "Ã?Â„": "Ä",
    "Ã?Âœ": "Ü",
    "Ã?Â?": "ß",

    # Spanish/French characters
    "Ã?Â ": "à ",
    "Ã?Â\xa0": "à ",
    "Ã\xa0": "à",
    "Ã?Âª": "ê",
    "Ã?Â¨": "è",
    "ã?Â©": "é",
    "Ã?Â©": "é",
    "ã©": "é",
    "Ã¨": "è",
    "Â¨": "è",
    "Ã©": "é",
    "ã³": "ó",
    "Ã³": "ó",
    "Ã":  "í",
    "Ã\xad": "í",
    "Ã¯": "ï",
    "Ã?Â§": "ç",
    "ã?Âº": "ú",
    "Ã?Âº": "ú",
    "Ã?Â±": "ñ",

}

# Order Mojibake characters by length
ORDERED_MOJIBAKE = sorted(
    MOJIBAKE_MAP.items(),
    key=lambda kv: len(kv[0]),
    reverse=True,
)

def fix_mojibake(value: str):
    """ Replace known mojibake sequences with the correct German/French/Spanish characters. """
    if not isinstance(value, str):
        return value

    for bad, good in ORDERED_MOJIBAKE:
        if bad in value:
            value = value.replace(bad, good)

    return value

SMALL_WORDS = {
    # English
    "a", "an", "the", "and", "but", "or", "nor", "for", "so", "yet",
    "as", "at", "by", "for", "in", "of", "on", "per", "to", "up", "via", "vs",
    # German
    "der", "die", "das", "ein", "eine", "eines", "einen", "einem", "einer",
    "und", "im", "am", "vom", "zum", "zur", "von", "aus", "mit",
    # French
    "le", "la", "les", "un", "une", "des", "du", "de", "d", "aux", "au", "en", "sur", "dans", "pour", "par",
    # Spanish / Portuguese
    "el", "la", "los", "las", "un", "una", "unos", "unas",
    "y", "o", "de", "del", "por", "para", "con", "sin", "en",
    # Italian / misc
    "il", "lo", "gli", "i", "l", "di", "dei", "degli", "delle",
}

BIG_WORDS = {
    "jfk","lbj", "usa", "uk", "eu",
}

def is_all_caps(text: str) -> bool:
    """ True if all alphabetic characters in text are uppercase and there is at least one letter. """
    if not isinstance(text, str):
        return False

    # Remove numbers from words
    letters = [ch for ch in text if ch.isalpha()]

    return bool(letters) and all(ch.isupper() for ch in letters)


def _smart_word_case(word: str, is_first: bool) -> str:
    """
    Capitalize a single word intelligently:
    - First segment gets Capitalized
    - Handle apostrophes: can't, I'll, world's
    - Keep common contraction tails ('s, 't, 'll, 're, 've, 'd, 'm) lowercase
    """
    if not word:
        return word

    # Get the base in lowercase
    parts = re.split(r"(')", word)  # keep apostrophes
    out = []

    for i, part in enumerate(parts):
        if part == "'":
            out.append(part)
            continue
        if part == "":
            continue

        if i == 0:
            # First chunk: capitalize first letter
            out.append(part[0].upper() + part[1:])
        else:
            # Contraction tails we keep lowercase: 's, 't, 'll, 're, 've, 'd, 'm
            if part in {"s", "t", "ll", "re", "ve", "d", "m"}:
                out.append(part)
            else:
                out.append(part[0].upper() + part[1:])

    return "".join(out)

def looks_like_initials(core_lower: str) -> bool:
    """
    Treat things like A.K.A., C.G.JUNG, J.F.K. as initials.
    - must contain at least two dots
    - only letters and dots (no digits, etc.)
    """
    if "." not in core_lower:
        return False
    if core_lower.count(".") < 2:
        return False
    return all(ch.isalpha() or ch == "." for ch in core_lower)


def smart_title_case(text: str) -> str:
    """
    Apply title casing with:
    - small words kept lowercase (except at start or after strong punctuation)
    - apostrophe handling for can't, I'll,...
    """
    if not isinstance(text, str):
        return text

    # Work in lowercase, then selectively capitalize
    lower = text.lower()

    # Split on whitespace but keep the spaces as tokens
    tokens = re.split(r"(\s+)", lower)

    result = []
    start_of_title = True
    prev_ended_with_punct = False

    for token in tokens:
        # Whitespace – keep as is
        if token.isspace() or token == "":
            result.append(token)
            continue

        # Separate trailing punctuation for logic (.,:;!?)
        m = re.match(r"^(.+?)([.:;!?]+)?$", token)
        if m:
            base = m.group(1)
            trailing_punct = m.group(2) or ""
        else:
            base = token
            trailing_punct = ""

        base_stripped = base  # base is already lowercase

        # Decide if this should be treated as a "small word"
        lower_base = base_stripped
        is_small = lower_base in SMALL_WORDS

        core_lower = lower_base

        if core_lower in BIG_WORDS:
            # e.g. JFK, LBJ
            new_base = core_lower.upper()

        elif looks_like_initials(core_lower):
            # e.g. A.K.A., C.G.JUNG
            new_base = core_lower.upper()

        # Small words: keep lowercased unless first or after strong punctuation
        elif is_small and not (start_of_title or prev_ended_with_punct):
            new_base = lower_base

        # Normal word: capitalize intelligently (handles can't, I'll, etc.)
        else:
            new_base = _smart_word_case(
                lower_base,
                is_first=start_of_title or prev_ended_with_punct,
            )

        new_token = new_base + trailing_punct
        result.append(new_token)

        # Update flags
        start_of_title = False
        prev_ended_with_punct = trailing_punct != "" and trailing_punct[-1] in ".:;!?"

    return "".join(result)