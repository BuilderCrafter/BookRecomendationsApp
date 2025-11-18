from database.data_seeder.cleaning_utils import fix_mojibake # noqa

def publisher_clean(publisher: str) -> str:
    """
    Cleaning step for publishers.
    - Strip leading/trailing whitespace
    - Fix Mojibake characters (corrupt non Unicode chars)
    """
    if not isinstance(publisher, str):
        return publisher

    # Strip leading/trailing whitespaces
    publisher = publisher.strip()

    # Mojibake fix
    publisher = fix_mojibake(publisher)

    return publisher
