"""Skill: research gap analysis.

Input:  the selected, summarized papers.
Output: limitations of the existing research, potential research gaps and
        suggested future directions, each citing the papers that motivate it.
Failure handling: gaps are always labelled "inferred": they are hypotheses drawn
from a limited search, never claims that something is unexplored. Citations are
validated like every other synthesis statement. Raises LLMError on failure so
the agent can record the limitation.
"""

from __future__ import annotations

from pydantic import BaseModel

from papertrail.core.text import UNTRUSTED_DATA_RULES, new_boundary
from papertrail.models.paper import Paper
from papertrail.models.research import CitedPoint, ResearchRequest, TopicAnalysis
from papertrail.providers.llm.base import LLMProvider
from papertrail.skills.synthesis import (
    GROUNDING_RULES,
    CitationChecker,
    CitedPointOutput,
    build_prompt_input,
)

GAP_CAVEAT = (
    "Potential gaps are hypotheses inferred from the papers retrieved in this search window. "
    "A topic missing from these results may still be well studied elsewhere; check before "
    "claiming novelty."
)

SYSTEM_PROMPT = (
    """You help a researcher find open problems in a body of literature.

Return:
- limitations: limitations of the existing research that the papers themselves state or that
  recur across them (basis "reported" or "synthesized").
- research_gaps: 3-6 potential research gaps. Phrase each as a possibility ("The retrieved
  papers do not appear to address ..."), say what motivates it, and cite the papers that
  come closest. Never claim that something is unexplored, novel or has never been studied:
  you have only seen a limited set of abstracts.
- future_directions: 3-6 concrete directions for future work that follow from the
  limitations and gaps, citing the papers that motivate them.

"""
    + GROUNDING_RULES
)


class GapOutput(BaseModel):
    limitations: list[CitedPointOutput]
    research_gaps: list[CitedPointOutput]
    future_directions: list[CitedPointOutput]


class GapAnalysis(BaseModel):
    limitations: list[CitedPoint]
    research_gaps: list[CitedPoint]
    future_directions: list[CitedPoint]
    notes: list[str]


async def analyze_gaps(
    llm: LLMProvider,
    papers: list[Paper],
    request: ResearchRequest,
    analysis: TopicAnalysis,
) -> GapAnalysis:
    boundary = new_boundary()
    system = SYSTEM_PROMPT.format(untrusted_rules=UNTRUSTED_DATA_RULES.format(boundary=boundary))
    output = await llm.complete(
        system=system,
        user=build_prompt_input(papers, request, analysis, boundary),
        schema=GapOutput,
        max_output_tokens=8000,
        use_cache=request.use_cache,
    )
    check = CitationChecker(papers)
    return GapAnalysis(
        limitations=check.points(output.limitations),
        research_gaps=check.points(output.research_gaps, force_basis="inferred"),
        future_directions=check.points(output.future_directions, force_basis="inferred"),
        notes=check.notes(),
    )
