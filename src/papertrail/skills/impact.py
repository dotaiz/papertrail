"""Impact signals: how well cited a paper and its venue are.

This is deliberately separate from relevance. Relevance asks "is this paper
about my question?"; impact asks "does the field appear to rate it?". The
numbers come from OpenAlex, the level is assigned by the rules below, and no
LLM takes part. Citation data says nothing about whether a paper is correct.

Level rules (first match wins for each part; the paper gets the higher part):

Citations, when OpenAlex gives a field-normalised percentile:
  exceptional  top 1% for its field, type and year, with at least 10 citations
  high         top 10%, with at least 5 citations
  moderate     above the median, with at least 3 citations
Citations, when there is no percentile (preprints, datasets):
  high         at least 50 citations
  moderate     at least 10 citations
Otherwise a paper from this year or last is "too early" on citations and an
older one is "low".

Venue (journals, conferences and book series only; never repositories):
  high         at least 7 citations per paper over two years
  moderate     at least 2.5, or the venue is on the CWTS core source list
  low          anything else with a known citation rate
"""

from __future__ import annotations

import logging
import re

from papertrail.core.errors import PaperTrailError
from papertrail.models.paper import IMPACT_RANK, ImpactLevel, ImpactSignals, Paper
from papertrail.models.research import current_year
from papertrail.providers.academic.openalex import OpenAlexProvider

log = logging.getLogger(__name__)
_ARXIV_VERSION = re.compile(r"v\d+$")

TOP_1_MIN_CITATIONS = 10
TOP_10_MIN_CITATIONS = 5
MEDIAN_MIN_CITATIONS = 3
RAW_HIGH_CITATIONS = 50
RAW_MODERATE_CITATIONS = 10
OTHER_VERSION_MARGIN = 10  # a count this far above the ranked record's own is judged separately
VENUE_HIGH_CITEDNESS = 7.0
VENUE_MODERATE_CITEDNESS = 2.5
RECENT_YEARS = 1  # this year and last are too recent to judge by citations alone
RATED_VENUE_TYPES = {"journal", "conference", "book series"}
BATCH_SIZE = 50  # OpenAlex accepts up to 100 values in one filter
FILTER_SEPARATORS = "|,"  # OpenAlex reads these as "or" and "and" between filter values

IMPACT_LABELS: dict[ImpactLevel, str] = {
    ImpactLevel.EXCEPTIONAL: "Exceptional impact",
    ImpactLevel.HIGH: "High impact",
    ImpactLevel.MODERATE: "Moderate impact",
    ImpactLevel.LOW: "Limited impact so far",
    ImpactLevel.TOO_EARLY: "Too early to tell",
    ImpactLevel.UNKNOWN: "No impact data",
}


def _count(cites: int) -> str:
    if cites == 0:
        return "not cited"
    return "cited once" if cites == 1 else f"cited {cites} times"


def _percentile_part(
    signals: ImpactSignals, own: int, shown: int
) -> tuple[ImpactLevel | None, str]:
    """Level from the field-normalised percentile.

    ``own`` is the citation count of the record the percentile describes, and the only
    count the minimums are tested against. ``shown`` is the count displayed for the
    paper; when it differs, the text says whose count the ranking uses.
    """
    if signals.citation_percentile is None:
        return None, ""
    count = _count(own) if own == shown else f"{_count(own)} by OpenAlex's count"
    if signals.top_1_percent and own >= TOP_1_MIN_CITATIONS:
        return (
            ImpactLevel.EXCEPTIONAL,
            f"in the top 1% most cited for its field and year ({count})",
        )
    if signals.top_10_percent and own >= TOP_10_MIN_CITATIONS:
        return (
            ImpactLevel.HIGH,
            f"in the top 10% most cited for its field and year ({count})",
        )
    if signals.citation_percentile >= 50 and own >= MEDIAN_MIN_CITATIONS:
        # Never "more than 100%": the highest percentile still leaves the paper itself.
        share = min(int(signals.citation_percentile), 99)
        return ImpactLevel.MODERATE, (
            f"cited more than {share}% of comparable papers from its year ({count})"
        )
    return None, ""


def _raw_part(cites: int, beyond_ranking: bool) -> tuple[ImpactLevel | None, str]:
    """Level from the absolute count, used where no percentile describes that count."""
    if beyond_ranking:
        # Another version of the work, or another source that has counted further.
        text = (
            f"the highest citation count reported for it is {cites} "
            "(no field-normalised figure is available for that count)"
        )
    else:
        text = f"{_count(cites)} (no field-normalised figure is available)"
    if cites >= RAW_HIGH_CITATIONS:
        return ImpactLevel.HIGH, text
    if cites >= RAW_MODERATE_CITATIONS:
        return ImpactLevel.MODERATE, text
    return None, ""


def _citation_part(
    paper: Paper, signals: ImpactSignals, this_year: int
) -> tuple[ImpactLevel | None, str]:
    cites = paper.citation_count
    if cites is None:
        return None, ""
    # The percentile belongs to one OpenAlex record and is judged with that record's own
    # count, always. A merged paper can show a much higher count, from another version
    # (say, a widely cited preprint) or a source that has counted further. The percentile
    # says nothing about that count, so it is judged as an absolute number instead. The
    # level can then only rise as either count rises.
    own = signals.record_citations if signals.record_citations is not None else cites
    best = _percentile_part(signals, own, cites)
    beyond_ranking = cites >= max(2 * own, own + OTHER_VERSION_MARGIN)
    if signals.citation_percentile is None or beyond_ranking:
        raw = _raw_part(cites, beyond_ranking and signals.citation_percentile is not None)
        if raw[0] is not None and (best[0] is None or IMPACT_RANK[raw[0]] > IMPACT_RANK[best[0]]):
            best = raw
    if best[0] is not None:
        return best
    if paper.year is None:
        return None, (
            f"{_count(cites)}, but its publication year is unknown, so the count cannot be judged"
        )
    if paper.year >= this_year - RECENT_YEARS:
        return None, f"too recent to judge by citations ({_count(cites)} so far)"
    return ImpactLevel.LOW, f"{_count(cites)} since {paper.year}"


def _venue_part(signals: ImpactSignals) -> tuple[ImpactLevel | None, str]:
    if signals.venue_type not in RATED_VENUE_TYPES:
        return None, ""
    rate = signals.venue_citedness
    if rate is not None and rate >= VENUE_HIGH_CITEDNESS:
        return (
            ImpactLevel.HIGH,
            f"published in a highly cited venue ({rate:.1f} citations per paper over two years)",
        )
    if rate is not None and rate >= VENUE_MODERATE_CITEDNESS:
        return ImpactLevel.MODERATE, f"venue averages {rate:.1f} citations per paper over two years"
    if signals.venue_core_listed:
        return (
            ImpactLevel.MODERATE,
            "venue is on the CWTS core list of international scientific sources",
        )
    if rate is not None:
        return ImpactLevel.LOW, f"venue averages {rate:.1f} citations per paper over two years"
    return None, ""


def assess_impact(paper: Paper, this_year: int | None = None) -> ImpactSignals:
    """Set ``level`` and ``basis`` from the numbers already on the paper. Pure function."""
    signals = paper.impact or ImpactSignals()
    this_year = this_year or current_year()
    cite_level, cite_text = _citation_part(paper, signals, this_year)
    venue_level, venue_text = _venue_part(signals)

    levels = [level for level in (cite_level, venue_level) if level is not None]
    if levels:
        signals.level = max(levels, key=lambda level: IMPACT_RANK[level])
    elif cite_text.startswith("too recent"):
        signals.level = ImpactLevel.TOO_EARLY
    else:
        signals.level = ImpactLevel.UNKNOWN

    # Lead with the part that decided the level.
    parts = [(cite_level, cite_text), (venue_level, venue_text)]
    parts.sort(key=lambda part: -(IMPACT_RANK[part[0]] if part[0] is not None else -1))
    text = "; ".join(part for _, part in parts if part)
    if not text:
        text = "no citation or venue data is available for this record"
    signals.basis = text[0].upper() + text[1:] + "."
    from_openalex = any(
        value is not None for value in (signals.citation_percentile, signals.fwci, signals.venue_id)
    )
    signals.source = "OpenAlex" if from_openalex else (paper.citation_source or "none")
    paper.impact = signals
    return signals


def _lookup_doi(paper: Paper) -> str | None:
    """The DOI to look a paper up by. An arXiv DOI is derived for lookup only."""
    doi = paper.doi
    if not doi:
        arxiv_id = paper.identifiers.get("arxiv")
        doi = f"10.48550/arxiv.{_ARXIV_VERSION.sub('', arxiv_id)}" if arxiv_id else None
    if not doi or any(separator in doi for separator in FILTER_SEPARATORS):
        return None  # such a DOI would be read as several values in an OpenAlex filter
    return doi.lower()


async def enrich_impact(
    papers: list[Paper], provider: OpenAlexProvider | None, *, use_cache: bool = True
) -> list[str]:
    """Attach impact signals to papers, looking up what the search did not return.

    Returns limitation notes, which are empty when OpenAlex answered everything asked
    of it. A failed lookup is reported there and leaves the affected papers to be judged
    on whatever citation count another source gave them.
    """
    if not papers:
        return []
    notes: list[str] = []
    if provider is None:
        for paper in papers:
            assess_impact(paper)
        return [
            "OpenAlex was not among the sources used, so impact levels rest only on the "
            "citation counts the other sources reported, without field-normalised or venue "
            "data. Papers with no citation count show no impact data."
        ]

    # 1. Papers OpenAlex did not return in the search: look them up by DOI.
    missing: dict[str, list[Paper]] = {}
    for paper in papers:
        if paper.impact is None:
            doi = _lookup_doi(paper)
            if doi:
                missing.setdefault(doi, []).append(paper)
    out_of_allowance = False
    dois = list(missing)
    for start in range(0, len(dois), BATCH_SIZE):
        try:
            found = await provider.lookup_impact(
                dois[start : start + BATCH_SIZE], use_cache=use_cache
            )
        except PaperTrailError as exc:
            _add_note(notes, _failure_note(exc, provider))
            if getattr(exc, "kind", "") == "rate_limited":
                out_of_allowance = True  # further requests would only be refused too
                break
            continue  # one bad batch does not cost the others their data
        for doi, (signals, citations) in found.items():
            for paper in missing.get(doi, []):
                paper.impact = signals.model_copy()
                if citations is not None and (
                    paper.citation_count is None or citations > paper.citation_count
                ):
                    paper.citation_count, paper.citation_source = citations, "OpenAlex"

    # 2. Venue citation rates, one request per batch of distinct venues.
    venue_ids = sorted(
        {
            p.impact.venue_id
            for p in papers
            if p.impact and p.impact.venue_id and p.impact.venue_type in RATED_VENUE_TYPES
        }
    )
    rates: dict[str, float] = {}
    if not out_of_allowance:
        for start in range(0, len(venue_ids), BATCH_SIZE):
            try:
                rates.update(
                    await provider.lookup_venue_citedness(
                        venue_ids[start : start + BATCH_SIZE], use_cache=use_cache
                    )
                )
            except PaperTrailError as exc:
                _add_note(notes, _failure_note(exc, provider))
                if getattr(exc, "kind", "") == "rate_limited":
                    break
    for paper in papers:
        if paper.impact and paper.impact.venue_id in rates:
            paper.impact.venue_citedness = rates[paper.impact.venue_id]
        assess_impact(paper)

    unknown = sum(1 for p in papers if p.impact_level is ImpactLevel.UNKNOWN)
    if unknown and not notes:
        log.info("%d paper(s) have no OpenAlex impact data", unknown)
    return notes


def withhold_impact(paper: Paper) -> None:
    """Show no impact level for a record whose DOI failed verification.

    Citation and venue data are fetched by DOI. If the registry describes that DOI
    differently from this record, or does not know the DOI at all, the data may
    belong to a different work.
    """
    paper.impact = ImpactSignals(
        level=ImpactLevel.UNKNOWN,
        basis=(
            "Not assessed: the DOI given for this record failed verification (see the "
            "verification line), so citation and venue data found under that DOI may "
            "describe another work."
        ),
        source="none",
    )


def _add_note(notes: list[str], note: str) -> None:
    if note not in notes:
        notes.append(note)


def _failure_note(exc: PaperTrailError, provider: OpenAlexProvider) -> str:
    if getattr(exc, "kind", "") != "rate_limited":
        return f"Impact signals could not be fully retrieved from OpenAlex ({exc})."
    note = (
        "Impact signals could not be fully retrieved: OpenAlex's request allowance is "
        "used up for now (rate limit reached)."
    )
    if not provider.settings.openalex_api_key:
        note += (
            " Without a key, OpenAlex requests share a small daily allowance; setting "
            "OPENALEX_API_KEY gives PaperTrail its own."
        )
    return note
