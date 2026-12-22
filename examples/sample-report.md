# PaperTrail research report: retrieval-augmented generation for clinical question answering

_Follow the evidence. Discover the research._

- **Research question:** How is hallucination measured and reduced?
- **Search date:** 2026-12-22T16:45:21+00:00
- **Publication window:** 2024-2026
- **Papers in this report:** 15 (requested up to 15, minimum relevance 40)
- **LLM:** anthropic / claude-opus-5-5

> Relevance scores are explainable estimates of how well a paper matches the question. Impact levels are a separate indicator built from citation and venue data; neither says whether a paper is correct. Summaries are based on abstracts only; PaperTrail has not read the full papers. Check the original publications before citing.

## Topic and scope

In scope are RAG and related grounding approaches applied to clinical, biomedical and medical question answering, including evaluation metrics, benchmarks and human or automated assessment of factuality, faithfulness and citation accuracy, plus mitigation strategies such as retrieval design, verification and self-correction. Out of scope are general-domain RAG work with no medical evaluation, non-generative clinical NLP such as classification-only models, and hallucination in medical imaging generation, unless the methods transfer directly.

**Key concepts:** retrieval-augmented generation, hallucination in large language models, clinical question answering, faithfulness and factual consistency evaluation, grounding and citation attribution, hallucination mitigation and self-verification, medical QA benchmarks, knowledge graph augmented retrieval

## Executive summary

This body of work studies how retrieval-augmented generation (RAG) and related grounding methods affect hallucination in clinical and biomedical question answering, and how that hallucination is measured. Early work showed that grounding LLMs in clinical sources raised physician-rated factuality [15], and large-scale benchmarking (MIRAGE/MedRAG) established configuration guidance and accuracy gains on multiple-choice medical QA [12]. Most of the 2025-2026 work goes beyond single-step retrieval. It adds query rewriting and safety filters [3], claim- or atomic-fact-level verification and correction [1, 2, 4, 5], graph-based retrieval [13], restricted-source retrieval with auditable reasoning [14], and risk-calibrated abstention [11]. Domain-specific evaluations cover cardiology, oncology, IBD, diabetes, drug interactions and postoperative care [2, 9, 7, 6, 10, 13]. Reported reductions in hallucination are often large, for example from 42% to 4% [9], 47.8% to 12.3% [10], 32% to 10% [4] and 77.5% to 11.3% for a weak model [6]. The field is increasingly critical of its own measurement practices. Studies show the following problems: - Verifiers are unreliable and can introduce errors during correction [2]. - Authentic, traceable citations do not guarantee correct or safe conclusions [7]. - Expert blinding fails because RAG answers are recognizable [9]. - Gains concentrate in weaker base models [6, 9]. A systematic review of 30 studies finds evaluation predominantly retrospective and metric-driven, with limited clinician involvement and no prospective outcome studies [8]. Measurement approaches are heterogeneous: physician rubric scoring, NLI-based unsupported-response rates, LLM-as-a-judge, citation groundedness and retrieval recall, and multiple-choice accuracy [3, 4, 9, 13, 14]. No configuration is reported as hallucination-free [6, 9].

## Most relevant publications

| # | Relevance | Impact | Year | Title | Verification |
|---|---:|---|---|---|---|
| [1] | 98/100 | High impact | 2026 | Improving Reliability and Explainability of Medical Question Answering Through Atomic Fact-Checking in Retrieval-Augmented Large Language Models: Creation and Validation Study | verified |
| [2] | 98/100 | Too early to tell | 2026 | Mitigating Hallucinations in Medical Question Answering on ESC Cardiology Guidelines: Evaluation and Retrieval Optimization | verified |
| [3] | 95/100 | High impact | 2025 | Enhancing Large Language Models for Improved Accuracy and Safety in Medical Question Answering: Comparative Study | verified |
| [4] | 95/100 | Moderate impact | 2026 | Hybrid retrieval–verification framework for hallucination reduction in medical LLMs | verified |
| [5] | 95/100 | Moderate impact | 2025 | VeReaFine: Iterative Verification Reasoning Refinement RAG for Hallucination-Resistant on Open-Ended Clinical QA | verified |
| [6] | 94/100 | Too early to tell | 2026 | BanglaDiaHallu: Hallucinations of large language models and the effect of guideline-grounded retrieval-augmented generation in Bangla diabetes question answering | verified |
| [7] | 93/100 | Moderate impact | 2026 | Authentic Sources, Potentially Unsafe Conclusions: Evidence Traceability Does Not Ensure Clinical Reliability in Retrieval-Augmented Generation for Perioperative IBD | verified |
| [8] | 91/100 | Too early to tell | 2026 | Retrieval-Augmented Large Language Models for Clinical Decision Support: A Systematic Review of Hallucination Mitigation and Evidence Grounding | verified |
| [9] | 90/100 | Moderate impact | 2026 | A Self-Controlled Benchmark of Retrieval-Augmented Generation for Large Language Models on Clinical Guideline Questions | verified |
| [10] | 89/100 | Too early to tell | 2026 | Retrieval-Augmented Generation for Reducing Hallucinations in Drug-Related Question Answering Systems | verified |

### Where to start

Papers that are both a strong match for the question and well regarded (relevance of 75 or more, with high or exceptional impact):

- [12] Benchmarking Retrieval-Augmented Generation for Medicine (2024): In the top 1% most cited for its field and year (cited 1045 times); published in a highly cited venue (17.7 citations per paper over two years).
- [1] Improving Reliability and Explainability of Medical Question Answering Through Atomic Fact-Checking in Retrieval-Augmented Large Language Models: Creation and Validation Study (2026): In the top 10% most cited for its field and year (cited 13 times); published in a highly cited venue (13.2 citations per paper over two years).
- [3] Enhancing Large Language Models for Improved Accuracy and Safety in Medical Question Answering: Comparative Study (2025): In the top 10% most cited for its field and year (cited 22 times); published in a highly cited venue (22.4 citations per paper over two years).
- [15] Almanac: Retrieval-Augmented Language Models for Clinical Medicine (2023): Cited 122 times (no field-normalised figure is available).

## Publications by year

### 2026

#### [1] Improving Reliability and Explainability of Medical Question Answering Through Atomic Fact-Checking in Retrieval-Augmented Large Language Models: Creation and Validation Study

- **Authors:** Juraj Vladika, Annika Domres, Mai Nguyen, Rebecca Moser, Jana Nano, Felix Busch, et al.
- **Year:** 2026
- **Venue:** Journal of medical Internet research
- **Type:** journal-article (peer review: published-venue)
- **Relevance:** 98/100 (Highly relevant)
- **Score breakdown:** topic 39/40, question 29/30, method and domain 20/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Atomic fact-checking within RAG for medical long-form QA directly targets hallucination detection, correction and source attribution, validated by experts and AMEGA benchmark.
- **Relevant concepts:** atomic fact-checking, self-verification, retrieval-augmented generation, citation attribution, AMEGA benchmark
- **Impact:** High impact. In the top 10% most cited for its field and year (cited 13 times); published in a highly cited venue (13.2 citations per paper over two years).
- **Impact data (OpenAlex):** citation percentile 97; field-weighted citation impact 6.61 (1.0 is average); venue citation rate 13.2; venue on the CWTS core list
- **Summary:** The abstract reports a study applying an atomic fact-checking framework within retrieval-augmented generation to improve the reliability and explainability of LLMs in medical long-form question answering. Generated answers are decomposed into atomic facts, each verified against a knowledge base of medical guidelines and corrected if false, with links to supporting literature. The abstract reports significant reductions in hallucinations and inaccuracies, with the strongest gains on real tumor-board questions, and fact-level explainability through tracing facts to source chunks.
- **Key findings (as stated in the abstract):**
  - The abstract reports up to a 50% overall answer improvement.
  - The abstract reports an 80% hallucination detection rate.
  - The observed gain was strongest on real tumor-board questions, described as the most challenging dataset.
  - Each atomic fact could be traced back to the most relevant chunks from the database, providing fact-wise explainability.
- **Methodology:** LLM answers in a RAG framework were decomposed into atomic facts and checked against medical guidelines, with strategy tuning on a prostate cancer Q&A set and evaluation via multireader human expert assessment, the AMEGA benchmark, a radiooncologic test set, anonymized tumor board cases, and a neurology Q&A set, comparing open-source generalist and medical fine-tuned model pairs.
- **Limitations:** Not stated in the abstract.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 13 (source: OpenAlex)
- **Source:** DOI [10.2196/92090](https://doi.org/10.2196/92090) | [publication page](https://europepmc.org/article/MED/42770666) | [open-access copy](https://europepmc.org/articles/PMC13595421?pdf=render)
- **Found via:** europepmc
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record)

#### [2] Mitigating Hallucinations in Medical Question Answering on ESC Cardiology Guidelines: Evaluation and Retrieval Optimization

- **Authors:** Ilkin Masimov, Rufana Baghirli, Muhammad Rashid
- **Year:** 2026
- **Venue:** arXiv
- **Type:** preprint (peer review: preprint)
- **Relevance:** 98/100 (Highly relevant)
- **Score breakdown:** topic 39/40, question 30/30, method and domain 19/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Claim-level verify-and-revise pipeline over ESC guideline retrieval with human auditing of verifier reliability, directly addressing both measuring and reducing hallucination.
- **Relevant concepts:** claim-level verification, self-correction, verifier reliability, guideline-grounded retrieval, human factuality audit
- **Impact:** Too early to tell. Too recent to judge by citations (not cited so far).
- **Summary:** The abstract reports a study measuring, claim by claim against human judgement, how a verify-and-revise pipeline for medical QA fails when grounded in ESC cardiology guidelines. The authors built a 160-question dataset and a 627-record retrieval corpus, ran a five-stage pipeline under multiple retrieval configurations, and manually audited verifier decisions. The abstract reports that claim-level verification reduces hallucinated content substantially but that verifier reliability, not generation, is the limiting factor and must be measured rather than assumed.
- **Key findings (as stated in the abstract):**
  - Only 44.7-50.6% of flagged claims were true hallucinations.
  - Correction loops converged in 85.2-95.1% of cases, yet 35% of genuine final errors were introduced by correction.
  - Single-run true-hallucination recall was 35.6-41.2% versus 71-80% for the three-run union; verifier agreement was moderate (kappa = 0.505).
  - The accepted-claim miss rate was estimated at 3.2% (95% CI 0.7-6.7%), and the final genuine-error rate was 1.7% of answers.
- **Methodology:** A dataset of 160 internist-approved questions (100 patient vignettes from 89 de-identified cases, 60 fact-based) over four ESC guidelines and a 627-record corpus at two chunk granularities were used to run a five-stage pipeline under four retrieval configurations and three runs (1920 arm-runs), with manual audit of 606 refuted claims, independent re-judging of 906 decisions, and blind expert review of 100 accepted claims.
- **Limitations:** The abstract states that verifier reliability is the limiting factor, with moderate verifier agreement, low single-run hallucination recall, and errors introduced by correction; it does not otherwise state study limitations.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 0 (source: OpenAlex)
- **Source:** [publication page](https://arxiv.org/abs/2611.34427) | [open-access copy](https://arxiv.org/pdf/2611.34427)
- **Found via:** arxiv
- **Verification:** verified (Record retrieved directly from arXiv, the repository of record)

#### [4] Hybrid retrieval–verification framework for hallucination reduction in medical LLMs

- **Authors:** K. S. Reddy, Shirina Samreen
- **Year:** 2026
- **Venue:** Scientific Reports
- **Type:** journal-article (peer review: published-venue)
- **Relevance:** 95/100 (Highly relevant)
- **Score breakdown:** topic 38/40, question 28/30, method and domain 19/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Directly proposes a retrieval-generation-verification RAG framework for medical QA, measuring hallucination via NLI-based unsupported-response rate on PubMedQA, BioASQ and MIMIC-III and reducing it with verifiers and confidence scoring.
- **Relevant concepts:** retrieval-augmented generation, NLI-based verification, unsupported-response rate, medical QA benchmarks, confidence-aware inference
- **Impact:** Moderate impact. Venue averages 6.7 citations per paper over two years; too recent to judge by citations (not cited so far).
- **Impact data (OpenAlex):** citation percentile 0; field-weighted citation impact 0.00 (1.0 is average); venue citation rate 6.7; venue on the CWTS core list
- **Summary:** The abstract reports CARE-Med, a unified framework for retrieval, generation, and verification that reframes NLI-based unsupported-response rate mitigation as a confidence-aware inference problem. It combines dense retrieval, natural language inference verifiers, and a confidence scoring mechanism. Validated on MIMIC-III, PubMedQA, and BioASQ, the abstract reports lower NLI-based unsupported-response rates than both a baseline LLM and conventional RAG.
- **Key findings (as stated in the abstract):**
  - NLI-based unsupported-response rate decreased from 32% for the baseline LLM to 10% for CARE-Med, a 22-percentage-point or 68.8% relative reduction.
  - Compared with conventional RAG, the rate decreased from 21% to 10%, an 11-percentage-point or 52.4% relative reduction.
- **Methodology:** The framework uses dense retrieval, NLI verifiers, and confidence scoring, and was evaluated on the MIMIC-III, PubMedQA, and BioASQ benchmarks.
- **Limitations:** Not stated in the abstract.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 0 (source: OpenAlex)
- **Source:** DOI [10.1038/s41598-026-75909-y](https://doi.org/10.1038/s41598-026-75909-y) | [publication page](https://doi.org/10.1038/s41598-026-75909-y) | [open-access copy](https://www.nature.com/articles/s41598-026-75909-y_reference.pdf)
- **Found via:** openalex
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record)

#### [6] BanglaDiaHallu: Hallucinations of large language models and the effect of guideline-grounded retrieval-augmented generation in Bangla diabetes question answering

- **Authors:** Kamrul Nahid, Mahfuz Anam, Md. Shahadat Hossain, Omma Hafsa Any, K. M. Rockybul Hassan, Md. Musfique Anwar
- **Year:** 2026
- **Venue:** medRxiv
- **Type:** preprint (peer review: preprint)
- **Relevance:** 94/100 (Highly relevant)
- **Score breakdown:** topic 37/40, question 28/30, method and domain 19/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Directly measures hallucination rates via physician ratings in Bangla diabetes QA and quantifies reduction from guideline-grounded hybrid RAG.
- **Relevant concepts:** retrieval-augmented generation, hallucination rate measurement, physician evaluation, guideline grounding, hybrid dense-sparse retrieval
- **Impact:** Too early to tell. Too recent to judge by citations (cited once so far).
- **Summary:** The abstract reports a study measuring hallucinations of locally deployable open-weight LLMs in Bangla diabetes question answering and testing whether RAG grounded in Bangladesh's National Guideline on Diabetes Mellitus reduces them. Four LLMs and a RAG system (BanglaDiaRAG, built on Qwen3.5-9B) answered 40 patient questions, and physicians rated the responses. Guideline grounding substantially lowered the hallucination rate of the weakest model, but the base model choice mattered as much as retrieval and no configuration was free of hallucination.
- **Key findings (as stated in the abstract):**
  - Hallucination rates were 2.5% for Gemma-4-26B-A4B, 3.8% for TigerLLM-9B, 22.5% for Qwen3.6-35B-A3B and 77.5% for Qwen3.5-9B.
  - Guideline grounding lowered the Qwen3.5-9B hallucination rate to 11.3% (difference − 66.3 percentage points; 95% CI − 76.3 to − 55.0) and raised every criterion by 0.24 to 0.38 points (Holm-adjusted p &lt; 0.001).
  - BanglaDiaRAG outscored Qwen3.6-35B-A3B on all five criteria and matched or exceeded TigerLLM-9B, but remained below Gemma-4-26B-A4B in safety, readability and reliability.
  - Residual errors of BanglaDiaRAG were specific, confident and potentially harmful.
- **Methodology:** Forty patient questions across six clinical sub-domains were each answered twice under zero-shot prompting by four LLMs and by a hybrid dense (BGE-M3) and sparse (BM25) RAG system using a physician-reviewed Bangla guideline knowledge base, and two physicians rated the 400 de-identified responses by consensus on five criteria (0–1 scale), with accuracy below 0.70 classified as hallucinated.
- **Limitations:** The abstract states that no configuration was free of hallucination, residual RAG errors were potentially harmful, and clinical oversight remains essential before patient-facing use.
- **Check:** Figure '40' does not appear in the abstract; check the paper
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 1 (source: OpenAlex)
- **Source:** DOI [10.64898/2026.10.14.26365587](https://doi.org/10.64898/2026.10.14.26365587) | [publication page](https://doi.org/10.64898/2026.10.14.26365587) | [open-access copy](https://www.medrxiv.org/content/medrxiv/early/2026/10/17/2026.10.14.26365587.full.pdf)
- **Found via:** openalex, europepmc
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record; Found independently in 2 sources: openalex, europepmc)

#### [7] Authentic Sources, Potentially Unsafe Conclusions: Evidence Traceability Does Not Ensure Clinical Reliability in Retrieval-Augmented Generation for Perioperative IBD

- **Authors:** Wenjing Hu, Yaoyao Cai, Liang Sun, Baojun Huang
- **Year:** 2026
- **Venue:** Journal of multidisciplinary healthcare
- **Type:** journal-article (peer review: published-venue)
- **Relevance:** 93/100 (Highly relevant)
- **Score breakdown:** topic 37/40, question 28/30, method and domain 18/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Clinical RAG QA study with physician scoring of accuracy, safety and faithfulness plus PMID citation verification, showing traceability does not ensure reliability—central to measuring hallucination.
- **Relevant concepts:** citation attribution, faithfulness evaluation, human assessment, clinical QA benchmark, RAG
- **Impact:** Moderate impact. Venue averages 4.9 citations per paper over two years; too recent to judge by citations (not cited so far).
- **Impact data (OpenAlex):** citation percentile 0; field-weighted citation impact 0.00 (1.0 is average); venue citation rate 4.9; venue on the CWTS core list
- **Summary:** The abstract reports an evaluation of whether full-text-enriched RAG improves the clinical reliability of locally deployed models for perioperative inflammatory bowel disease (IBD) question answering. Two 8B models were compared under no-retrieval and RAG conditions on a 50-question benchmark, with physician scoring and verification of retrieved PubMed identifiers. Retrieval achieved source-existence authenticity but did not consistently improve clinical correctness or safety, leading the authors to argue that evidence traceability and clinical reliability should be evaluated separately.
- **Key findings (as stated in the abstract):**
  - All retrieved PMIDs existed in PubMed (236 verifications; 187 unique).
  - RAG significantly improved Qwen3 accuracy (Δ=+0.44, P&lt;0.001) but not DeepSeek accuracy (Δ=+0.21, P=0.09), and the model-by-retrieval interaction for accuracy was not significant.
  - Patient safety showed no reliable benefit from RAG.
  - Faithfulness decreased significantly with RAG on Qwen3 (Δ=-0.24).
- **Methodology:** The authors built a locally deployed full-text IBD perioperative knowledge base and a 50-question high-difficulty benchmark, evaluated Qwen3-VL-8B and DeepSeek-R1-Distill-Llama-8B under matched no-retrieval and RAG conditions with three physicians independently scoring accuracy, safety and faithfulness under a source-blinded, format-homogeneous protocol, and verified retrieved PMIDs against PubMed.
- **Limitations:** The abstract states that authentic references could accompany incorrect or unsafe conclusions, and that suggested additional model-external safety mechanisms require independent validation.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 0 (source: Europe PMC)
- **Source:** DOI [10.2147/jmdh.s640102](https://doi.org/10.2147/jmdh.s640102) | [publication page](https://europepmc.org/article/MED/42992190) | [open-access copy](https://europepmc.org/articles/PMC13738261?pdf=render)
- **Found via:** europepmc
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record)

#### [8] Retrieval-Augmented Large Language Models for Clinical Decision Support: A Systematic Review of Hallucination Mitigation and Evidence Grounding

- **Authors:** Sumit Barua, Charles Barnabas Rodgers
- **Year:** 2026
- **Venue:** unavailable
- **Type:** preprint (peer review: preprint)
- **Relevance:** 91/100 (Highly relevant)
- **Score breakdown:** topic 36/40, question 28/30, method and domain 17/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** A systematic review of RAG for clinical decision support that synthesizes hallucination mitigation evidence and evaluation practices, including graph-based and agentic retrieval; its focus is CDSS broadly rather than QA specifically.
- **Relevant concepts:** retrieval-augmented generation, hallucination mitigation, evidence grounding, evaluation practices, graph-based retrieval
- **Impact:** Too early to tell. Too recent to judge by citations (not cited so far).
- **Summary:** The abstract reports a PRISMA-guided systematic review of retrieval-augmented LLM systems for clinical decision support published between January 2023 and December 2025. It examines RAG architectural patterns, evidence for hallucination mitigation, and whether evaluation practices match clinically meaningful safety standards. Thirty studies were included; RAG was associated with improved factual grounding, but evaluation was largely retrospective and metric-driven, and the authors call for standardized safety-oriented evaluation, prospective validation and governance before high-stakes deployment.
- **Key findings (as stated in the abstract):**
  - Thirty studies met the inclusion criteria, and four architectural patterns were identified: single-step retrieval, iterative or agentic retrieval, graph-based retrieval, and hybrid symbolic–neural systems.
  - RAG approaches were associated with improved factual grounding and reduced unsupported claims relative to non-retrieval LLMs, particularly in guideline- and protocol-based tasks.
  - Evaluation practices were predominantly retrospective and metric-driven, with limited clinician involvement and no prospective clinical outcome studies.
  - Recurrent failure modes included retrieval errors, incomplete or selective integration of evidence, and residual hallucinations despite retrieved context.
- **Methodology:** A PRISMA-guided systematic review of studies from January 2023 to December 2025 evaluating inference-time retrieval-augmented LLM systems in clinical contexts, with data extraction on architecture, knowledge sources, evaluation and validation, synthesized narratively due to heterogeneity.
- **Limitations:** The abstract states that heterogeneity in clinical tasks and reported metrics required narrative synthesis, and that the evidence base lacks prospective clinical validation and is largely retrospective with limited clinician involvement.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 0 (source: Crossref)
- **Source:** DOI [10.21203/rs.3.rs-9741159/v1](https://doi.org/10.21203/rs.3.rs-9741159/v1) | [publication page](https://doi.org/10.21203/rs.3.rs-9741159/v1)
- **Found via:** crossref
- **Verification:** verified (Record retrieved directly from Crossref, the DOI registration agency)

#### [9] A Self-Controlled Benchmark of Retrieval-Augmented Generation for Large Language Models on Clinical Guideline Questions

- **Authors:** Andreas Vollmer, Lara Schorn, Felix Schrader, Norbert Kübler, Christoph K. Sproll, Michael Vollmer, et al.
- **Year:** 2026
- **Venue:** Diagnostics
- **Type:** journal-article (peer review: published-venue)
- **Relevance:** 90/100 (Highly relevant)
- **Score breakdown:** topic 36/40, question 26/30, method and domain 18/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Benchmark of RAG vs standard LLMs on clinical guideline questions with expert and automated judging, hallucination rates and citation behavior as outcomes.
- **Relevant concepts:** medical QA benchmark, retrieval-augmented generation, hallucination rate, guideline citation behavior, LLM-as-judge evaluation
- **Impact:** Moderate impact. Cited more than 82% of comparable papers from its year (cited 4 times); venue averages 6.2 citations per paper over two years.
- **Impact data (OpenAlex):** citation percentile 82; field-weighted citation impact 1.47 (1.0 is average); venue citation rate 6.2; venue on the CWTS core list
- **Summary:** The abstract reports a benchmark comparing RAG-enhanced and standard LLMs on clinical questions derived from the German S3 guideline for oral cavity carcinoma, followed by a paired within-model experiment with and without guideline retrieval through an openly released pipeline. Because experts could identify retrieval-augmented answers, causal interpretation was anchored on deterministic retrieval metrics and a condition-blind automated judge. Guideline retrieval improved safety and auditability consistently across models, with accuracy gains concentrated in weaker base models.
- **Key findings (as stated in the abstract):**
  - A pre-specified blinding check found experts could identify retrieval-augmented answers with 98.5% accuracy; the automated judge agreed with experts at Spearman ρ = 0.81 with 95.7% within-one agreement.
  - Citation groundedness rose from 0% to 51-89% and retrieval recall@5 was 92%.
  - On the judge, content-level hallucination fell from 42% to 4% and accuracy rose by a pooled +0.64 points (95% CI 0.47-0.80), persisting after length adjustment (+0.48, 95% CI 0.22-0.73); human ratings reproduced the effect (+0.61, 95% CI 0.49-0.74).
  - GPT-5 through the transparent pipeline showed no significant difference from the proprietary Custom GPT (judge accuracy 4.48 vs. 4.58).
- **Methodology:** A prospective, single-blind benchmark of six LLMs on 50 questions across 17 guideline domains (each asked three times, 900 evaluations) rated by three experts on 5-point Likert scales with ICC-based reliability, plus a paired within-model with/without-retrieval experiment scored by a condition-blind automated judge and deterministic log-derived retrieval metrics.
- **Limitations:** The abstract states that expert blinding was largely ineffective since retrieval-augmented answers were recognizable, that the automated judge's agreement with experts reflects shared calibration rather than independence from their bias, that accuracy gains were small or non-significant for strong base models, and that residual hallucination requires human oversight.
- **Check:** Figure '50' does not appear in the abstract; check the paper
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 4 (source: OpenAlex)
- **Source:** DOI [10.3390/diagnostics16152456](https://doi.org/10.3390/diagnostics16152456) | [publication page](https://doi.org/10.3390/diagnostics16152456) | [open-access copy](https://doi.org/10.3390/diagnostics16152456)
- **Found via:** openalex, europepmc
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record; Found independently in 2 sources: openalex, europepmc)

#### [10] Retrieval-Augmented Generation for Reducing Hallucinations in Drug-Related Question Answering Systems

- **Authors:** Pratik Kumar, Rajat Verma
- **Year:** 2026
- **Venue:** Research Square
- **Type:** preprint (peer review: preprint)
- **Relevance:** 89/100 (Strongly relevant)
- **Score breakdown:** topic 35/40, question 26/30, method and domain 18/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** RAG pipeline for drug-related QA with explicit hallucination rate, faithfulness and factual accuracy metrics plus citation-grounded answers; pharmaceutical rather than broad clinical QA.
- **Relevant concepts:** retrieval-augmented generation, hallucination reduction, faithfulness metric, cross-encoder re-ranking, citation grounding
- **Impact:** Too early to tell. Too recent to judge by citations (not cited so far).
- **Summary:** The abstract reports a RAG pipeline that grounds LLM responses for pharmaceutical question answering in a curated, citation-verified knowledge base, aiming to reduce clinically dangerous hallucinations. The system combines Sentence-BERT dense retrieval, FAISS indexing, cross-encoder re-ranking and Llama 3.2 generation, evaluated on a purpose-built 150-question dataset. RAG reduced hallucinations and improved faithfulness and factual accuracy, and the authors provide an open, reproducible evaluation framework.
- **Key findings (as stated in the abstract):**
  - The hallucination rate fell from 47.8% to 12.3%, a 74.3% relative reduction.
  - Faithfulness improved from 0.52 to 0.87 and Factual Accuracy from 0.54 to 0.89.
  - In a warfarin–ibuprofen interaction case study, RAG responses provided verifiable, citation-grounded information where the baseline produced potentially life-threatening misinformation.
- **Methodology:** A RAG pipeline using Sentence-BERT dense passage retrieval, FAISS vector indexing, cross-encoder re-ranking and Llama 3.2 generation was evaluated on a purpose-built dataset of 150 drug-related question–answer pairs spanning ten commonly used medications, plus a clinical case study.
- **Limitations:** Not stated in the abstract.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 0 (source: Europe PMC)
- **Source:** DOI [10.21203/rs.3.rs-10186581/v1](https://doi.org/10.21203/rs.3.rs-10186581/v1) | [publication page](https://doi.org/10.21203/rs.3.rs-10186581/v1) | [open-access copy](https://www.researchsquare.com/article/rs-10186581/latest.pdf)
- **Found via:** crossref, openalex, europepmc
- **Verification:** verified (Record retrieved directly from Crossref, the DOI registration agency; Found independently in 3 sources: crossref, openalex, europepmc)

#### [11] CARE-RAG: Clinically Aligned Risk-Calibrated Evidence-Aware Retrieval-Augmented Generation for Safe Medical Question Answering

- **Authors:** Prudvi Saisaran Ponduru
- **Year:** 2026
- **Venue:** INTERANTIONAL JOURNAL OF SCIENTIFIC RESEARCH IN ENGINEERING AND MANAGEMENT
- **Type:** journal-article (peer review: published-venue)
- **Relevance:** 88/100 (Strongly relevant)
- **Score breakdown:** topic 36/40, question 25/30, method and domain 18/20, scope 9/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Medical RAG framework with claim-level entailment verification, citation support, abstention and conformal calibration, all directly targeting hallucination mitigation; however, it is a protocol paper without empirical results.
- **Relevant concepts:** claim-level entailment verification, citation support, abstention, conformal calibration, evidence graph
- **Impact:** Limited impact so far. Venue averages 0.6 citations per paper over two years; too recent to judge by citations (not cited so far).
- **Impact data (OpenAlex):** citation percentile 0; field-weighted citation impact 0.00 (1.0 is average); venue citation rate 0.6
- **Summary:** The abstract describes CARE-RAG, a framework for medical question answering and clinical decision support that treats answerability control as the central bottleneck in high-stakes medical RAG. It combines risk-tier classification, hybrid retrieval, evidence graph construction, facet coverage scoring, claim-level entailment and contradiction verification, and risk-tiered conformal calibration. The stated key contribution is an end-to-end decision policy that can answer, redact unsupported claims, or abstain and escalate when evidence is insufficient. The abstract reports that this is a framework and protocol paper that specifies a pathway for empirical validation rather than reporting outcomes.
- **Methodology:** The abstract states the paper presents a mathematical formulation, system architecture, algorithms, evaluation protocol, safety governance, and reproducibility checklist, without empirical results.
- **Limitations:** The abstract states the paper is a framework and protocol paper that does not report clinical trial outcomes; empirical validation on public biomedical QA datasets and governed clinical review is specified but not performed. The abstract mentions that limitations are presented but does not describe them.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 0 (source: OpenAlex)
- **Source:** DOI [10.55041/ijsrem62213](https://doi.org/10.55041/ijsrem62213) | [publication page](https://doi.org/10.55041/ijsrem62213) | [open-access copy](https://ijsrem.com/download/care-rag-clinically-aligned-risk-calibrated-evidence-aware-retrieval-augmented-generation-for-safe-medical-question-answering/fulltext.pdf)
- **Found via:** openalex
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record)

#### [13] Graph-Enhanced Retrieval-Augmented Generation for Postoperative Patient Question Answering: A Comparative Evaluation of Knowledge Graph, Retrieval-Augmented Generation, and Hybrid GraphRAG Approaches

- **Authors:** Srinivasagam Prabha, Bernardo G Collaco, Carina Rosa Malena, Syed Ali Haider, Nadia Wood, Antonio Jorge Forte
- **Year:** 2026
- **Venue:** Bioengineering (Basel, Switzerland)
- **Type:** journal-article (peer review: published-venue)
- **Relevance:** 85/100 (Strongly relevant)
- **Score breakdown:** topic 34/40, question 24/30, method and domain 18/20, scope 9/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Compares KG, RAG and GraphRAG for postoperative QA with grounding metrics, clinician review and estimated hallucination risk, covering both measurement and knowledge-graph retrieval.
- **Relevant concepts:** GraphRAG, knowledge graph augmented retrieval, context recall/precision, hallucination risk estimation, clinician blinded review
- **Impact:** Moderate impact. Venue averages 6.9 citations per paper over two years; too recent to judge by citations (not cited so far).
- **Impact data (OpenAlex):** citation percentile 0; field-weighted citation impact 0.00 (1.0 is average); venue citation rate 6.9; venue on the CWTS core list
- **Summary:** The study compares knowledge graph-only, vector RAG-only, and hybrid GraphRAG pipelines for postoperative patient question answering on a curated benchmark of 250 expert-authored questions, using automated grounding metrics and blinded clinician review. The abstract reports that both retrieval-augmented systems substantially outperformed KG-only, while GraphRAG's advantage over RAG-only was small and not statistically significant after correction. The authors conclude that retrieval augmentation, rather than retrieval architecture, accounted for most of the difference, and that the systems suit supervised clinical workflows rather than autonomous patient-facing triage.
- **Key findings (as stated in the abstract):**
  - Overall accuracy was 96.8% (95% CI: 93.8-98.4) for GraphRAG, 94.8% (95% CI: 91.3-96.9) for RAG-only, and 56.0% (95% CI: 49.8-62.0) for KG-only.
  - The monotonic RAG fallback determined 44.8% of GraphRAG outputs (112 of 250 queries).
  - GraphRAG showed higher context recall (0.851 versus 0.796; adjusted p &lt; 0.001), whereas RAG-only showed higher context precision.
  - Emergency-intent accuracy was 75.0% for both retrieval-augmented systems; inter-rater agreement was high (Fleiss' kappa = 0.854).
- **Methodology:** Three pipelines were evaluated on 250 expert-authored questions (200 in-scope, 20 emergency-intent, 30 out-of-scope) over an identical knowledge corpus using Gemini 2.5 Flash for generation and Gemini Embedding-001 for retrieval, with three blinded clinicians rating all 750 outputs and majority-consensus accuracy as the primary outcome.
- **Limitations:** The abstract states that GraphRAG was evaluated as a complete hybrid system rather than graph retrieval in isolation, that hallucination risk was estimated by an LLM-as-a-judge (Gemini 2.5 Flash) rather than independent clinical adjudication, that emergency-intent accuracy makes it unsuitable for autonomous patient-facing triage, and that prospective validation on authentic patient messages and formal component ablations are required.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 0 (source: Europe PMC)
- **Source:** DOI [10.3390/bioengineering13101097](https://doi.org/10.3390/bioengineering13101097) | [publication page](https://europepmc.org/article/MED/42938952) | [open-access copy](https://europepmc.org/articles/PMC13701952?pdf=render)
- **Found via:** europepmc
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record)

#### [14] Implementing Self-Discover Reasoning for Trustworthy Medical Question Answering A Restricted-Retrieval Reasoning System (MedSAFE) for Reducing Hallucination in Clinical Question Answering

- **Authors:** Simin Kim
- **Year:** 2026
- **Venue:** unavailable
- **Type:** preprint (peer review: preprint)
- **Relevance:** 85/100 (Strongly relevant)
- **Score breakdown:** topic 35/40, question 24/30, method and domain 17/20, scope 9/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Restricted-retrieval system with Self-Discover reasoning and citations explicitly aimed at reducing clinical QA hallucination, evaluated via LLM-as-judge; very small evaluation.
- **Relevant concepts:** restricted retrieval, self-discover reasoning, citation attribution, LLM-as-a-judge, hallucination mitigation
- **Impact:** Too early to tell. Too recent to judge by citations (not cited so far).
- **Summary:** The abstract presents MedSAFE, a clinical question-answering system that adapts the Self-Discover reasoning framework and restricts evidence retrieval to PubMed, ClinicalTrials.gov, and the FDA, answering only from retrieved records with exposed reasoning traces and citations. The prototype was compared against ChatGPT and Gemini using an LLM-as-a-Judge protocol on ten clinical questions. The abstract reports results consistent with restricted retrieval and auditable reasoning improving trustworthiness, at the cost of slower and more narrowly scoped responses.
- **Key findings (as stated in the abstract):**
  - On a representative anticoagulation question (nonvalvular atrial fibrillation with stage 5 chronic kidney disease), MedSAFE scored 20 of 20, compared with 17 for Gemini and 15 for ChatGPT.
  - MedSAFE's largest relative advantages were in consistency and safety netting.
  - Restricting retrieval and making reasoning auditable came at the cost of slower and more narrowly scoped responses.
- **Methodology:** The prototype was evaluated with an LLM-as-a-Judge protocol against ChatGPT and Gemini on ten clinical questions of varying difficulty, scored on ten rubric dimensions worth two points each.
- **Limitations:** The abstract states limitations including a small evaluation set, a single judge model, and reliance on a demonstration rather than a controlled trial; it also notes slower and more narrowly scoped responses.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 0 (source: Crossref)
- **Source:** DOI [10.2139/ssrn.7145318](https://doi.org/10.2139/ssrn.7145318) | [publication page](https://doi.org/10.2139/ssrn.7145318)
- **Found via:** crossref
- **Verification:** verified (Record retrieved directly from Crossref, the DOI registration agency)

### 2025

#### [3] Enhancing Large Language Models for Improved Accuracy and Safety in Medical Question Answering: Comparative Study

- **Authors:** Dingqiao Wang, Jinguo Ye, Jingni Li, Jiangbo Liang, Qikai Zhang, Qiuling Hu, et al.
- **Year:** 2025
- **Venue:** JMIR medical education
- **Type:** journal-article (peer review: published-venue)
- **Relevance:** 95/100 (Highly relevant)
- **Score breakdown:** topic 38/40, question 28/30, method and domain 19/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Medical RAG framework with a fact and safety filter, directly measuring hallucination rates split into factuality and faithfulness across medical QA benchmarks.
- **Relevant concepts:** hallucination rate measurement, factuality vs faithfulness, fact/safety filter, MedQA/PubMedQA/MedMCQA, query rewriting
- **Impact:** High impact. In the top 10% most cited for its field and year (cited 22 times); published in a highly cited venue (22.4 citations per paper over two years).
- **Impact data (OpenAlex):** citation percentile 91; field-weighted citation impact 2.67 (1.0 is average); venue citation rate 22.4; venue on the CWTS core list
- **Summary:** The abstract reports a comparative study evaluating Med-RISE, a retrieval-augmented generation framework with query rewriting, local and real-time retrieval, summarization, and a fact and safety filter, against baseline LLMs for medical question answering. Med-RISE was integrated with four LLMs and tested on four multiple-choice medical datasets. The abstract reports improved accuracy and reduced hallucination rates across all models, presenting Med-RISE as a promising tool for clinical decision support.
- **Key findings (as stated in the abstract):**
  - Accuracy improvements ranged from 9.8% to 16.3% (mean 13%, SD 2.3%): 16.3%, 12.9%, 13%, and 9.8% for GPT-3.5, GPT-4, Vicuna-13B, and ChatGLM-6B, respectively.
  - Hallucination reductions ranged from 11.8% to 18% (mean 15.1%, SD 2.8%): 17.7%, 12.8%, 18%, and 11.8% for GPT-3.5, GPT-4, Vicuna-13B, and ChatGLM-6B, respectively.
  - Factuality hallucinations decreased by 13.5% and faithfulness hallucinations decreased by 5.8%.
- **Methodology:** Med-RISE was integrated with GPT-3.5, GPT-4, Vicuna-13B, and ChatGLM-6B and evaluated on MedQA, PubMedQA (original and revised), MedMCQA, and EYE500 between March 2024 and August 2024, measuring answer accuracy and factuality and faithfulness hallucination rates.
- **Limitations:** Not stated in the abstract.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 22 (source: OpenAlex)
- **Source:** DOI [10.2196/70190](https://doi.org/10.2196/70190) | [publication page](https://europepmc.org/article/MED/41329953) | [open-access copy](https://europepmc.org/articles/PMC12709156?pdf=render)
- **Found via:** europepmc
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record)

#### [5] VeReaFine: Iterative Verification Reasoning Refinement RAG for Hallucination-Resistant on Open-Ended Clinical QA

- **Authors:** Pakawat Phasook, Rapepong Pitijaroonpong, Jiramet Kinchagawat, Amrest Chinkamol, Tossaporn Saengja, Kiartnarin Udomlapsakul, et al.
- **Year:** 2025
- **Venue:** Workshop on Biomedical Language Processing (BioNLP)
- **Type:** conference-paper (peer review: published-venue)
- **Relevance:** 95/100 (Highly relevant)
- **Score breakdown:** topic 38/40, question 28/30, method and domain 19/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Verifier-RAG pipeline explicitly targeting hallucination in open-ended clinical QA with iterative verification and refinement of unsupported claims, evaluated on ClinIQLink.
- **Relevant concepts:** self-verification, hallucination mitigation, clinical QA, iterative retrieval, factuality
- **Impact:** Moderate impact. Cited more than 70% of comparable papers from its year (cited 4 times); venue averages 6.2 citations per paper over two years.
- **Impact data (OpenAlex):** citation percentile 70; field-weighted citation impact 0.50 (1.0 is average); venue citation rate 6.2
- **Summary:** The abstract reports VeReaFine, a Verifier-RAG pipeline for open-ended clinical question answering that interleaves retrieval, verification, and generation across up to three iterations. A two-stage dense retriever fetches and reranks passages, an 8B MedReason verifier filters them and issues feedback queries for missing evidence, and a 7B generator answers from vetted context before a final verification and refinement step. On the BioNLP 2025 ClinIQLink shared task, the abstract reports that the 7B generator with VeReaFine matches or surpasses a 32B medical model on open-ended reasoning metrics.
- **Key findings (as stated in the abstract):**
  - A 7B generator augmented with VeReaFine matches or surpasses a 32B medical model on open-ended reasoning metrics in the BioNLP 2025 ClinIQLink "LLM Lie-Detector" shared task.
  - VeReaFine reduced multi-hop inverse step-identification errors by 26%.
- **Methodology:** An iterative pipeline using BM-Retriever-410M and BM-Reranker-2B for retrieval, an 8B MedReason verifier for relevance filtering and feedback queries, and Qwen2.5-7B-Instruct for generation was evaluated on the BioNLP 2025 ClinIQLink shared task.
- **Limitations:** Not stated in the abstract.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 4 (source: OpenAlex)
- **Source:** DOI [10.18653/v1/2025.bionlp-share.34](https://doi.org/10.18653/v1/2025.bionlp-share.34) | [publication page](https://doi.org/10.18653/v1/2025.bionlp-share.34) | [open-access copy](https://aclanthology.org/2025.bionlp-share.34.pdf)
- **Found via:** openalex
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record)

### 2024

#### [12] Benchmarking Retrieval-Augmented Generation for Medicine

- **Authors:** Guangzhi Xiong, Qiao Jin, Zhiyong Lu, Aidong Zhang
- **Year:** 2024
- **Venue:** Findings of the Association for Computational Linguistics: ACL (Findings of ACL)
- **Type:** conference-paper (peer review: published-venue)
- **Relevance:** 87/100 (Strongly relevant)
- **Score breakdown:** topic 36/40, question 22/30, method and domain 19/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Introduces the MIRAGE benchmark and MedRAG toolkit, systematically evaluating retrieval design for medical QA; it frames RAG as hallucination mitigation but measures accuracy rather than hallucination directly.
- **Relevant concepts:** medical QA benchmarks, retrieval-augmented generation, retriever and corpus design, lost-in-the-middle
- **Impact:** Exceptional impact. In the top 1% most cited for its field and year (cited 1045 times); published in a highly cited venue (17.7 citations per paper over two years).
- **Impact data (OpenAlex):** citation percentile 100; field-weighted citation impact 60.94 (1.0 is average); venue citation rate 17.7
- **Summary:** The abstract addresses the lack of best practices for configuring RAG systems in medicine by proposing MIRAGE, a benchmark of 7,663 questions from five medical QA datasets, and the MedRAG toolkit. Large-scale experiments compared 41 combinations of corpora, retrievers, and backbone LLMs. The abstract reports that MedRAG improves accuracy of six LLMs by up to 18% over chain-of-thought prompting, and the authors present the evaluations as practical guidelines for medical RAG implementation.
- **Key findings (as stated in the abstract):**
  - MedRAG improves the accuracy of six different LLMs by up to 18% over chain-of-thought prompting, elevating GPT-3.5 and Mixtral to GPT-4-level performance.
  - The combination of various medical corpora and retrievers achieves the best performance.
  - A log-linear scaling property was observed in medical RAG.
  - "Lost-in-the-middle" effects were observed in medical RAG.
- **Methodology:** The authors built the MIRAGE benchmark (7,663 questions from five medical QA datasets) and ran experiments with over 1.8 trillion prompt tokens on 41 combinations of corpora, retrievers, and backbone LLMs using the MedRAG toolkit.
- **Limitations:** Not stated in the abstract.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 1045 (source: OpenAlex)
- **Source:** DOI [10.18653/v1/2024.findings-acl.372](https://doi.org/10.18653/v1/2024.findings-acl.372) | [publication page](https://doi.org/10.18653/v1/2024.findings-acl.372) | [open-access copy](https://aclanthology.org/2024.findings-acl.372.pdf)
- **Found via:** openalex
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record)

### 2023

#### [15] Almanac: Retrieval-Augmented Language Models for Clinical Medicine

- **Authors:** William Hiesinger, Cyril Zakka, Akash Chaurasia, Rohan Shad, Alex R. Dalal, Jennifer Lynn Kim, et al.
- **Year:** 2023
- **Venue:** Research Square
- **Type:** preprint (peer review: preprint)
- **Note:** older, highly cited work from outside the requested year range, included as background
- **Relevance:** 80/100 (Strongly relevant)
- **Score breakdown:** topic 34/40, question 22/30, method and domain 18/20, scope 6/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Retrieval-augmented LLM for clinical guideline QA with physician-rated factuality and safety directly matches the topic; it predates the 2024-2026 window.
- **Relevant concepts:** retrieval-augmented generation, clinical question answering, physician factuality evaluation, grounding in guidelines
- **Impact:** High impact. Cited 122 times (no field-normalised figure is available).
- **Summary:** The study develops Almanac, a retrieval-augmented large language model framework for medical guideline and treatment recommendations, motivated by LLMs' tendency to generate incorrect or toxic statements. It was evaluated on a novel dataset of 130 clinical scenarios by a panel of 5 board-certified and resident physicians. The abstract reports significant increases in factuality across all specialties, with improvements in completeness and safety.
- **Key findings (as stated in the abstract):**
  - Significant increases in factuality (mean of 18% at p-value &lt; 0.05) across all specialties.
  - Improvements in completeness and safety were reported.
- **Methodology:** Almanac was evaluated on a novel dataset of clinical scenarios (n = 130) assessed by a panel of 5 board-certified and resident physicians.
- **Limitations:** The abstract emphasises the importance of careful testing and deployment to mitigate the models' shortcomings but does not state specific limitations of the study.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 122 (source: OpenAlex)
- **Source:** DOI [10.21203/rs.3.rs-2883198/v1](https://doi.org/10.21203/rs.3.rs-2883198/v1) | [publication page](https://doi.org/10.21203/rs.3.rs-2883198/v1) | [open-access copy](https://www.researchsquare.com/article/rs-2883198/latest.pdf)
- **Found via:** openalex
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record)

## Literature synthesis

Each statement is labelled: _reported by authors_, _synthesized across papers_, or _inferred by PaperTrail_. Numbers in brackets refer to the reference list.

### Foundational and background work

- [15] Predates the search window and is labelled high impact; it established physician-evaluated retrieval augmentation for clinical recommendations with factuality, completeness and safety gains.
- [12] Labelled exceptional impact; it provides the MIRAGE benchmark and MedRAG toolkit, with configuration findings such as lost-in-the-middle and log-linear scaling that frame later medical RAG design.

### Year-by-year evolution

- **2023:** Early clinical RAG framework evaluated by a physician panel, showing factuality gains over unaugmented LLMs. [15]
- **2024:** Large-scale systematic benchmarking of medical RAG configurations (corpora, retrievers, LLMs) on multiple-choice QA. [12]
- **2025:** Multi-component RAG frameworks with query rewriting, safety filters and iterative verifier-guided retrieval. Work began to distinguish factuality from faithfulness hallucinations and to address open-ended clinical QA. [3, 5]
- **2026:** Work from this year falls into four strands: - Atomic-fact and claim-level verification with confidence or risk calibration. - Domain-specific guideline grounding with physician rating. - Critical examination of verifier reliability, blinding and traceability. - A systematic review calling for safety-oriented, prospective evaluation. [1, 2, 4, 6, 7, 8, 9, 10, 11, 13, 14]

### Major research themes

- **Benchmarking and configuring medical RAG:** Large-scale and comparative benchmarks of corpora, retrievers, LLMs and retrieval architectures, mostly measuring accuracy on medical QA datasets. [12, 3, 13, 9, 15]
- **Claim-level verification and self-correction:** Pipelines that decompose answers into atomic facts or claims and verify them with NLI or LLM verifiers, then revise or filter, iterating retrieval where evidence is missing. [1, 2, 4, 5, 11]
- **Guideline- and source-restricted grounding in specific clinical domains:** RAG grounded in curated guidelines or restricted authoritative sources for cardiology, oncology, diabetes, drugs, IBD and postoperative care, typically with physician evaluation. [2, 6, 7, 9, 10, 13, 14, 15]
- **Validity of hallucination measurement:** Work questioning how hallucination, faithfulness and citation accuracy are measured. It examines verifier precision and recall, judge–expert agreement, failed blinding, and traceability versus correctness. [2, 7, 9, 13, 8]
- **Safety, answerability and deployment readiness:** Emphasis on abstention, risk calibration, safety netting, emergency-intent handling and the need for human oversight and prospective validation. [11, 8, 13, 14, 6, 7]

### Common methodologies

- Physician or expert rubric-based rating of generated answers on criteria such as accuracy, safety, completeness and faithfulness, often with inter-rater reliability reported. Some studies derive hallucination from an accuracy threshold. [1, 6, 7, 9, 13, 15] _(synthesized across papers)_
- Automated hallucination metrics: NLI-based unsupported-response rates, faithfulness and factual-accuracy scores, and factuality versus faithfulness hallucination rates. [3, 4, 10] _(synthesized across papers)_
- LLM-as-a-judge scoring, sometimes calibrated against experts (Spearman ρ = 0.81 in one study) and sometimes used alone. [9, 13, 14] _(synthesized across papers)_
- Retrieval and citation metrics: recall@k, context recall and precision, citation groundedness, and verification that cited PMIDs exist. [7, 9, 13] _(synthesized across papers)_
- Paired within-model comparisons with and without retrieval, and ablations across retrieval configurations or architectures. [2, 6, 7, 9, 13] _(synthesized across papers)_
- Accuracy on established multiple-choice medical QA benchmarks such as MedQA, PubMedQA, MedMCQA and BioASQ. [3, 4, 12] _(synthesized across papers)_
- Manual auditing of verifier decisions to estimate verifier precision, recall and the miss rate on accepted claims. [2] _(reported by authors)_

### Emerging approaches

- Atomic-fact decomposition with per-fact verification, correction and source tracing for fact-level explainability. [1, 2] _(synthesized across papers)_
- Confidence-aware and risk-tiered conformal calibration that lets a system answer, redact unsupported claims, or abstain and escalate. [4, 11] _(synthesized across papers)_
- Iterative, verifier-guided retrieval in which feedback queries fetch missing evidence, enabling smaller generators to match larger medical models. [5] _(reported by authors)_
- Graph-based and hybrid symbolic–neural retrieval, though one comparison found little added benefit over vector RAG. [8, 13] _(synthesized across papers)_
- Locally deployable open-weight models with guideline grounding for low-resource languages and privacy-sensitive settings. [6, 7] _(synthesized across papers)_
- Measuring the measurement itself: repeated verifier runs, blinding checks and separating traceability from clinical correctness. [2, 7, 9] _(synthesized across papers)_

### Areas of agreement

- Retrieval grounding generally reduces hallucination or unsupported claims relative to non-retrieval LLMs, especially in guideline-based tasks. [3, 4, 6, 8, 9, 10, 15] _(synthesized across papers)_
- Residual hallucinations persist even with retrieval and verification, so human or clinical oversight remains necessary. [2, 6, 8, 9, 13] _(synthesized across papers)_
- Gains from retrieval are largest for weaker base models, and base-model choice matters as much as retrieval. [6, 9] _(synthesized across papers)_
- Verification layers added on top of retrieval further reduce hallucinations beyond conventional RAG. [1, 4, 5] _(synthesized across papers)_
- Current evaluation lacks prospective clinical validation, and stronger safety-oriented evaluation is needed before deployment. [8, 11, 13, 14] _(synthesized across papers)_

### Areas of disagreement

- Whether RAG reliably improves clinical correctness and safety is contested. Several studies report large gains, while a perioperative IBD study found inconsistent accuracy gains, no reliable safety benefit and reduced faithfulness for one model. [7, 9, 10] _(synthesized across papers)_
- Claim-level verification is presented as a strong mitigation with high detection rates, yet a manual audit found only about half of flagged claims were true hallucinations, low single-run recall, and errors introduced by correction. [1, 2] _(synthesized across papers)_
- The value of retrieval architecture is unclear. One study reports that combining corpora and retrievers matters for performance, while another found that augmentation itself, not graph versus vector architecture, explained most of the difference. [12, 13] _(inferred by PaperTrail)_

### Limitations of existing research

- Claim-level verifiers, which several mitigation pipelines depend on, are themselves unreliable: in an ESC cardiology study only 44.7-50.6% of flagged claims were true hallucinations, single-run recall was 35.6-41.2%, verifier agreement was moderate (kappa = 0.505), and 35% of genuine final errors were introduced by correction. [2] _(reported by authors)_
- Evaluation practice is largely retrospective and metric-driven, with limited clinician involvement and no prospective clinical outcome studies, according to a systematic review of 30 studies. Several primary studies likewise call for prospective validation or human oversight. [8, 9, 13, 14] _(synthesized across papers)_
- Hallucination is often scored by an LLM-as-a-judge, sometimes a single judge model or the same model family used for generation, rather than by independent clinical adjudication. One study notes that judge-expert agreement may reflect shared calibration rather than independence from expert bias. [9, 13, 14] _(synthesized across papers)_
- Blinding of human raters is difficult because retrieval-augmented answers are recognizable: experts identified them with 98.5% accuracy. This weakens human-rated comparisons between RAG and no-RAG conditions. [9] _(reported by authors)_
- Many evaluation sets are small and narrow in domain: 10 questions, 40 questions, 50 questions, 150 questions, 160 questions and 130 scenarios. Each typically covers a single guideline or specialty, which limits how far the results generalize. [14, 6, 7, 9, 10, 2, 15] _(synthesized across papers)_
- No configuration eliminated hallucination, and residual errors after RAG were described as specific, confident and potentially harmful. Residual hallucinations despite retrieved context recur as a failure mode across the literature. [6, 8, 9] _(synthesized across papers)_
- Evidence traceability does not ensure clinical reliability. Authentic PubMed references accompanied incorrect or unsafe conclusions, patient safety showed no reliable benefit from RAG, and faithfulness decreased with RAG for one model. [7] _(reported by authors)_
- Benefits of retrieval depend heavily on the base model. Accuracy gains were concentrated in weaker models and were small or non-significant for strong ones. [6, 7, 9] _(synthesized across papers)_
- Some proposed safety frameworks, such as risk-calibrated abstention, remain unvalidated protocol papers without empirical results. [11] _(reported by authors)_
- Hallucination is defined and measured inconsistently across studies, which makes comparison difficult. Examples include NLI-based unsupported-response rates, an accuracy threshold below 0.70, factuality versus faithfulness hallucination rates, citation groundedness, and benchmark accuracy. [3, 4, 6, 9, 12, 8] _(synthesized across papers)_

### Potential research gaps

> Potential gaps are hypotheses inferred from the papers retrieved in this search window. A topic missing from these results may still be well studied elsewhere; check before claiming novelty.

- The retrieved papers do not appear to address how to calibrate or validate the verifiers used in verify-and-revise pipelines across settings. This is motivated by evidence that verifier reliability, not generation, is the limiting factor, while other pipelines report gains using NLI or LLM verifiers without auditing them. [2, 1, 4, 5] _(inferred by PaperTrail)_
- The retrieved papers do not appear to link hallucination metrics to patient-level clinical outcomes or prospective deployment. The review found no prospective outcome studies, and several studies call for prospective validation. [8, 13, 9] _(inferred by PaperTrail)_
- The retrieved papers do not appear to offer a standardized, shared taxonomy and metric suite for clinical hallucination that separates traceability, faithfulness, correctness and safety. This is motivated by divergent operationalizations and by the finding that these dimensions can diverge. [3, 4, 6, 7, 8] _(inferred by PaperTrail)_
- The retrieved papers appear to offer limited empirical evaluation of answerability control and abstention, meaning refusing or escalating when evidence is insufficient, in clinical RAG. The idea is proposed but not tested, and emergency-intent and out-of-scope handling remained weak. [11, 13] _(inferred by PaperTrail)_
- The retrieved papers include little work on non-English and low-resource clinical settings, with one Bangla diabetes study as the exception. It is unclear whether findings from English benchmarks transfer. [6, 12] _(inferred by PaperTrail)_
- The retrieved papers do not appear to isolate which retrieval-design components drive hallucination reduction. One study argues that augmentation itself, not architecture, explains most gains and calls for formal ablations. Other work reports lost-in-the-middle effects and benefits from combining corpora. [13, 12, 8] _(inferred by PaperTrail)_

### Suggested future research directions

- Develop verifier-audit protocols that report the verifier's precision and recall against human judgment. Explore ensembles, such as multi-run unions that raised recall to 71-80%, and guard against errors introduced during correction. [2, 1, 4] _(inferred by PaperTrail)_
- Conduct prospective, clinician-in-the-loop evaluations on authentic patient messages and clinical workflows, measuring safety outcomes rather than benchmark accuracy alone. [8, 13, 6] _(inferred by PaperTrail)_
- Design evaluation protocols that report citation authenticity, citation support and faithfulness, clinical correctness, and harm as separate metrics. Use condition-blind or independent adjudication to address blinding failures and the risk that an LLM judge shares bias with experts. [7, 9, 13] _(inferred by PaperTrail)_
- Empirically validate risk-tiered abstention and redaction policies with conformal calibration on public biomedical QA datasets and in governed clinical review. [11, 4] _(inferred by PaperTrail)_
- Build larger, multi-specialty and multilingual clinical long-form QA benchmarks with claim-level hallucination annotation. These would complement multiple-choice benchmarks and small single-guideline sets. [12, 3, 6, 9, 10] _(inferred by PaperTrail)_
- Run controlled ablations across base model strength, retriever type, corpus and graph components to determine when retrieval reduces hallucination. Studies suggest this depends on the base model and that retrieval architecture may matter less than augmentation itself. [6, 9, 13, 12] _(inferred by PaperTrail)_

### Recommended reading order

1. [8] Systematic review that maps architectures, evidence for mitigation and evaluation gaps.
2. [15] Early, high-impact clinical RAG study that sets up the physician-evaluated factuality paradigm.
3. [12] Exceptional-impact benchmark and toolkit that offers medical RAG configuration guidance.
4. [3] Shows a multi-component RAG framework and separates factuality from faithfulness hallucination.
5. [1] High-impact atomic fact-checking approach to reduction and explainability.
6. [2] Essential counterpoint auditing how reliable claim-level verifiers actually are.
7. [9] Careful benchmark that addresses blinding, judge calibration and citation groundedness.
8. [7] Shows that traceable sources do not ensure correct or safe answers.
9. [4] NLI-based, confidence-aware verification with quantified unsupported-response rates.
10. [11] Framework for abstention and risk calibration that points to future evaluation designs.

## References

[1] Juraj Vladika, Annika Domres, Mai Nguyen, Rebecca Moser, Jana Nano, Felix Busch, et al. (2026). Improving Reliability and Explainability of Medical Question Answering Through Atomic Fact-Checking in Retrieval-Augmented Large Language Models: Creation and Validation Study. Journal of medical Internet research. https://doi.org/10.2196/92090

[2] Ilkin Masimov, Rufana Baghirli, Muhammad Rashid (2026). Mitigating Hallucinations in Medical Question Answering on ESC Cardiology Guidelines: Evaluation and Retrieval Optimization. arXiv. https://arxiv.org/abs/2611.34427

[3] Dingqiao Wang, Jinguo Ye, Jingni Li, Jiangbo Liang, Qikai Zhang, Qiuling Hu, et al. (2025). Enhancing Large Language Models for Improved Accuracy and Safety in Medical Question Answering: Comparative Study. JMIR medical education. https://doi.org/10.2196/70190

[4] K. S. Reddy, Shirina Samreen (2026). Hybrid retrieval–verification framework for hallucination reduction in medical LLMs. Scientific Reports. https://doi.org/10.1038/s41598-026-75909-y

[5] Pakawat Phasook, Rapepong Pitijaroonpong, Jiramet Kinchagawat, Amrest Chinkamol, Tossaporn Saengja, Kiartnarin Udomlapsakul, et al. (2025). VeReaFine: Iterative Verification Reasoning Refinement RAG for Hallucination-Resistant on Open-Ended Clinical QA. Workshop on Biomedical Language Processing (BioNLP). https://doi.org/10.18653/v1/2025.bionlp-share.34

[6] Kamrul Nahid, Mahfuz Anam, Md. Shahadat Hossain, Omma Hafsa Any, K. M. Rockybul Hassan, Md. Musfique Anwar (2026). BanglaDiaHallu: Hallucinations of large language models and the effect of guideline-grounded retrieval-augmented generation in Bangla diabetes question answering. medRxiv. https://doi.org/10.64898/2026.10.14.26365587

[7] Wenjing Hu, Yaoyao Cai, Liang Sun, Baojun Huang (2026). Authentic Sources, Potentially Unsafe Conclusions: Evidence Traceability Does Not Ensure Clinical Reliability in Retrieval-Augmented Generation for Perioperative IBD. Journal of multidisciplinary healthcare. https://doi.org/10.2147/jmdh.s640102

[8] Sumit Barua, Charles Barnabas Rodgers (2026). Retrieval-Augmented Large Language Models for Clinical Decision Support: A Systematic Review of Hallucination Mitigation and Evidence Grounding. https://doi.org/10.21203/rs.3.rs-9741159/v1

[9] Andreas Vollmer, Lara Schorn, Felix Schrader, Norbert Kübler, Christoph K. Sproll, Michael Vollmer, et al. (2026). A Self-Controlled Benchmark of Retrieval-Augmented Generation for Large Language Models on Clinical Guideline Questions. Diagnostics. https://doi.org/10.3390/diagnostics16152456

[10] Pratik Kumar, Rajat Verma (2026). Retrieval-Augmented Generation for Reducing Hallucinations in Drug-Related Question Answering Systems. Research Square. https://doi.org/10.21203/rs.3.rs-10186581/v1

[11] Prudvi Saisaran Ponduru (2026). CARE-RAG: Clinically Aligned Risk-Calibrated Evidence-Aware Retrieval-Augmented Generation for Safe Medical Question Answering. INTERANTIONAL JOURNAL OF SCIENTIFIC RESEARCH IN ENGINEERING AND MANAGEMENT. https://doi.org/10.55041/ijsrem62213

[12] Guangzhi Xiong, Qiao Jin, Zhiyong Lu, Aidong Zhang (2024). Benchmarking Retrieval-Augmented Generation for Medicine. Findings of the Association for Computational Linguistics: ACL (Findings of ACL). https://doi.org/10.18653/v1/2024.findings-acl.372

[13] Srinivasagam Prabha, Bernardo G Collaco, Carina Rosa Malena, Syed Ali Haider, Nadia Wood, Antonio Jorge Forte (2026). Graph-Enhanced Retrieval-Augmented Generation for Postoperative Patient Question Answering: A Comparative Evaluation of Knowledge Graph, Retrieval-Augmented Generation, and Hybrid GraphRAG Approaches. Bioengineering (Basel, Switzerland). https://doi.org/10.3390/bioengineering13101097

[14] Simin Kim (2026). Implementing Self-Discover Reasoning for Trustworthy Medical Question Answering A Restricted-Retrieval Reasoning System (MedSAFE) for Reducing Hallucination in Clinical Question Answering. https://doi.org/10.2139/ssrn.7145318

[15] William Hiesinger, Cyril Zakka, Akash Chaurasia, Rohan Shad, Alex R. Dalal, Jennifer Lynn Kim, et al. (2023). Almanac: Retrieval-Augmented Language Models for Clinical Medicine. Research Square. https://doi.org/10.21203/rs.3.rs-2883198/v1

## How this search was run

- **Queries:** `retrieval-augmented generation for clinical question answering`; `retrieval-augmented generation clinical question answering hallucination`; `medical large language model hallucination evaluation metrics`; `RAG faithfulness factuality biomedical QA benchmark`; `reducing hallucination medical LLM retrieval grounding`
- **openalex:** 5 queries, 74 records
- **crossref:** 5 queries, 75 records
- **arxiv:** 5 queries, 75 records
- **europepmc:** 5 queries, 73 records
- **semanticscholar:** skipped (SEMANTIC_SCHOLAR_API_KEY is not set (keyless access is rate limited))
- **Pipeline:** 313 records retrieved, 247 after de-duplication, 70 scored, 15 selected; 12 LLM calls
- **Filters:** year from: 2024, year to: 2026, max results: 15, min relevance: 40, peer review: any, open access only: False, include foundational: True

### Limitations of this search

- 231 candidate works matched the filters; 54 were assessed for relevance: those with the strongest keyword match, plus up to 9 of the most cited among the rest.
- Impact levels come from OpenAlex citation and venue data. They show how much attention a paper and its venue have received, not whether it is correct, and they say little about papers from the last year or two.
- Results are limited to works published 2024-2026 that the searched providers index; this is not an exhaustive review.
- Up to 5 older, highly cited works may be included as background reading; that search is limited to OpenAlex and is not a complete history of the field.

---
Generated by PaperTrail 0.1.0. Session `20261222-164521-825338`.
