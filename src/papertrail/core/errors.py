"""Exception types shared across PaperTrail."""

from __future__ import annotations


class PaperTrailError(Exception):
    """Base class for all expected PaperTrail failures."""


class ConfigError(PaperTrailError):
    """Configuration is missing or invalid."""


class UntrustedSourceError(PaperTrailError):
    """A request targeted a host that is not on the trusted allowlist."""


class ProviderError(PaperTrailError):
    """An academic data provider failed.

    ``kind`` is one of: rate_limited, timeout, http_error, network, malformed.
    """

    def __init__(self, provider: str, kind: str, message: str) -> None:
        super().__init__(f"{provider}: {message}")
        self.provider = provider
        self.kind = kind
        self.message = message


class LLMError(PaperTrailError):
    """An LLM call failed.

    ``kind`` is one of: auth, model (the model does not exist), rate_limited, timeout,
    network, refusal, truncated, invalid_output, api.
    """

    def __init__(self, kind: str, message: str) -> None:
        super().__init__(message)
        self.kind = kind
        self.message = message
