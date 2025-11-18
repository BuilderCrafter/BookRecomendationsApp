from database.data_seeder.cleaning_utils import fix_mojibake # noqa
from database.data_seeder.cleaning_utils import is_all_caps, smart_title_case # noqa

def title_clean(title: str) -> str:
    """
    Cleaning steps for titles.
    - Strip leading/trailing whitespace
    - Fix Mojibake characters (corrupt non Unicode chars)
    - Remove Hardcover/Paperback descriptors
    - Smart capitalization
    """
    if not isinstance(title, str):
        return title

    # Strip leading/trailing whitespaces
    title = title.strip()

    # Mojibake fix
    title = fix_mojibake(title)

    # Remove Hardcover/Paperback descriptors
    if " (Hardcover)" in title:
        title = title.replace(" (Hardcover)", "")
    if " (Paperback)" in title:
        title = title.replace(" (Paperback)", "")

    # Smart capitalization
    if is_all_caps(title):
        title = smart_title_case(title)

    return title
