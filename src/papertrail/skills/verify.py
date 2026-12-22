"""Skill: citation verification.

Input:  the selected papers.
Output: each paper gets a Verification (status, checks performed, issues found).
        DOIs are checked against Crossref (the registration agency for most
        scholarly DOIs) in batches. DOIs Crossref does not know are looked up in
        DataCite (which registers arXiv, Zenodo and many thesis DOIs), and
        failing that, checked for existence with the DOI Foundation's resolver.
Failure handling: if a registry cannot be reached, or answers with something
that cannot be read, the affected papers stay "unverified" with the reason
recorded. Verification never invents or edits bibliographic metadata; it only
confirms, flags, or adds retraction notices.

What is checked is the record shown. Another version of the work that was
associated by title (see ``skills/dedupe.py``) is not evidence about this
record's DOI, and is not counted as such.
"""

from __future__ import annotations

import logging
from urllib.parse import quote

from papertrail.core.errors import PaperTrailError
from papertrail.core.http import HttpClient
from papertrail.core.text import clean_text, normalize_title, title_similarity
from papertrail.models.paper import (
    Author,
    Paper,
    PublicationType,
    Verification,
    VerificationStatus,
)
from papertrail.providers.academic.crossref import CrossrefProvider

log = logging.getLogger(__name__)

BATCH_SIZE = 20
TITLE_MATCH_THRESHOLD = 0.6
DOI_HANDLE_API = "https://doi.org/api/handles/"
DATACITE_API = "https://api.datacite.org/dois/"


def _same_person(a: str, b: str) -> bool:
    """Loose name match: registries order and abbreviate names differently."""
    tokens_a = {t for t in normalize_title(a).split() if len(t) > 1}
    tokens_b = {t for t in normalize_title(b).split() if len(t) > 1}
    if tokens_a & tokens_b or not tokens_a or not tokens_b:
        return True
    # One source may give a name in its own script and another romanise it
    # (张伟 / Wei Zhang). Spelling cannot settle that, so it is not called a mismatch.
    return all(t.isascii() for t in tokens_a) != all(t.isascii() for t in tokens_b)


def compare_with_registry(paper: Paper, registry: Paper, agency: str = "Crossref") -> Verification:
    """Compare a retrieved paper with the registry record for its DOI.

    A different title or publication year is a conflict, with one exception: a
    preprint DOI that is older than the record's year means the record describes
    the later published version, which is "partially verified". A differently
    recorded first author also only lowers the result to "partially verified",
    because name conventions vary too much between registries to treat it as an error.
    """
    result = Verification(checks=[f"DOI found in {agency} registry"])
    if title_similarity(paper.title, registry.title) < TITLE_MATCH_THRESHOLD:
        result.status = VerificationStatus.CONFLICT
        result.issues.append(
            f"Title differs from the {agency} record for this DOI: {registry.title!r}"
        )
        return result
    result.checks.append("Title matches registry record")
    result.status = VerificationStatus.VERIFIED
    if paper.year and registry.year and abs(paper.year - registry.year) > 1:
        if registry.year < paper.year and _is_preprint_record(registry, agency):
            # The DOI names an earlier preprint; the record describes the later publication.
            result.status = VerificationStatus.PARTIAL
            result.issues.append(
                f"The DOI identifies an earlier preprint version ({registry.year}); this record "
                f"gives {paper.year}, probably the year of the later published version"
            )
        else:
            result.status = VerificationStatus.CONFLICT
            result.issues.append(
                f"Publication year differs from {agency} ({paper.year} here, {registry.year} there)"
            )
    elif paper.year and registry.year:
        result.checks.append("Publication year matches registry record")
    if (
        paper.authors
        and registry.authors
        and not _same_person(paper.authors[0].name, registry.authors[0].name)
    ):
        result.issues.append(f"First author is recorded differently in {agency}")
        if result.status is VerificationStatus.VERIFIED:
            result.status = VerificationStatus.PARTIAL
    return result


def _is_preprint_record(registry: Paper, agency: str) -> bool:
    """DataCite registers repository deposits (arXiv, Zenodo); Crossref marks posted content."""
    return agency == "DataCite" or registry.publication_type is PublicationType.PREPRINT


async def _datacite_record(http: HttpClient, doi: str, use_cache: bool) -> Paper | None:
    """The DataCite registry record for a DOI, reduced to the fields we compare."""
    try:
        status, data = await http.get_json(
            "datacite",
            DATACITE_API + quote(doi, safe="/"),
            use_cache=use_cache,
            ok_statuses=(200, 404),
        )
    except PaperTrailError:
        return None
    record = data.get("data") if isinstance(data, dict) else None
    attributes = record.get("attributes") if isinstance(record, dict) else None
    if status != 200 or not isinstance(attributes, dict):
        return None
    titles = attributes.get("titles")
    first_title = titles[0] if isinstance(titles, list) and titles else None
    title = clean_text(first_title.get("title")) if isinstance(first_title, dict) else None
    if not title:
        return None
    year = attributes.get("publicationYear")
    creators = attributes.get("creators")
    first = creators[0] if isinstance(creators, list) and creators else None
    first = first if isinstance(first, dict) else {}
    name = clean_text(first.get("name") or first.get("familyName"))
    return Paper(
        key=f"doi:{doi}",
        title=title,
        year=year if isinstance(year, int) else None,
        authors=[Author(name=name)] if name else [],
        doi=doi,
    )


async def _doi_resolves(http: HttpClient, doi: str, use_cache: bool) -> bool | None:
    """True/False if the DOI Foundation knows the DOI; None if the check failed."""
    try:
        status, data = await http.get_json(
            "doi.org",
            DOI_HANDLE_API + quote(doi, safe="/"),
            use_cache=use_cache,
            ok_statuses=(200, 404),
        )
    except PaperTrailError:
        return None
    if status == 404:
        return False
    return isinstance(data, dict) and data.get("responseCode") == 1


async def verify_papers(
    papers: list[Paper],
    crossref: CrossrefProvider | None,
    http: HttpClient,
    *,
    use_cache: bool = True,
) -> list[str]:
    """Verify papers in place. Returns limitation notes for the search log."""
    limitations: list[str] = []
    with_doi = [p for p in papers if p.doi]

    registry: dict[str, Paper] = {}
    crossref_failed = crossref is None
    if crossref is not None:
        dois = sorted({p.doi for p in with_doi if p.doi and not _from_crossref(p)})
        for start in range(0, len(dois), BATCH_SIZE):
            try:
                registry.update(
                    await crossref.lookup_dois(
                        dois[start : start + BATCH_SIZE], use_cache=use_cache
                    )
                )
            except PaperTrailError as exc:
                crossref_failed = True
                limitations.append(f"Crossref DOI verification was incomplete: {exc}")
                break

    unreadable = 0
    for paper in papers:
        try:
            paper.verification = await _verify_one(
                paper, registry, crossref_failed, http, use_cache
            )
        except Exception:  # noqa: BLE001 - one odd registry answer must not end the session
            log.exception("unexpected error while verifying a paper")
            unreadable += 1
            paper.verification = Verification(
                status=VerificationStatus.UNVERIFIED,
                issues=["The registry's answer for this DOI could not be read, so it is unchecked"],
            )
        if paper.is_retracted:
            paper.add_flag("RETRACTED: at least one source marks this work as retracted")
    if unreadable:
        limitations.append(
            f"{unreadable} paper(s) could not be verified because a registry answered in an "
            "unexpected form."
        )
    return limitations


def _from_crossref(paper: Paper) -> bool:
    """True if Crossref itself returned the record for the DOI this entry shows."""
    if "crossref" not in paper.own_sources:
        return False
    registry_dois = [v.doi for v in paper.versions if v.provider == "crossref"]
    return not registry_dois or paper.doi in registry_dois


async def _verify_one(
    paper: Paper,
    registry: dict[str, Paper],
    crossref_failed: bool,
    http: HttpClient,
    use_cache: bool,
) -> Verification:
    if not paper.doi:
        return _verify_without_doi(paper)

    if _from_crossref(paper):
        verification = Verification(
            status=VerificationStatus.VERIFIED,
            checks=["Record retrieved directly from Crossref, the DOI registration agency"],
        )
    elif paper.doi in registry:
        record = registry[paper.doi]
        verification = compare_with_registry(paper, record)
        if record.is_retracted:
            paper.is_retracted = True
        for flag in record.flags:
            paper.add_flag(flag)
    elif (datacite := await _datacite_record(http, paper.doi, use_cache)) is not None:
        verification = compare_with_registry(paper, datacite, agency="DataCite")
    else:
        resolves = await _doi_resolves(http, paper.doi, use_cache)
        if resolves:
            verification = Verification(
                status=VerificationStatus.PARTIAL,
                checks=["DOI is registered (doi.org)"],
                issues=[
                    "DOI is not in Crossref or DataCite, so its metadata was not cross-checked"
                    if not crossref_failed
                    else "Crossref was unreachable, so metadata was not cross-checked"
                ],
            )
        elif resolves is False:
            verification = Verification(
                status=VerificationStatus.CONFLICT,
                issues=["DOI is not registered with the DOI Foundation; treat with caution"],
            )
        else:
            verification = Verification(
                status=VerificationStatus.UNVERIFIED,
                issues=["DOI could not be checked (registry unreachable)"],
            )
    holders = paper.own_sources
    if len(holders) > 1:
        verification.checks.append(
            f"Listed under the same identifier by {len(holders)} sources: {', '.join(holders)}"
        )
    return verification


def _verify_without_doi(paper: Paper) -> Verification:
    """No DOI: the best available evidence is the record in a repository of record."""
    holders = paper.own_sources
    if "arxiv" in holders and paper.identifiers.get("arxiv"):
        return Verification(
            status=VerificationStatus.VERIFIED,
            checks=["Record retrieved directly from arXiv, the repository of record"],
        )
    if "europepmc" in holders and paper.identifiers.get("pmid"):
        return Verification(
            status=VerificationStatus.VERIFIED,
            checks=["PubMed record retrieved via Europe PMC"],
        )
    if len(holders) > 1:
        return Verification(
            status=VerificationStatus.PARTIAL,
            checks=[
                f"Listed under the same identifier by {len(holders)} sources: {', '.join(holders)}"
            ],
            issues=["No DOI available to verify against a registry"],
        )
    return Verification(
        status=VerificationStatus.UNVERIFIED,
        issues=["No DOI or repository identifier available to verify against a registry"],
    )
