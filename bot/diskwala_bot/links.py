"""Parsing of the link forms the DiskWala app supports.

Observed from the APK manifest / decompiled intent handling and from the live
website (evidence: docs/deep-link-analysis.md, docs/RE_SUMMARY.md):

* ``https://www.diskwala.com/app|<creator>|<playlist>/<24-hex-id>``
* ``diskwala://app|<creator>|<playlist>/<24-hex-id>``
* ``https://www.diskwala.com/c/<short-code>`` (server route for short links)
* ``https://dskw.us/<short-code>`` (short link domain)

Any other text is treated as a generic URL and handed to the video downloader.
"""

import re
from dataclasses import dataclass

# Candidates for URL tokens inside free text.
URL_TOKEN_RE = re.compile(r"\b(?:https?|diskwala)://[^\s]+", re.IGNORECASE)

# https?://(www.)?diskwala.com/(app|creator|playlist)/<24 hex>
DISKWALA_APP_RE = re.compile(
    r"^https?://(?:www\.)?diskwala\.com/(app|creator|playlist)/([0-9a-fA-F]{24})/?(?:[?#].*)?$"
)
# diskwala://(app|creator|playlist)/<24 hex>
DISKWALA_SCHEME_RE = re.compile(
    r"^diskwala://(app|creator|playlist)/([0-9a-fA-F]{24})/?(?:[?#].*)?$"
)
# https?://(www.)?diskwala.com/c/<code>
DISKWALA_SHORT_RE = re.compile(
    r"^https?://(?:www\.)?diskwala\.com/c/([A-Za-z0-9_-]{1,64})(?:[?#].*)?$"
)
# https://dskw.us/<code>
DISKWALA_DUS_RE = re.compile(r"^https?://dskw\.us/([A-Za-z0-9_-]{1,64})(?:[?#].*)?$")

# Trailing punctuation that is not part of the URL.
_TRAILING = ".,;:!?)\"'"


@dataclass
class ParsedLink:
    """A parsed link.

    Attributes:
        route: ``app``, ``creator``, ``playlist`` or ``short``.
        ident: the 24-hex id, or the short code for ``short`` links.
        url: the original URL text (canonicalized for ``diskwala://``).
        scheme: ``http``, ``https`` or ``diskwala``.
    """

    route: str
    ident: str
    url: str
    scheme: str = "http"

    @property
    def is_diskwala(self):
        return self.route in ("app", "creator", "playlist", "short")


def _strip_trailing_punct(text):
    while text and text[-1] in _TRAILING:
        text = text[:-1]
    return text


def extract_urls(text):
    """Return all URL tokens found in ``text`` (duplicates preserved)."""
    if not text:
        return []
    urls = []
    for match in URL_TOKEN_RE.finditer(text):
        urls.append(_strip_trailing_punct(match.group(0)))
    return [u for u in urls if u]


def parse_link(text):
    """Parse the first supported link found in ``text``.

    Returns a :class:`ParsedLink` or ``None`` when no supported link exists.
    Unrecognized text is not an error here; callers decide what to do.
    """
    for token in extract_urls(text):
        parsed = parse_url(token)
        if parsed is not None:
            return parsed

    # Also accept a bare "dskw.us/<code>" without a scheme.
    text = (text or "").strip()
    match = re.search(r"dskw\.us/([A-Za-z0-9_-]{1,64})", text)
    if match:
        return ParsedLink(route="short", ident=match.group(1), url=text, scheme="http")
    return None


def parse_url(url):
    """Parse a single URL, returning a :class:`ParsedLink` or ``None``."""
    if not url:
        return None

    match = DISKWALA_APP_RE.match(url)
    if match:
        return ParsedLink(route=match.group(1), ident=match.group(2), url=url, scheme="http")

    match = DISKWALA_SCHEME_RE.match(url)
    if match:
        canonical = "https://www.diskwala.com/{}/{}".format(match.group(1), match.group(2))
        return ParsedLink(route=match.group(1), ident=match.group(2), url=canonical, scheme="diskwala")

    match = DISKWALA_SHORT_RE.match(url)
    if match:
        return ParsedLink(route="short", ident=match.group(1), url=url, scheme="http")

    match = DISKWALA_DUS_RE.match(url)
    if match:
        return ParsedLink(route="short", ident=match.group(1), url=url, scheme="http")

    return None


def is_valid_id(ident):
    """True when ``ident`` looks like a 24-hex DiskWala id."""
    return bool(re.fullmatch(r"[0-9a-fA-F]{24}", ident or ""))


def is_valid_short_code(code):
    """True when ``code`` looks like a plausible short code."""
    return bool(re.fullmatch(r"[A-Za-z0-9_-]{1,64}", code or ""))
