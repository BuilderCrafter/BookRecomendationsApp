import re
from database.data_seeder.cleaning_utils import fix_mojibake # noqa


def author_clean(name: str) -> str:
    if not isinstance(name, str):
        return name

    # Strip leading/trailing whitespaces
    name = name.strip()

    # Mojibake fix
    name = fix_mojibake(name)

    # Find initials like "J.R.R." or "J.R."
    initials = re.findall(r"\b(?:[A-Z]\.){2,}", name)
    if not initials:
        title_cased = name.title()
    else:
        placeholder = "§§§§"  # any non-letter sequence that's unlikely to appear

        name_preserved = name
        for ini in initials:
            name_preserved = name_preserved.replace(ini, placeholder, 1)

        title_cased = name_preserved.title()

        for ini in initials:
            title_cased = title_cased.replace(placeholder, ini, 1)

    # Fix common small words ("van", "von", "de")
    lowers = {"von", "van", "de", "du", "del", "la", "le"}
    parts = []
    for word in title_cased.split():
        lw = word.lower()
        parts.append(lw if lw in lowers else word)

    return " ".join(parts)