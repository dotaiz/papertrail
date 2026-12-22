"""Skill: citation export (BibTeX, CSV, JSON) and reference formatting.

Input:  a ResearchReport.
Output: text in the requested format. Every exported citation carries the DOI
        and/or URL that leads back to the original publication.
Failure handling: pure functions; missing fields are left out, never invented.
"""

from __future__ import annotations

import csv
import io
import re
import unicodedata

from papertrail.core.text import doi_url
from papertrail.models.paper import Paper, PublicationType
from papertrail.models.research import ResearchReport

EXPORT_FORMATS = ("markdown", "json", "csv", "bibtex")
FILE_EXTENSIONS = {"markdown": "md", "json": "json", "csv": "csv", "bibtex": "bib"}
MEDIA_TYPES = {
    "markdown": "text/markdown",
    "json": "application/json",
    "csv": "text/csv",
    "bibtex": "application/x-bibtex",
}

# BibTeX counts braces to find where a field ends, and "\}" still counts as one. A brace
# from a record is therefore written as a command that prints one; the "{}" each of
# these carries is a matched pair, so a value can never close its own field.
_BIBTEX_ESCAPES = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\textbraceleft{}",
    "}": r"\textbraceright{}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}
_ARXIV_ID_RE = re.compile(r"[A-Za-z0-9.\-]+(?:/[0-9]+)?(?:v[0-9]+)?")
_BIBTEX_TYPES = {
    PublicationType.JOURNAL_ARTICLE: "article",
    PublicationType.REVIEW: "article",
    PublicationType.CONFERENCE_PAPER: "inproceedings",
    PublicationType.BOOK: "book",
    PublicationType.BOOK_CHAPTER: "incollection",
    PublicationType.THESIS: "phdthesis",
    PublicationType.REPORT: "techreport",
}
_TITLE_STOPWORDS = {"a", "an", "the", "on", "of", "for", "in", "to", "and", "towards", "toward"}


def _ascii(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if ord(ch) < 128)


def bibtex_escape(value: str) -> str:
    return "".join(_BIBTEX_ESCAPES.get(ch, ch) for ch in value)


def _bibtex_verbatim(value: str | None) -> str | None:
    """A DOI or link, which BibTeX styles print as given, or None if it is unsafe as given.

    The Paper model only lets through DOIs and links without braces or backslashes
    (see core/text.py). This is the same test once more, at the place it matters.
    """
    if not value or any(ch in value for ch in "{}\\") or not value.isprintable():
        return None
    return value


def _bibtex_comment(value: str) -> str:
    """Text for a comment line. BibTeX reads an entry wherever it meets an "@"."""
    return " ".join(value.split()).replace("@", "(at)")


def bibtex_key(paper: Paper, taken: set[str]) -> str:
    surname = re.sub(r"[^a-z]", "", _ascii(paper.first_author_surname or "anon").lower()) or "anon"
    words = [
        w
        for w in re.findall(r"[a-z0-9]+", _ascii(paper.title).lower())
        if w not in _TITLE_STOPWORDS
    ]
    base = f"{surname}{paper.year or 'nd'}{words[0] if words else 'untitled'}"
    key, suffix = base, ord("a")
    while key in taken:
        key = f"{base}{chr(suffix)}"
        suffix += 1
    taken.add(key)
    return key


def to_bibtex(report: ResearchReport) -> str:
    taken: set[str] = set()
    entries = []
    for paper in report.papers:
        entry_type = _BIBTEX_TYPES.get(paper.publication_type, "misc")
        if entry_type == "phdthesis":
            venue_field = "school"
        elif entry_type == "techreport":
            venue_field = "institution"
        elif entry_type in {"inproceedings", "incollection"}:
            venue_field = "booktitle"
        elif entry_type == "article":
            venue_field = "journal"
        else:
            venue_field = "howpublished"
        fields: list[tuple[str, str | None]] = [
            ("title", "{" + bibtex_escape(paper.title) + "}"),
            ("author", " and ".join(bibtex_escape(a.name) for a in paper.authors) or None),
            ("year", str(paper.year) if paper.year else None),
            (venue_field, bibtex_escape(paper.venue) if paper.venue else None),
            ("doi", _bibtex_verbatim(paper.doi)),
            ("url", _bibtex_verbatim(paper.url or paper.open_access_url)),
        ]
        arxiv_id = paper.identifiers.get("arxiv") or ""
        if _ARXIV_ID_RE.fullmatch(arxiv_id):
            fields += [("eprint", arxiv_id), ("archiveprefix", "arXiv")]
        if paper.is_retracted:
            fields.append(("note", "RETRACTED"))
        body = ",\n".join(f"  {name} = {{{value}}}" for name, value in fields if value)
        entries.append(f"@{entry_type}{{{bibtex_key(paper, taken)},\n{body}\n}}")
    header = (
        f"% PaperTrail export: {_bibtex_comment(report.request.topic)}\n"
        f"% Generated {_bibtex_comment(report.created_at)}. Metadata comes from the academic "
        "sources listed in\n"
        "% each record's DOI/URL; verify entries before submission.\n\n"
    )
    return header + "\n\n".join(entries) + "\n"


CSV_COLUMNS = [
    "ref",
    "relevance_score",
    "relevance_band",
    "title",
    "authors",
    "year",
    "venue",
    "publication_type",
    "peer_review_status",
    "doi",
    "url",
    "open_access_url",
    "is_open_access",
    "citation_count",
    "citation_source",
    "impact_level",
    "impact_basis",
    "citation_percentile",
    "field_weighted_citation_impact",
    "venue_citation_rate_2yr",
    "venue_on_cwts_core_list",
    "sources",
    "verification_status",
    "evidence_level",
    "is_retracted",
    "outside_requested_window",
    "topic_alignment_40",
    "question_alignment_30",
    "method_domain_20",
    "scope_alignment_10",
    "scoring_method",
    "scoring_confidence",
    "why_relevant",
    "summary",
    "key_findings",
    "methodology",
    "limitations",
    "flags",
]


def _csv_safe(value: object) -> object:
    """Neutralise spreadsheet formula injection from external text.

    A cell that starts with =, +, - or @ is read as a formula by spreadsheet
    programs. So is one that hides the sign behind leading spaces, or writes it as
    a full-width character, in some of them. All get a leading apostrophe.
    """
    if not isinstance(value, str):
        return value
    first = unicodedata.normalize("NFKC", value.lstrip()[:1])[:1]
    if first in ("=", "+", "-", "@") or value[:1] in ("\t", "\r", "\n"):
        return "'" + value
    return value


def _blank(value: object) -> object:
    return "" if value is None else value


def to_csv(report: ResearchReport) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=CSV_COLUMNS, lineterminator="\n")
    writer.writeheader()
    for paper in report.papers:
        rel, ana, imp = paper.relevance, paper.analysis, paper.impact
        row: dict[str, object] = {
            "ref": paper.ref,
            "relevance_score": rel.total if rel else "",
            "relevance_band": rel.band.value if rel else "",
            "title": paper.title,
            "authors": "; ".join(a.name for a in paper.authors),
            "year": paper.year or "",
            "venue": paper.venue or "",
            "publication_type": paper.publication_type.value,
            "peer_review_status": paper.peer_review_status.value,
            "doi": paper.doi or "",
            "url": paper.url or "",
            "open_access_url": paper.open_access_url or "",
            "is_open_access": "" if paper.is_open_access is None else paper.is_open_access,
            "citation_count": "" if paper.citation_count is None else paper.citation_count,
            "citation_source": paper.citation_source or "",
            "impact_level": paper.impact_level.value,
            "impact_basis": imp.basis if imp else "",
            "citation_percentile": _blank(imp.citation_percentile if imp else None),
            "field_weighted_citation_impact": _blank(imp.fwci if imp else None),
            "venue_citation_rate_2yr": _blank(imp.venue_citedness if imp else None),
            "venue_on_cwts_core_list": _blank(imp.venue_core_listed if imp else None),
            "sources": "; ".join(paper.sources),
            "verification_status": paper.verification.status.value,
            "evidence_level": paper.evidence_level.value,
            "is_retracted": bool(paper.is_retracted),
            "outside_requested_window": paper.outside_window,
            "topic_alignment_40": rel.topic_alignment if rel else "",
            "question_alignment_30": rel.question_alignment if rel else "",
            "method_domain_20": rel.method_domain if rel else "",
            "scope_alignment_10": rel.scope_alignment if rel else "",
            "scoring_method": rel.method if rel else "",
            "scoring_confidence": rel.confidence if rel else "",
            "why_relevant": rel.explanation if rel else "",
            "summary": ana.summary if ana else "",
            "key_findings": " | ".join(ana.key_findings) if ana else "",
            "methodology": (ana.methodology or "") if ana else "",
            "limitations": (ana.limitations or "") if ana else "",
            "flags": " | ".join(paper.flags),
        }
        writer.writerow({name: _csv_safe(value) for name, value in row.items()})
    return buffer.getvalue()


def to_json(report: ResearchReport) -> str:
    return report.model_dump_json(indent=2)


def format_authors(paper: Paper, limit: int = 6) -> str:
    names = [a.name for a in paper.authors]
    if not names:
        return "Unknown author"
    if len(names) > limit:
        return ", ".join(names[:limit]) + ", et al."
    return ", ".join(names)


def reference_link(paper: Paper) -> str | None:
    """Where a reference leads: the DOI resolver if there is a DOI, else the record's page."""
    return doi_url(paper.doi) if paper.doi else paper.url


def format_reference(paper: Paper, *, link: bool = True) -> str:
    """Plain-text reference built only from retrieved metadata."""
    parts = [f"{format_authors(paper)} ({paper.year or 'n.d.'}). {paper.title.rstrip('.')}."]
    if paper.venue:
        parts.append(f"{paper.venue}.")
    target = reference_link(paper) if link else None
    if target:
        parts.append(target)
    if paper.is_retracted:
        parts.append("[RETRACTED]")
    return " ".join(parts)


def export_report(report: ResearchReport, fmt: str) -> str:
    """Render ``report`` in one of EXPORT_FORMATS."""
    if fmt == "json":
        return to_json(report)
    if fmt == "csv":
        return to_csv(report)
    if fmt == "bibtex":
        return to_bibtex(report)
    if fmt == "markdown":
        from papertrail.skills.report import render_markdown

        return render_markdown(report)
    raise ValueError(f"Unknown export format {fmt!r}. Choose from: {', '.join(EXPORT_FORMATS)}")
