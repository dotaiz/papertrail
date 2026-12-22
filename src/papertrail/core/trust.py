"""Explicit allowlist of external hosts PaperTrail is allowed to contact.

Every outbound academic request goes through ``assert_trusted``. Adding a new
provider means adding its official API host here, in a reviewed code change.
LLM traffic goes through the official OpenAI and Anthropic SDKs and is not
routed through this module.
"""

from __future__ import annotations

from urllib.parse import urlsplit

from papertrail.core.errors import UntrustedSourceError

# host -> what it is and why we trust it
TRUSTED_HOSTS: dict[str, str] = {
    "api.openalex.org": "OpenAlex official REST API",
    "api.crossref.org": "Crossref official REST API",
    "export.arxiv.org": "arXiv official API host",
    "www.ebi.ac.uk": "Europe PMC official REST API (EMBL-EBI)",
    "api.semanticscholar.org": "Semantic Scholar official Academic Graph API",
    "api.datacite.org": "DataCite official REST API (DOI registry for arXiv, Zenodo, theses)",
    "doi.org": "DOI Foundation handle resolver API",
}


def assert_trusted(url: str) -> None:
    """Raise unless ``url`` is HTTPS and points at an allowlisted host.

    A URL with a user name, a port, or a character no URL should contain is refused
    as well: none of PaperTrail's own requests has one, so one that does was not
    built the way it should have been.
    """
    if any(ch.isspace() or ord(ch) < 0x20 or ch == "\\" for ch in url):
        raise UntrustedSourceError("Refusing a request URL that contains spaces or a backslash")
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
        port = parts.port
    except ValueError as exc:
        raise UntrustedSourceError("Refusing a malformed request URL") from exc
    if parts.scheme != "https":
        raise UntrustedSourceError(f"Refusing non-HTTPS request to {host or url!r}")
    if host not in TRUSTED_HOSTS:
        raise UntrustedSourceError(f"Host {host!r} is not on the trusted source allowlist")
    if "@" in parts.netloc or port not in (None, 443):
        raise UntrustedSourceError(f"Refusing a request to {host!r} with a user name or a port")
