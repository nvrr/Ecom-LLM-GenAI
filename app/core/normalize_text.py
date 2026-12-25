def normalize_text(value: str) -> str:
    """Normalize text for consistent case-insensitive matching."""
    return value.strip().casefold()