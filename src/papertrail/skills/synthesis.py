"""Skill: literature synthesis.

Input:  the selected, summarized papers.
Output: executive summary, themes, foundational works, year-by-year evolution,
        methodologies, emerging approaches, agreements/disagreements and a
        recommended reading order. Every statement cites papers by reference number.
Failure handling: citations to papers that were not retrieved are removed in
code; statements left without support are relabelled as "inferred". If the LLM
is unavailable or fails, a statistics-only overview is returned and labelled.
"""

from __future__ import annotations

import re
from collections import Counter

from pydantic import BaseModel

from papertrail.core.text import UNTRUSTED_DATA_RULES, clean_text, new_boundary, wrap_untrusted
from papertrail.models.paper import Paper
from papertrail.models.research import (
    Basis,
    CitedPoint,
    ReadingItem,
    ResearchRequest,
    Synthesis,
    Theme,
    TopicAnalysis,
    YearSummary,
)
from papertrail.providers.llm.base import LLMProvider

DIGEST_ABSTRACT_CHARS = 900
# A bracketed list of paper IDs: "[P3]", "[P3, P9]", "[P3; P9]" or "[P3 P9]". Between
# two IDs there is exactly one way to match (a comma or semicolon, or else spaces), so a
# malformed list fails at once instead of being retried in every possible split.
_CITATION_RE = re.compile(
    r"\[\s*(P\d{1,6}(?:\s*[,;]\s*P\d{1,6}|\s+P\d{1,6})*)(?:\s*[,;])?\s*\]", re.IGNORECASE
)
_ID_RE = re.compile(r"P(\d{1,6})", re.IGNORECASE)
# An ID used as the name of a paper, without brackets: "P3 found that". Only a capital P
# and a number standing on their own, so "p53", "P2Y12" and "P-1" are left alone.
_BARE_ID_RE = re.compile(r"(?<![\w\[/-])P(\d{1,6})(?![\w\]/-])")

GROUNDING_RULES = """Grounding rules:
- Use only the paper digests provided. Do not use outside knowledge and do not mention any
  paper, author, dataset or result that is not in the digests.
- Cite supporting papers by ID in every statement, e.g. [P3] or [P3, P12] in running text and
  in each paper_ids list. Use IDs exactly as given, and in text always inside square brackets:
  write "one audit [P3] found", never "P3 found". An ID is not a name the reader knows.
- Set basis to "reported" when one paper's authors state it, "synthesized" when you combine
  several papers, and "inferred" when it is your own reading that no paper states outright.
- The digests are based on abstracts, not full texts. Do not overstate what they show.
- {untrusted_rules}"""

SYSTEM_PROMPT = (
    """You write the literature overview section of a research report for an academic reader.

Return:
- executive_summary: 1-2 paragraphs on what this body of work covers and where it stands,
  with inline citations like [P4].
- themes: 3-6 major research themes, each with a short description and its papers.
- foundational: at most 5 papers that the digests give reason to treat as groundwork for the
  rest: older work from before the requested window, or a paper that other digests explicitly
  build on. Give a one-sentence reason each. Recent papers are not foundational just because
  they are good; return an empty list if nothing qualifies. Never call a paper seminal or
  influential unless its header says "impact: high" or "impact: exceptional".
- evolution: one entry per publication year present in the digests, oldest to newest,
  describing what work from that year focused on.
- methodologies: common research methods and study designs.
- emerging_approaches: newer directions visible in the most recent papers.
- agreements: points on which several papers converge.
- disagreements: points on which papers differ or report conflicting evidence. Use an empty
  list if the digests show none; do not manufacture controversy.
- reading_order: 5-10 papers in the order a newcomer should read them, with reasons.

Each paper header carries an "impact" label that PaperTrail computed from citation and venue
data (exceptional, high, moderate, low, too-early, unknown). It is trustworthy metadata, not
part of the paper's own text. You may use it to choose foundational papers and a reading
order. It says nothing about whether a paper's findings are correct.

"""
    + GROUNDING_RULES
)


class CitedPointOutput(BaseModel):
    text: str
    paper_ids: list[str]
    basis: Basis


class ThemeOutput(BaseModel):
    name: str
    description: str
    paper_ids: list[str]


class YearOutput(BaseModel):
    year: int
    summary: str
    paper_ids: list[str]


class ReadingOutput(BaseModel):
    paper_id: str
    reason: str


class SynthesisOutput(BaseModel):
    executive_summary: str
    themes: list[ThemeOutput]
    foundational: list[ReadingOutput]
    evolution: list[YearOutput]
    methodologies: list[CitedPointOutput]
    emerging_approaches: list[CitedPointOutput]
    agreements: list[CitedPointOutput]
    disagreements: list[CitedPointOutput]
    reading_order: list[ReadingOutput]


# --- shared helpers (also used by the gap-analysis skill) ---------------------------------


def paper_digest(paper: Paper, boundary: str) -> str:
    """Compact, evidence-labelled description of one paper for synthesis prompts."""
    lines = [f"Title: {paper.title}"]
    if paper.analysis:
        lines.append(f"Summary (from abstract): {paper.analysis.summary}")
        if paper.analysis.key_findings:
            lines.append("Reported findings: " + " | ".join(paper.analysis.key_findings))
        if paper.analysis.methodology:
            lines.append(f"Methods: {paper.analysis.methodology}")
        if paper.analysis.limitations:
            lines.append(f"Stated limitations: {paper.analysis.limitations}")
    elif paper.abstract:
        lines.append(f"Abstract excerpt: {clean_text(paper.abstract, DIGEST_ABSTRACT_CHARS)}")
    else:
        lines.append("Evidence: title and metadata only; nothing is known about its findings.")
    header = (
        f"Paper P{paper.ref} | year {paper.year or 'unknown'} | {paper.publication_type.value} | "
        f"relevance {paper.score}/100 | impact: {paper.impact_level.value}"
        + (
            " | older, highly cited work from before the requested window"
            if paper.outside_window
            else ""
        )
        + (" | RETRACTED" if paper.is_retracted else "")
    )
    return f"{header}\n{wrap_untrusted(chr(10).join(lines), boundary)}"


def build_prompt_input(
    papers: list[Paper], request: ResearchRequest, analysis: TopicAnalysis, boundary: str
) -> str:
    year_from, year_to = request.window
    digests = "\n\n".join(paper_digest(p, boundary) for p in papers)
    return (
        f"Research topic: {request.topic}\n"
        f"Research question: {request.question or '(none given)'}\n"
        f"Scope: {analysis.scope or analysis.refined_topic}\n"
        f"Search window: {year_from}-{year_to} ({len(papers)} papers selected)\n\n"
        f"Paper digests:\n\n{digests}"
    )


class CitationChecker:
    """Validates every citation the LLM produced against the papers actually retrieved."""

    def __init__(self, papers: list[Paper]) -> None:
        self.valid = {p.ref for p in papers if p.ref is not None}
        self.removed = 0
        self.downgraded = 0
        # "P3" can also be a word of the field (an EEG component, a protein). A bare ID is
        # read as a citation only if no retrieved paper uses it as a word.
        evidence = " ".join(f"{p.title} {p.abstract or ''}" for p in papers)
        self._words = {int(n) for n in _BARE_ID_RE.findall(evidence)}

    def _named(self, cleaned: str) -> list[int]:
        """Papers that the text names by a bare ID ("P3 found that")."""
        found = (int(n) for n in _BARE_ID_RE.findall(_CITATION_RE.sub(" ", cleaned)))
        return [ref for ref in found if ref in self.valid and ref not in self._words]

    def refs(self, paper_ids: list[str]) -> list[int]:
        refs: list[int] = []
        for value in paper_ids:
            match = _ID_RE.search(value)
            ref = int(match.group(1)) if match else None
            if ref is None or ref not in self.valid:
                self.removed += 1
            elif ref not in refs:
                refs.append(ref)
        return refs

    def ref(self, paper_id: str) -> int | None:
        found = self.refs([paper_id])
        return found[0] if found else None

    def _renumber(self, cleaned: str, *, count: bool) -> str:
        """``cleaned`` with each [P3, P9] marker rewritten as [3, 9], unknown papers dropped."""

        def replace(match: re.Match[str]) -> str:
            ids = _ID_RE.findall(match.group(1))
            kept = [int(i) for i in ids if int(i) in self.valid]
            if count:
                self.removed += len(ids) - len(kept)
            return f"[{', '.join(str(k) for k in kept)}]" if kept else ""

        def name(match: re.Match[str]) -> str:
            return f"[{match.group(1)}]" if int(match.group(1)) in named else match.group(0)

        named = set(self._named(cleaned))
        text = _BARE_ID_RE.sub(name, _CITATION_RE.sub(replace, cleaned))
        return re.sub(r"\s+([.,;])", r"\1", text).strip()

    def text(self, value: str, max_length: int = 2500) -> str:
        """Rewrite inline [P3, P9] markers as [3, 9], dropping unknown papers."""
        return self._renumber(clean_text(value, max_length) or "", count=True)

    def split(
        self, value: str, paper_ids: list[str], max_length: int = 800
    ) -> tuple[str, list[int]]:
        """A statement with its markers renumbered, plus every valid paper it cites.

        The markers stay where the model put them. They are often part of the sentence
        ("40 questions in [P6], 150 in [P8]"), and taking them out leaves "40 questions
        in, 150 in". The papers come back as well, cited in the text or listed beside it,
        so a report can name after the statement the ones its text does not show.
        """
        cleaned = clean_text(value, max_length) or ""
        inline = [f"P{i}" for group in _CITATION_RE.findall(cleaned) for i in _ID_RE.findall(group)]
        named = [f"P{ref}" for ref in self._named(cleaned)]
        refs = self.refs(list(dict.fromkeys([*paper_ids, *inline, *named])))
        if not _BARE_ID_RE.sub("", _CITATION_RE.sub("", cleaned)).strip(" .,;:()"):
            return "", refs  # nothing but markers: there is no statement
        return re.sub(r"\s{2,}", " ", self._renumber(cleaned, count=False)), refs

    def point(
        self, output: CitedPointOutput, force_basis: Basis | None = None
    ) -> CitedPoint | None:
        text, refs = self.split(output.text, output.paper_ids)
        if not text:
            return None
        basis: Basis = force_basis or output.basis
        if not refs and basis != "inferred":
            # Nothing retrieved supports it, so it is not presented as evidence.
            basis = "inferred"
            self.downgraded += 1
        return CitedPoint(text=text, paper_refs=refs, basis=basis)

    def points(
        self, outputs: list[CitedPointOutput], force_basis: Basis | None = None
    ) -> list[CitedPoint]:
        return [p for p in (self.point(o, force_basis) for o in outputs) if p is not None]

    def notes(self) -> list[str]:
        notes = []
        if self.removed:
            notes.append(
                f"{self.removed} citation(s) to papers outside the retrieved set were removed"
            )
        if self.downgraded:
            notes.append(
                f"{self.downgraded} statement(s) had no supporting paper and were relabelled "
                "as inferred"
            )
        return notes


# --- the skill ----------------------------------------------------------------------------


def statistics_only_synthesis(papers: list[Paper], reason: str) -> Synthesis:
    """What can be said without an LLM: counts, nothing interpretive."""
    by_year = Counter(p.year for p in papers if p.year is not None)
    evolution = [
        YearSummary(
            year=year,
            summary=f"{count} selected paper(s) were published in {year}.",
            paper_refs=[p.ref for p in papers if p.year == year and p.ref is not None],
        )
        for year, count in sorted(by_year.items())
    ]
    reading = [
        ReadingItem(paper_ref=p.ref, reason=f"Relevance {p.score}/100")
        for p in sorted(papers, key=lambda p: -p.score)[:10]
        if p.ref is not None
    ]
    return Synthesis(
        available=False,
        method="statistics-only",
        evolution=evolution,
        reading_order=reading,
        notes=[reason],
    )


async def synthesize_literature(
    llm: LLMProvider | None,
    papers: list[Paper],
    request: ResearchRequest,
    analysis: TopicAnalysis,
) -> Synthesis:
    """Write the literature overview. Raises LLMError if the LLM call fails."""
    if llm is None:
        return statistics_only_synthesis(
            papers, "No LLM is configured, so no written synthesis was generated."
        )
    if len(papers) < 2:
        return statistics_only_synthesis(
            papers, "Too few papers were selected to synthesize across the literature."
        )

    boundary = new_boundary()
    system = SYSTEM_PROMPT.format(untrusted_rules=UNTRUSTED_DATA_RULES.format(boundary=boundary))
    output = await llm.complete(
        system=system,
        user=build_prompt_input(papers, request, analysis, boundary),
        schema=SynthesisOutput,
        max_output_tokens=12000,
        use_cache=request.use_cache,
    )

    check = CitationChecker(papers)
    years = {p.year for p in papers if p.year is not None}
    themes = []
    for theme in output.themes:
        description, refs = check.split(theme.description, theme.paper_ids)
        if description and refs:
            name = clean_text(theme.name, 120) or "Theme"
            themes.append(Theme(name=name, description=description, paper_refs=refs))
    evolution = []
    for entry in output.evolution:
        summary, refs = check.split(entry.summary, entry.paper_ids)
        if summary and entry.year in years:
            evolution.append(YearSummary(year=entry.year, summary=summary, paper_refs=refs))
    synthesis = Synthesis(
        executive_summary=check.text(output.executive_summary, 4000),
        themes=themes,
        foundational=_reading_items(output.foundational, check),
        evolution=sorted(evolution, key=lambda y: y.year),
        methodologies=check.points(output.methodologies),
        emerging_approaches=check.points(output.emerging_approaches),
        agreements=check.points(output.agreements),
        disagreements=check.points(output.disagreements),
        reading_order=_reading_items(output.reading_order, check),
    )
    synthesis.notes = check.notes()
    return synthesis


def _reading_items(outputs: list[ReadingOutput], check: CitationChecker) -> list[ReadingItem]:
    items = []
    seen: set[int] = set()
    for output in outputs:
        ref = check.ref(output.paper_id)
        reason, _ = check.split(output.reason, [], 400)
        if ref is not None and ref not in seen and reason:
            seen.add(ref)
            items.append(ReadingItem(paper_ref=ref, reason=reason))
    return items
