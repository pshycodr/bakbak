"""Optional transcript signature appending helper for the Labs tab."""

from constants.settings import settings


def append_signature(
    text: str,
    *,
    enabled: bool | None = None,
    signature: str | None = None,
    place: str | None = None,
) -> str:
    """Append the configured signature to non-empty transcript text.

    Runs after formatting, transliteration, and custom post-processing so the
    user's signature is never altered by earlier stages. Returns ``text``
    unchanged when the feature is disabled, the transcript is empty, or the
    trimmed signature text is empty.
    """
    if not text or not text.strip():
        return text

    is_enabled = settings.signature_enabled if enabled is None else enabled
    if not is_enabled:
        return text

    sig = (settings.signature_text if signature is None else signature).strip()
    if not sig:
        return text

    placement = settings.signature_place if place is None else place
    base = text.rstrip()
    if placement == "same_line":
        return f"{base} {sig}"
    return f"{base}\n{sig}"
