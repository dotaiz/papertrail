"""Skill: report generation.

Input:  a ResearchReport.
Output: a structured, cited Markdown report: search record, top papers, results
        by year (newest first), literature synthesis, and a reference list.
Failure handling: pure function. Missing information is printed as unavailable,
never filled in.
"""

from __future__ import annotations

from papertrail.models.paper import EvidenceLevel, Paper
from papertrail.models.research import CitedPoint, ResearchReport, SearchLog
from papertrail.skills.export import format_authors, format_reference
from papertrail.skills.gaps import GAP_CAVEAT
from papertrail.skills.impact import IMPACT_LABELS

_BASIS_LABEL = {
    "reported": "reported by authors",
    "synthesized": "synthesized across papers",
    "inferred": "inferred by PaperTrail",
}
_EVIDENCE_TEXT = {
    EvidenceLevel.METADATA_ONLY: "Metadata only; no abstract was available, so nothing was summarized.",
    EvidenceLevel.ABSTRACT: "Abstract available; full text not reviewed.",
    EvidenceLevel.FULL_TEXT: "Full text reviewed.",
}


def _md(text: str) -> str:
    """Escape the few characters that would break Markdown structure in external text."""
    return text.replace("|", "\\|").replace("<", "&lt;").replace(">", "&gt;").replace("\n", " ")


def _older(paper: Paper) -> str:
    """Marks a background work in a list that otherwise holds papers from the year range."""
    return ", older work outside the requested year range" if paper.outside_window else ""


def _cite(refs: list[int]) -> str:
    return f" [{', '.join(str(r) for r in refs)}]" if refs else ""


def _points(points: list[CitedPoint], show_basis: bool = True) -> list[str]:
    lines = []
    for point in points:
        basis = f" _({_BASIS_LABEL[point.basis]})_" if show_basis else ""
        lines.append(f"- {_md(point.text)}{_cite(point.paper_refs)}{basis}")
    return lines


def llm_usage(log: SearchLog) -> str:
    """How much LLM work the session took, for the search record and the command line."""
    calls = f"{log.llm_calls} LLM call{'' if log.llm_calls == 1 else 's'}"
    if not (log.llm_input_tokens or log.llm_output_tokens):
        return calls
    return (
        f"{calls} ({log.llm_input_tokens:,} input and {log.llm_output_tokens:,} output tokens, "
        "as reported by the provider)"
    )


def impact_fields(paper: Paper) -> list[str]:
    """Impact level, what it rests on, and the underlying numbers."""
    impact = paper.impact
    if impact is None:
        return []
    fields = [f"**Impact:** {IMPACT_LABELS[impact.level]}. {_md(impact.basis)}"]
    numbers = []
    if impact.citation_percentile is not None:
        numbers.append(f"citation percentile {impact.citation_percentile:.0f}")
    if impact.fwci is not None:
        numbers.append(f"field-weighted citation impact {impact.fwci:.2f} (1.0 is average)")
    if impact.venue_citedness is not None and impact.venue_type != "repository":
        numbers.append(f"venue citation rate {impact.venue_citedness:.1f}")
    if impact.venue_core_listed:
        numbers.append("venue on the CWTS core list")
    if numbers:
        fields.append(f"**Impact data ({impact.source}):** {'; '.join(numbers)}")
    return fields


def paper_section(paper: Paper, heading: str = "###") -> list[str]:
    rel = paper.relevance
    lines = [f"{heading} [{paper.ref}] {_md(paper.title)}", ""]
    if paper.is_retracted:
        lines += ["> **Retracted.** At least one source marks this work as retracted.", ""]
    venue = _md(paper.venue) if paper.venue else "unavailable"
    fields = [
        f"**Authors:** {_md(format_authors(paper))}",
        f"**Year:** {paper.year or 'unknown'}",
        f"**Venue:** {venue}",
        f"**Type:** {paper.publication_type.value} (peer review: {paper.peer_review_status.value})",
    ]
    if paper.outside_window:
        fields.append(
            "**Note:** older, highly cited work from outside the requested year range, included as background"
        )
    if rel:
        fields += [
            f"**Relevance:** {rel.total}/100 ({rel.band.value})",
            f"**Score breakdown:** topic {rel.topic_alignment}/40, question "
            f"{rel.question_alignment}/30, method and domain {rel.method_domain}/20, scope "
            f"{rel.scope_alignment}/10 (method: {rel.method}; confidence: {rel.confidence}; "
            f"based on: {rel.evidence_basis.lower()})",
            f"**Why it matches:** {_md(rel.explanation)}",
        ]
        if rel.matched_concepts:
            fields.append(f"**Relevant concepts:** {_md(', '.join(rel.matched_concepts))}")
    fields += impact_fields(paper)
    if paper.analysis:
        fields.append(f"**Summary:** {_md(paper.analysis.summary)}")
        if paper.analysis.key_findings:
            findings = "".join(f"\n  - {_md(f)}" for f in paper.analysis.key_findings)
            fields.append(f"**Key findings (as stated in the abstract):**{findings}")
        fields += [
            f"**Methodology:** {_md(paper.analysis.methodology or 'Not stated in the abstract.')}",
            f"**Limitations:** {_md(paper.analysis.limitations or 'Not stated in the abstract.')}",
        ]
        fields += [f"**Check:** {_md(w)}" for w in paper.analysis.grounding_warnings]
    fields.append(f"**Evidence:** {_EVIDENCE_TEXT[paper.evidence_level]}")
    citation = (
        f"{paper.citation_count} (source: {paper.citation_source})"
        if paper.citation_count is not None
        else "unavailable"
    )
    fields.append(f"**Citations:** {citation}")
    links = []
    if paper.doi:
        links.append(f"DOI [{paper.doi}](https://doi.org/{paper.doi})")
    if paper.url:
        links.append(f"[publication page]({paper.url})")
    if paper.open_access_url:
        links.append(f"[open-access copy]({paper.open_access_url})")
    fields.append(f"**Source:** {' | '.join(links) if links else 'no link available'}")
    fields.append(f"**Found via:** {', '.join(paper.sources)}")
    verification = paper.verification
    detail = "; ".join(verification.checks + verification.issues)
    fields.append(
        f"**Verification:** {verification.status.value}" + (f" ({_md(detail)})" if detail else "")
    )
    fields += [f"**Flag:** {_md(flag)}" for flag in paper.flags]
    return lines + [f"- {field}" for field in fields] + [""]


def render_markdown(report: ResearchReport) -> str:
    request, log, synthesis = report.request, report.search_log, report.synthesis
    year_from, year_to = request.window
    lines = [
        f"# PaperTrail research report: {_md(request.topic)}",
        "",
        "_Follow the evidence. Discover the research._",
        "",
        f"- **Research question:** {_md(request.question) if request.question else 'none given'}",
        f"- **Search date:** {log.searched_at}",
        f"- **Publication window:** {year_from}-{year_to}",
        f"- **Papers in this report:** {len(report.papers)} "
        f"(requested up to {request.max_results}, minimum relevance {request.min_relevance})",
        f"- **LLM:** {log.llm_provider or 'none'}"
        + (f" / {log.llm_model}" if log.llm_model else ""),
        "",
        "> Relevance scores are explainable estimates of how well a paper matches the question. "
        "Impact levels are a separate indicator built from citation and venue data; neither "
        "says whether a paper is correct. Summaries are based on abstracts only; PaperTrail "
        "has not read the full papers. Check the original publications before citing.",
        "",
    ]

    if report.analysis.scope:
        lines += ["## Topic and scope", "", _md(report.analysis.scope), ""]
        if report.analysis.key_concepts:
            lines += [f"**Key concepts:** {_md(', '.join(report.analysis.key_concepts))}", ""]

    if synthesis.executive_summary:
        lines += ["## Executive summary", "", synthesis.executive_summary, ""]

    lines += ["## Most relevant publications", ""]
    if report.papers:
        lines += [
            "| # | Relevance | Impact | Year | Title | Verification |",
            "|---|---:|---|---|---|---|",
        ]
        for paper in report.top_papers(10):
            lines.append(
                f"| [{paper.ref}] | {paper.score}/100 | {IMPACT_LABELS[paper.impact_level]} | "
                f"{paper.year or 'n/a'} | {_md(paper.title)} | {paper.verification.status.value} |"
            )
        lines.append("")
        best = report.best_bets()
        if best:
            lines += [
                "### Where to start",
                "",
                "Papers that are both a strong match for the question and well regarded "
                "(relevance of 75 or more, with high or exceptional impact):",
                "",
            ]
            lines += [
                f"- [{p.ref}] {_md(p.title)} ({p.year or 'n/a'}{_older(p)}): "
                f"{_md(p.impact.basis if p.impact else '')}"
                for p in best
            ]
            lines.append("")
    else:
        lines += ["No publications met the search filters and relevance threshold.", ""]

    lines += ["## Publications by year", ""]
    for year, papers in report.papers_by_year():
        lines += [f"### {year if year is not None else 'Year unknown'}", ""]
        for paper in papers:
            lines += paper_section(paper, heading="####")

    lines += ["## Literature synthesis", ""]
    if not synthesis.available:
        lines += [f"_{' '.join(synthesis.notes) or 'No written synthesis is available.'}_", ""]
    else:
        lines += [
            "Each statement is labelled: _reported by authors_, _synthesized across papers_, "
            "or _inferred by PaperTrail_. Numbers in brackets refer to the reference list.",
            "",
        ]
    if synthesis.foundational:
        lines += ["### Foundational and background work", ""]
        lines += [f"- [{i.paper_ref}] {_md(i.reason)}" for i in synthesis.foundational] + [""]
    if synthesis.evolution:
        lines += ["### Year-by-year evolution", ""]
        lines += [
            f"- **{y.year}:** {_md(y.summary)}{_cite(y.paper_refs)}" for y in synthesis.evolution
        ] + [""]
    if synthesis.themes:
        lines += ["### Major research themes", ""]
        lines += [
            f"- **{_md(t.name)}:** {_md(t.description)}{_cite(t.paper_refs)}"
            for t in synthesis.themes
        ] + [""]
    sections = [
        ("Common methodologies", synthesis.methodologies),
        ("Emerging approaches", synthesis.emerging_approaches),
        ("Areas of agreement", synthesis.agreements),
        ("Areas of disagreement", synthesis.disagreements),
        ("Limitations of existing research", synthesis.limitations),
    ]
    for title, points in sections:
        if points:
            lines += [f"### {title}", "", *_points(points), ""]
    if synthesis.research_gaps:
        lines += [
            "### Potential research gaps",
            "",
            f"> {GAP_CAVEAT}",
            "",
            *_points(synthesis.research_gaps),
            "",
        ]
    if synthesis.future_directions:
        lines += [
            "### Suggested future research directions",
            "",
            *_points(synthesis.future_directions),
            "",
        ]
    if synthesis.reading_order:
        lines += ["### Recommended reading order", ""]
        lines += [
            f"{n}. [{i.paper_ref}] {_md(i.reason)}"
            for n, i in enumerate(synthesis.reading_order, 1)
        ] + [""]
    if synthesis.available and synthesis.notes:
        lines += ["### Synthesis notes", "", *[f"- {_md(n)}" for n in synthesis.notes], ""]

    lines += ["## References", ""]
    for paper in sorted(report.papers, key=lambda p: p.ref or 0):
        lines.append(f"[{paper.ref}] {_md(format_reference(paper))}")
        lines.append("")

    lines += ["## How this search was run", ""]
    lines.append(f"- **Queries:** {'; '.join(f'`{q}`' for q in log.queries) or 'none'}")
    for run in log.providers:
        if run.skipped_reason:
            lines.append(f"- **{run.provider}:** skipped ({_md(run.skipped_reason)})")
        else:
            problems = f"; problems: {_md('; '.join(run.errors))}" if run.errors else ""
            lines.append(
                f"- **{run.provider}:** {run.queries_run} queries, "
                f"{run.records_retrieved} records{problems}"
            )
    lines.append(
        f"- **Pipeline:** {log.candidates_retrieved} records retrieved, "
        f"{log.candidates_after_dedup} after de-duplication, {log.candidates_scored} scored, "
        f"{len(report.papers)} selected; {llm_usage(log)}"
    )
    filters = ", ".join(
        f"{k.replace('_', ' ')}: {', '.join(map(str, v)) if isinstance(v, list) else v}"
        for k, v in log.filters.items()
        if v not in ([], None)
    )
    lines.append(f"- **Filters:** {_md(filters)}")
    if log.limitations:
        lines += ["", "### Limitations of this search", ""]
        lines += [f"- {_md(limitation)}" for limitation in log.limitations]
    lines += [
        "",
        "---",
        f"Generated by PaperTrail {report.papertrail_version}. Session `{report.id}`.",
        "",
    ]
    return "\n".join(lines)
