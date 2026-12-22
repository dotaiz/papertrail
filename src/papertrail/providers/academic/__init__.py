"""Registry of academic data providers."""

from __future__ import annotations

from papertrail.core.config import Settings
from papertrail.core.http import HttpClient
from papertrail.providers.academic.arxiv import ArxivProvider
from papertrail.providers.academic.base import AcademicProvider, SearchFilters
from papertrail.providers.academic.crossref import CrossrefProvider
from papertrail.providers.academic.europepmc import EuropePMCProvider
from papertrail.providers.academic.openalex import OpenAlexProvider
from papertrail.providers.academic.semanticscholar import SemanticScholarProvider

PROVIDER_CLASSES: dict[str, type[AcademicProvider]] = {
    cls.name: cls
    for cls in (
        OpenAlexProvider,
        CrossrefProvider,
        ArxivProvider,
        EuropePMCProvider,
        SemanticScholarProvider,
    )
}


def build_providers(settings: Settings, http: HttpClient) -> dict[str, AcademicProvider]:
    """Instantiate every provider enabled in the settings."""
    return {
        name: PROVIDER_CLASSES[name](http, settings)
        for name in settings.enabled_providers
        if name in PROVIDER_CLASSES
    }


__all__ = ["PROVIDER_CLASSES", "AcademicProvider", "SearchFilters", "build_providers"]
