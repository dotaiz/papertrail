"""Skill: paper summarization.

Input:  the selected papers.
Output: a PaperAnalysis (summary, key findings, methodology, limitations) for
        each paper that has an abstract, written from that abstract only.
Failure handling: papers without an abstract are never summarized (their
evidence level stays "metadata-only"). A failed batch leaves its papers
unsummarized and is reported. Numbers in a summary that do not occur in the
source abstract are flagged as grounding warnings.
"""

from __future__ import annotations

import asyncio
import re

from pydantic import BaseModel

from papertrail.core.errors import LLMError
from papertrail.core.text import UNTRUSTED_DATA_RULES, clean_text, new_boundary, wrap_untrusted
from papertrail.models.paper import EvidenceLevel, Paper, PaperAnalysis
from papertrail.models.research import ResearchRequest
from papertrail.providers.llm.base import LLMProvider

BATCH_SIZE = 5
ABSTRACT_CHARS = 4000
NOT_STATED = "Not stated in the abstract."
_NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)*")

SYSTEM_PROMPT = """You summarise academic papers for a researcher, using only each paper's abstract.

You have NOT read the full papers. For each paper return:
- summary: 2-4 sentences covering objective, approach, findings and contribution, as far as
  the abstract states them.
- key_findings: up to 4 findings the abstract explicitly reports. Use an empty list if the
  abstract reports none. Copy numbers exactly; never estimate or round.
- methodology: one sentence on the methods the abstract states, or exactly
  "Not stated in the abstract."
- limitations: limitations the abstract itself states, or exactly "Not stated in the abstract."

Rules:
- Every statement must be supported by the abstract provided. Do not add knowledge from
  memory, even if you recognise the paper.
- Do not invent datasets, sample sizes, metrics, results or limitations.
- Write "the abstract reports" style prose in neutral, plain language.
- Return exactly one entry per paper, using the paper IDs exactly as given.
- {untrusted_rules}"""


class PaperSummaryOutput(BaseModel):
    paper_id: str
    summary: str
    key_findings: list[str]
    methodology: str
    limitations: str


class SummaryBatchOutput(BaseModel):
    summaries: list[PaperSummaryOutput]


def _numbers(text: str) -> set[str]:
    return {m.group(0).replace(",", "") for m in _NUMBER_RE.finditer(text)}


def grounding_warnings(analysis_text: str, source_text: str) -> list[str]:
    """Numbers in the generated text that never appear in the source text."""
    source_numbers = _numbers(source_text)
    missing = sorted(
        n for n in _numbers(analysis_text) if n not in source_numbers and (len(n) > 1 or "." in n)
    )
    return [f"Figure '{n}' does not appear in the abstract; check the paper" for n in missing]


def _optional(text: str) -> str | None:
    cleaned = clean_text(text, 600)
    if not cleaned or cleaned.rstrip(".").lower() == NOT_STATED.rstrip(".").lower():
        return None
    return cleaned


async def _summarize_batch(
    llm: LLMProvider, batch: dict[str, Paper], request: ResearchRequest
) -> dict[str, PaperSummaryOutput]:
    boundary = new_boundary()
    system = SYSTEM_PROMPT.format(untrusted_rules=UNTRUSTED_DATA_RULES.format(boundary=boundary))
    blocks = []
    for paper_id, paper in batch.items():
        body = f"Title: {paper.title}\nAbstract: {clean_text(paper.abstract, ABSTRACT_CHARS)}"
        blocks.append(f"Paper {paper_id}\n{wrap_untrusted(body, boundary)}")
    user = (
        f"The researcher's topic, for context only: {request.topic}\n\n"
        "Papers to summarise:\n\n" + "\n\n".join(blocks)
    )
    output = await llm.complete(
        system=system,
        user=user,
        schema=SummaryBatchOutput,
        max_output_tokens=8000,
        use_cache=request.use_cache,
    )
    return {
        s.paper_id.strip().upper(): s
        for s in output.summaries
        if s.paper_id.strip().upper() in batch
    }


async def summarize_papers(
    llm: LLMProvider | None, papers: list[Paper], request: ResearchRequest
) -> list[str]:
    """Summarize papers in place. Returns limitation notes for the search log."""
    for paper in papers:
        paper.evidence_level = (
            EvidenceLevel.ABSTRACT if paper.abstract else EvidenceLevel.METADATA_ONLY
        )
    if llm is None:
        return []

    with_abstract = [p for p in papers if p.abstract]
    ids = {f"P{p.ref}": p for p in with_abstract}
    items = list(ids.items())
    batches = [dict(items[i : i + BATCH_SIZE]) for i in range(0, len(items), BATCH_SIZE)]
    results = await asyncio.gather(
        *(_summarize_batch(llm, batch, request) for batch in batches), return_exceptions=True
    )

    limitations: list[str] = []
    missing = 0
    for batch, result in zip(batches, results, strict=True):
        if isinstance(result, LLMError):
            limitations.append(f"A summarization batch failed ({result.kind}: {result.message})")
            missing += len(batch)
            continue
        if isinstance(result, BaseException):
            raise result
        for paper_id, paper in batch.items():
            output = result.get(paper_id)
            summary = clean_text(output.summary, 1500) if output else None
            if output is None or not summary:
                missing += 1
                continue
            findings = [f for f in (clean_text(f, 400) for f in output.key_findings) if f][:4]
            methodology = _optional(output.methodology)
            limits = _optional(output.limitations)
            generated = " ".join([summary, *findings, methodology or "", limits or ""])
            paper.analysis = PaperAnalysis(
                summary=summary,
                key_findings=findings,
                methodology=methodology,
                limitations=limits,
                grounding_warnings=grounding_warnings(
                    generated, f"{paper.title} {paper.abstract or ''}"
                ),
            )
    if missing:
        limitations.append(f"{missing} paper(s) with an abstract could not be summarized")
    return limitations
