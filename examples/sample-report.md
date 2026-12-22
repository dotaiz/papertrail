# PaperTrail research report: retrieval-augmented generation for clinical question answering

_Follow the evidence. Discover the research._

- **Research question:** How is hallucination measured and reduced?
- **Search date:** 2026-12-22T19:48:21+00:00
- **Publication window:** 2024-2026
- **Papers in this report:** 15 (requested up to 15, minimum relevance 40)
- **LLM:** anthropic / claude-opus-5-5

> Relevance scores are explainable estimates of how well a paper matches the question. Impact levels are a separate indicator built from citation and venue data; neither says whether a paper is correct. Summaries are based on abstracts only; PaperTrail has not read the full papers. Check the original publications before citing.

## Topic and scope

In scope are RAG and related grounding approaches applied to clinical, biomedical or health question answering, with emphasis on hallucination evaluation metrics, benchmarks, human and automated factuality assessment, and mitigation techniques such as retrieval design, citation grounding, verification and self-correction. General-domain RAG hallucination work is relevant only where it is applied to or evaluated on medical data. Out of scope are non-generative clinical decision support systems and LLM applications that do not involve question answering or factuality concerns.

**Key concepts:** retrieval-augmented generation, hallucination, clinical question answering, factual consistency and faithfulness evaluation, grounding and citation attribution, large language models in medicine, hallucination mitigation, medical QA benchmarks

## Executive summary

This body of work examines how retrieval-augmented generation (RAG) and related grounding methods affect hallucination in clinical and biomedical question answering, and how hallucination is measured. Early work showed that retrieval over clinical sources raised physician-rated factuality [15], and a large benchmark study set up systematic comparison of corpora, retrievers and backbone models [8]. A dedicated benchmark showed that detecting medical hallucinations remains hard for current LLMs [14]. Most 2026 studies are small, domain-specific evaluations. They ground answers in guidelines or curated knowledge bases for cardiology [1], oncology [2, 6], IBD surgery [3], diabetes in Bangla [4], pharmacology [5] and obstetrics [10]. Across these settings they generally report large drops in hallucination rates [4, 5, 6, 12]. The field is also becoming more critical of its own measurements. Evidence traceability (real, retrievable citations) does not guarantee clinical correctness or safety [3, 9]. Claim-level verify-and-revise pipelines are limited by how reliable the verifier is, and the correction step can introduce new errors [1]. LLM-as-judge evaluations share calibration with human raters, and blinding of human raters can fail [6]. Base-model choice can matter as much as retrieval [4]. No configuration studied was hallucination-free [4, 6]. Newer directions include atomic fact-checking [2], answerability control with abstention and conformal calibration [7], and source-restricted reasoning [11]. Reviews and surveys summarise RAG as a stronger safety lever than fine-tuning [12, 13]. Most evidence comes from abstracts of small studies, often using 10–160 questions.

## Most relevant publications

| # | Relevance | Impact | Year | Title | Verification |
|---|---:|---|---|---|---|
| [1] | 99/100 | Too early to tell | 2026 | Mitigating Hallucinations in Medical Question Answering on ESC Cardiology Guidelines: Evaluation and Retrieval Optimization | verified |
| [2] | 96/100 | High impact | 2026 | Improving Reliability and Explainability of Medical Question Answering Through Atomic Fact-Checking in Retrieval-Augmented Large Language Models: Creation and Validation Study | verified |
| [3] | 95/100 | Moderate impact | 2026 | Authentic Sources, Potentially Unsafe Conclusions: Evidence Traceability Does Not Ensure Clinical Reliability in Retrieval-Augmented Generation for Perioperative IBD | verified |
| [4] | 93/100 | Too early to tell | 2026 | BanglaDiaHallu: Hallucinations of large language models and the effect of guideline-grounded retrieval-augmented generation in Bangla diabetes question answering | verified |
| [5] | 89/100 | Too early to tell | 2026 | Retrieval-Augmented Generation for Reducing Hallucinations in Drug-Related Question Answering Systems | verified |
| [6] | 88/100 | Moderate impact | 2026 | A Self-Controlled Benchmark of Retrieval-Augmented Generation for Large Language Models on Clinical Guideline Questions | verified |
| [7] | 88/100 | Limited impact so far | 2026 | CARE-RAG: Clinically Aligned Risk-Calibrated Evidence-Aware Retrieval-Augmented Generation for Safe Medical Question Answering | verified |
| [8] | 87/100 | Exceptional impact | 2024 | Benchmarking Retrieval-Augmented Generation for Medicine | verified |
| [9] | 87/100 | Moderate impact | 2026 | Evidence-based clinical question answering using retrieval-augmented generation (RAG) and open-source large language models | verified |
| [10] | 85/100 | Limited impact so far | 2025 | Evaluating Retrieval-Augmented Generation Architectures for Clinical Guideline Question Answering: A Case Study in Obstetrics | verified |

### Where to start

Papers that are both a strong match for the question and well regarded (relevance of 75 or more, with high or exceptional impact):

- [8] Benchmarking Retrieval-Augmented Generation for Medicine (2024): In the top 1% most cited for its field and year (cited 1045 times); published in a highly cited venue (17.7 citations per paper over two years).
- [14] MedHallu: A Comprehensive Benchmark for Detecting Medical Hallucinations in Large Language Models (2025): In the top 1% most cited for its field and year (cited 145 times); published in a highly cited venue (22.6 citations per paper over two years).
- [2] Improving Reliability and Explainability of Medical Question Answering Through Atomic Fact-Checking in Retrieval-Augmented Large Language Models: Creation and Validation Study (2026): In the top 10% most cited for its field and year (cited 13 times); published in a highly cited venue (13.2 citations per paper over two years).
- [15] Almanac: Retrieval-Augmented Language Models for Clinical Medicine (2023, older work outside the requested year range): Cited 122 times (no field-normalised figure is available).

## Publications by year

### 2026

#### [1] Mitigating Hallucinations in Medical Question Answering on ESC Cardiology Guidelines: Evaluation and Retrieval Optimization

- **Authors:** Ilkin Masimov, Rufana Baghirli, Muhammad Rashid
- **Year:** 2026
- **Venue:** arXiv
- **Type:** preprint (peer review: preprint)
- **Relevance:** 99/100 (Highly relevant)
- **Score breakdown:** topic 39/40, question 30/30, method and domain 20/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Directly measures hallucination in guideline-grounded cardiology QA with claim-level verify-and-revise pipelines, human audits of verifier reliability, and retrieval optimization.
- **Relevant concepts:** claim-level verification, self-correction, human factuality audit, retrieval configuration, hallucination benchmark
- **Impact:** Too early to tell. Too recent to judge by citations (not cited so far).
- **Summary:** The abstract reports a study that measured, claim by claim against human judgement, how a verify-and-revise hallucination-mitigation pipeline fails in medical QA grounded in ESC cardiology guidelines. The authors built a 160-question dataset and a hand-verified guideline retrieval corpus, ran a five-stage pipeline under several retrieval configurations, and audited verifier decisions manually. They conclude that claim-level verification reduces hallucinated content by an order of magnitude, but that verifier reliability, not generation, is the limiting factor and must be measured rather than assumed.
- **Key findings (as stated in the abstract):**
  - Only 44.7-50.6% of flagged claims were true hallucinations, and 35% of genuine final errors were introduced by correction even though correction loops converged in 85.2-95.1% of cases.
  - Single-run true-hallucination recall was 35.6-41.2%, while the three-run union reached 71-80%.
  - Verifier agreement was moderate (kappa = 0.505).
  - The blind probe estimated the accepted-claim miss rate at 3.2% (95% CI 0.7-6.7%), and the final genuine-error rate was 1.7% of answers.
- **Methodology:** The abstract states that a five-stage pipeline was run on 160 internist-approved questions (100 patient vignettes from 89 de-identified cases and 60 fact-based) over four ESC guidelines, using a 627-record corpus at two chunk granularities, under four retrieval configurations and three runs (1920 arm-runs), with manual audit of all 606 first-pass refuted claims, an independent judge re-judging 906 decisions, and blind expert review of 100 accepted claims.
- **Limitations:** The abstract identifies limited verifier reliability as the limiting factor of such pipelines, noting that many flagged claims were not true hallucinations, that single-run recall was low, and that some errors were introduced by correction.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 0 (source: OpenAlex)
- **Source:** [publication page](https://arxiv.org/abs/2611.34427) | [open-access copy](https://arxiv.org/pdf/2611.34427)
- **Found via:** arxiv
- **Verification:** verified (Record retrieved directly from arXiv, the repository of record)

#### [2] Improving Reliability and Explainability of Medical Question Answering Through Atomic Fact-Checking in Retrieval-Augmented Large Language Models: Creation and Validation Study

- **Authors:** Juraj Vladika, Annika Domres, Mai Nguyen, Rebecca Moser, Jana Nano, Felix Busch, et al.
- **Year:** 2026
- **Venue:** Journal of medical Internet research
- **Type:** journal-article (peer review: published-venue)
- **Relevance:** 96/100 (Highly relevant)
- **Score breakdown:** topic 38/40, question 29/30, method and domain 19/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Atomic fact-checking within RAG decomposes answers, verifies and corrects each fact against guidelines, evaluated with expert readers and the AMEGA benchmark—core mitigation and measurement.
- **Relevant concepts:** atomic fact-checking, self-correction, RAG, AMEGA benchmark, citation linkage
- **Impact:** High impact. In the top 10% most cited for its field and year (cited 13 times); published in a highly cited venue (13.2 citations per paper over two years).
- **Impact data (OpenAlex):** citation percentile 97; field-weighted citation impact 6.61 (1.0 is average); venue citation rate 13.2; venue on the CWTS core list
- **Summary:** The abstract reports an atomic fact-checking framework for medical long-form question answering within a retrieval-augmented generation setup. LLM answers are decomposed into atomic facts, each verified against a knowledge base of medical guidelines and corrected if false, with each fact linked to supporting sources. The framework was evaluated with medical expert assessments and automated benchmarks across several datasets and open-source models. The authors report reduced hallucinations, improved factual accuracy and fact-level explainability, with the largest gains on real tumor board questions.
- **Key findings (as stated in the abstract):**
  - The framework achieved up to a 50% overall answer improvement.
  - The framework achieved an 80% hallucination detection rate.
  - The gain was strongest on real tumor-board questions, described as the most challenging dataset.
  - Each atomic fact could be traced back to the most relevant chunks in the database, providing fact-level explainability.
- **Methodology:** The abstract states that answers were decomposed into atomic facts and checked against a guideline knowledge base within a RAG framework, with strategies tuned on a prostate cancer validation Q&A set and the final pipeline evaluated through multireader expert assessment, the AMEGA benchmark, a radiooncologic test set, anonymized real-world tumor board cases and a neurology Q&A set, comparing generalist open-source models with their medical fine-tuned counterparts.
- **Limitations:** Not stated in the abstract.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 13 (source: OpenAlex)
- **Source:** DOI [10.2196/92090](https://doi.org/10.2196/92090) | [publication page](https://europepmc.org/article/MED/42770666) | [open-access copy](https://europepmc.org/articles/PMC13595421?pdf=render)
- **Found via:** europepmc
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record)

#### [3] Authentic Sources, Potentially Unsafe Conclusions: Evidence Traceability Does Not Ensure Clinical Reliability in Retrieval-Augmented Generation for Perioperative IBD

- **Authors:** Wenjing Hu, Yaoyao Cai, Liang Sun, Baojun Huang
- **Year:** 2026
- **Venue:** Journal of multidisciplinary healthcare
- **Type:** journal-article (peer review: published-venue)
- **Relevance:** 95/100 (Highly relevant)
- **Score breakdown:** topic 38/40, question 28/30, method and domain 19/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Directly evaluates RAG hallucination in clinical QA using physician-rated faithfulness, accuracy and safety, plus PMID citation verification. It shows that authentic citations do not ensure correctness.
- **Relevant concepts:** faithfulness evaluation, citation traceability, human expert assessment, clinical RAG benchmark, hallucination
- **Impact:** Moderate impact. Venue averages 4.9 citations per paper over two years; too recent to judge by citations (not cited so far).
- **Impact data (OpenAlex):** citation percentile 0; field-weighted citation impact 0.00 (1.0 is average); venue citation rate 4.9; venue on the CWTS core list
- **Summary:** The abstract reports an evaluation of whether full-text-enriched RAG improves the clinical reliability of locally deployed 8B LLMs for perioperative inflammatory bowel disease question answering. Two models were compared under no-retrieval and RAG conditions on a 50-question benchmark scored by three physicians, and retrieved PubMed identifiers were checked against PubMed. All retrieved references existed, but RAG did not consistently improve clinical correctness or safety. The authors conclude that evidence traceability and clinical reliability should be evaluated separately.
- **Key findings (as stated in the abstract):**
  - All retrieved PMIDs existed in PubMed (236 verifications; 187 unique).
  - RAG significantly improved Qwen3 accuracy (Δ=+0.44, P&lt;0.001) but not DeepSeek accuracy (Δ=+0.21, P=0.09).
  - Patient safety showed no reliable benefit from RAG.
  - Faithfulness decreased significantly with RAG on Qwen3 (Δ=-0.24, P&lt;0.001), with a significant model-by-retrieval interaction.
- **Methodology:** The abstract states that a locally deployed full-text IBD perioperative knowledge base and a 50-question high-difficulty benchmark were used to evaluate Qwen3-VL-8B and DeepSeek-R1-Distill-Llama-8B under matched no-retrieval and RAG conditions, with three physicians scoring accuracy, safety and faithfulness under a source-blinded, format-homogeneous protocol and retrieved PMIDs verified against PubMed.
- **Limitations:** The abstract notes that additional model-external safety mechanisms may be warranted in high-risk settings but require independent validation.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 0 (source: Europe PMC)
- **Source:** DOI [10.2147/jmdh.s640102](https://doi.org/10.2147/jmdh.s640102) | [publication page](https://europepmc.org/article/MED/42992190) | [open-access copy](https://europepmc.org/articles/PMC13738261?pdf=render)
- **Found via:** europepmc
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record)

#### [4] BanglaDiaHallu: Hallucinations of large language models and the effect of guideline-grounded retrieval-augmented generation in Bangla diabetes question answering

- **Authors:** Kamrul Nahid, Mahfuz Anam, Md. Shahadat Hossain, Omma Hafsa Any, K. M. Rockybul Hassan, Md. Musfique Anwar
- **Year:** 2026
- **Venue:** medRxiv
- **Type:** preprint (peer review: preprint)
- **Relevance:** 93/100 (Highly relevant)
- **Score breakdown:** topic 37/40, question 27/30, method and domain 19/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Directly measures hallucination rates via physician ratings in Bangla diabetes QA and quantifies reduction from guideline-grounded hybrid RAG.
- **Relevant concepts:** guideline-grounded RAG, hallucination rate, physician evaluation, hybrid dense/sparse retrieval, diabetes QA
- **Impact:** Too early to tell. Too recent to judge by citations (cited once so far).
- **Summary:** The abstract reports a study measuring hallucinations of locally deployable open-weight LLMs in Bangla diabetes question answering and testing whether RAG grounded in Bangladesh's National Guideline on Diabetes Mellitus reduces them. Four models and a RAG system (BanglaDiaRAG, built on Qwen3.5-9B) answered 40 patient questions, with responses rated by two physicians. Guideline grounding substantially lowered the hallucination rate of the base model, but base model choice mattered as much as retrieval and no configuration was hallucination-free.
- **Key findings (as stated in the abstract):**
  - Hallucination rates were 2.5% for Gemma-4-26B-A4B, 3.8% for TigerLLM-9B, 22.5% for Qwen3.6-35B-A3B and 77.5% for Qwen3.5-9B.
  - Guideline grounding lowered the rate of Qwen3.5-9B to 11.3% (difference − 66.3 percentage points; 95% CI − 76.3 to − 55.0) and raised every criterion by 0.24 to 0.38 points (Holm-adjusted p &lt; 0.001).
  - BanglaDiaRAG outscored Qwen3.6-35B-A3B on all five criteria and matched or exceeded TigerLLM-9B, but remained below Gemma-4-26B-A4B in safety, readability and reliability.
  - BanglaDiaRAG's residual errors were specific, confident and potentially harmful.
- **Methodology:** The abstract states that 40 patient questions across six clinical sub-domains were each answered twice under zero-shot prompting by four LLMs and by a RAG system using hybrid dense (BGE-M3) and sparse (BM25) retrieval from a physician-reviewed Bangla guideline knowledge base, with two physicians rating 400 de-identified responses by consensus on five criteria on a 0–1 scale and classifying responses with accuracy below 0.70 as hallucinated.
- **Limitations:** The abstract states that no configuration was free of hallucination, that residual errors were potentially harmful, and that clinical oversight remains essential before patient-facing use.
- **Check:** Figure '40' does not appear in the abstract; check the paper
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 1 (source: OpenAlex)
- **Source:** DOI [10.64898/2026.10.14.26365587](https://doi.org/10.64898/2026.10.14.26365587) | [publication page](https://doi.org/10.64898/2026.10.14.26365587) | [open-access copy](https://www.medrxiv.org/content/medrxiv/early/2026/10/17/2026.10.14.26365587.full.pdf)
- **Found via:** openalex, europepmc
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record; Listed under the same identifier by 2 sources: openalex, europepmc)

#### [5] Retrieval-Augmented Generation for Reducing Hallucinations in Drug-Related Question Answering Systems

- **Authors:** Pratik Kumar, Rajat Verma
- **Year:** 2026
- **Venue:** Research Square
- **Type:** preprint (peer review: preprint)
- **Relevance:** 89/100 (Strongly relevant)
- **Score breakdown:** topic 35/40, question 26/30, method and domain 18/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** RAG pipeline for drug QA reporting hallucination rate, faithfulness and factual accuracy reductions with citation-verified knowledge base and re-ranking.
- **Relevant concepts:** RAG, hallucination rate, faithfulness, cross-encoder re-ranking, citation grounding
- **Impact:** Too early to tell. Too recent to judge by citations (not cited so far).
- **Summary:** The abstract reports a RAG pipeline for pharmaceutical question answering that grounds LLM responses in a curated, citation-verified pharmaceutical knowledge base. The system uses Sentence-BERT dense retrieval, FAISS indexing, cross-encoder re-ranking and Llama 3.2 generation, evaluated on a purpose-built 150-question dataset. The authors report reduced hallucination rates and improved faithfulness and factual accuracy, and present an open, reproducible evaluation framework.
- **Key findings (as stated in the abstract):**
  - The RAG system reduced the hallucination rate from 47.8% to 12.3%, a 74.3% relative reduction.
  - Faithfulness improved from 0.52 to 0.87.
  - Factual Accuracy improved from 0.54 to 0.89.
  - In a warfarin–ibuprofen interaction case study, RAG responses provided verifiable, citation-grounded information where the baseline produced potentially life-threatening misinformation.
- **Methodology:** The abstract states that a pipeline combining Sentence-BERT dense passage retrieval, FAISS vector indexing, cross-encoder re-ranking and Llama 3.2 generation was evaluated on a purpose-built dataset of 150 drug-related question–answer pairs spanning ten commonly used medications, plus a clinical case study.
- **Limitations:** Not stated in the abstract.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 0 (source: Europe PMC)
- **Source:** DOI [10.21203/rs.3.rs-10186581/v1](https://doi.org/10.21203/rs.3.rs-10186581/v1) | [publication page](https://doi.org/10.21203/rs.3.rs-10186581/v1) | [open-access copy](https://www.researchsquare.com/article/rs-10186581/latest.pdf)
- **Found via:** crossref, openalex, europepmc
- **Verification:** verified (Record retrieved directly from Crossref, the DOI registration agency; Listed under the same identifier by 3 sources: crossref, openalex, europepmc)

#### [6] A Self-Controlled Benchmark of Retrieval-Augmented Generation for Large Language Models on Clinical Guideline Questions

- **Authors:** Andreas Vollmer, Lara Schorn, Felix Schrader, Norbert Kübler, Christoph K. Sproll, Michael Vollmer, et al.
- **Year:** 2026
- **Venue:** Diagnostics
- **Type:** journal-article (peer review: published-venue)
- **Relevance:** 88/100 (Strongly relevant)
- **Score breakdown:** topic 35/40, question 25/30, method and domain 18/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Paired benchmark of LLMs with/without guideline retrieval on clinical questions, with expert and automated judging, hallucination rates and citation behavior.
- **Relevant concepts:** RAG benchmark, hallucination rate, LLM-as-judge, guideline citation, expert rating
- **Impact:** Moderate impact. Cited more than 81% of comparable papers from its year (cited 4 times); venue averages 6.2 citations per paper over two years.
- **Impact data (OpenAlex):** citation percentile 82; field-weighted citation impact 1.47 (1.0 is average); venue citation rate 6.2; venue on the CWTS core list
- **Summary:** The abstract reports a prospective, single-blind benchmark comparing RAG-enhanced and standard LLMs on clinical questions derived from the German S3 guideline for oral cavity carcinoma. It also describes a paired within-model experiment that queried each base model with and without guideline access through a transparent retrieval pipeline. The authors conclude that guideline retrieval gives a reproducible, largely base-independent improvement in safety and auditability, with accuracy gains concentrated in weaker base models.
- **Key findings (as stated in the abstract):**
  - Experts could identify retrieval-augmented answers with 98.5% accuracy in a pre-specified blinding check, so causal interpretation was anchored on rater-independent measures.
  - From retrieval logs, citation groundedness rose from 0% to 51-89% and retrieval recall@5 was 92%.
  - On the automated judge, content-level hallucination fell from 42% to 4% and accuracy rose by a pooled +0.64 points (95% CI 0.47-0.80), remaining +0.48 (95% CI 0.22-0.73) after adjustment for response length.
  - GPT-5 run through the transparent pipeline showed no significant difference from the proprietary Custom GPT (judge accuracy 4.48 vs. 4.58), and human ratings reproduced the judge's accuracy effect (+0.61, 95% CI 0.49-0.74).
- **Methodology:** The abstract states that six LLMs answered 50 clinical questions across 17 guideline domains three times each (900 evaluations), with responses rated by three experts on 5-point Likert scales and inter-rater reliability assessed by ICCs, followed by a paired with/without-retrieval experiment scored by a condition-blind LLM judge and deterministic retrieval metrics.
- **Limitations:** The abstract states that experts could recognise retrieval-augmented answers, which compromised blinding of human ratings. It also notes that the LLM judge's agreement with experts reflects shared calibration rather than independence from their bias. Residual hallucination still requires human oversight, and accuracy gains were small or non-significant for already-strong models.
- **Check:** Figure '50' does not appear in the abstract; check the paper
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 4 (source: OpenAlex)
- **Source:** DOI [10.3390/diagnostics16152456](https://doi.org/10.3390/diagnostics16152456) | [publication page](https://doi.org/10.3390/diagnostics16152456) | [open-access copy](https://doi.org/10.3390/diagnostics16152456)
- **Found via:** openalex, europepmc
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record; Listed under the same identifier by 2 sources: openalex, europepmc)

#### [7] CARE-RAG: Clinically Aligned Risk-Calibrated Evidence-Aware Retrieval-Augmented Generation for Safe Medical Question Answering

- **Authors:** Prudvi Saisaran Ponduru
- **Year:** 2026
- **Venue:** INTERANTIONAL JOURNAL OF SCIENTIFIC RESEARCH IN ENGINEERING AND MANAGEMENT
- **Type:** journal-article (peer review: published-venue)
- **Relevance:** 88/100 (Strongly relevant)
- **Score breakdown:** topic 36/40, question 25/30, method and domain 18/20, scope 9/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** A medical QA RAG framework with claim-level entailment verification, citation support and abstention, which aligns closely with hallucination mitigation. It is protocol-only, with no empirical evaluation.
- **Relevant concepts:** claim-level entailment verification, abstention, conformal calibration, hybrid retrieval, citation support
- **Impact:** Limited impact so far. Venue averages 0.6 citations per paper over two years; too recent to judge by citations (not cited so far).
- **Impact data (OpenAlex):** citation percentile 0; field-weighted citation impact 0.00 (1.0 is average); venue citation rate 0.6
- **Summary:** The abstract proposes CARE-RAG, a framework for safer medical question answering and clinical decision support that treats answerability control as the central bottleneck in high-stakes medical RAG. Its key contribution is described as an end-to-end decision policy that can answer, redact unsupported claims, or abstain and escalate when evidence is insufficient. The paper is presented as a framework and protocol paper and does not report empirical results.
- **Methodology:** The abstract states that the framework combines risk-tier classification, hybrid retrieval, evidence graph construction, facet coverage scoring, claim-level entailment and contradiction verification, and risk-tiered conformal calibration, and that the paper presents a mathematical formulation, architecture, algorithms and an evaluation protocol.
- **Limitations:** The abstract states that the paper is a framework and protocol paper without empirical outcomes. Empirical validation on public biomedical QA datasets and governed clinical review is specified but not yet performed. The paper is described as including a limitations section, but the abstract does not give its content.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 0 (source: OpenAlex)
- **Source:** DOI [10.55041/ijsrem62213](https://doi.org/10.55041/ijsrem62213) | [publication page](https://doi.org/10.55041/ijsrem62213) | [open-access copy](https://ijsrem.com/download/care-rag-clinically-aligned-risk-calibrated-evidence-aware-retrieval-augmented-generation-for-safe-medical-question-answering/fulltext.pdf)
- **Found via:** openalex
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record)

#### [9] Evidence-based clinical question answering using retrieval-augmented generation (RAG) and open-source large language models

- **Authors:** Ayesha Qasim, Jesus Jaime Moreno Escobar, Christian Efraín Maldonado-Sifuentes, Zia-ud-din Akhtar, Shazia Qasim, Hiram Calvo
- **Year:** 2026
- **Venue:** Scientific Reports
- **Type:** journal-article (peer review: published-venue)
- **Relevance:** 87/100 (Strongly relevant)
- **Score breakdown:** topic 35/40, question 24/30, method and domain 18/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Clinical RAG QA study that measures evidence grounding, reporting the rate of answers lacking supporting evidence spans, and shows how embedding choice reduces ungrounded answers.
- **Relevant concepts:** retrieval-augmented generation, evidence grounding rate, embedding model comparison, clinical question answering, hallucination
- **Impact:** Moderate impact. Venue averages 6.7 citations per paper over two years; too recent to judge by citations (cited once so far).
- **Impact data (OpenAlex):** citation percentile 69; field-weighted citation impact 0.73 (1.0 is average); venue citation rate 6.7; venue on the CWTS core list
- **Summary:** The abstract reports a study of RAG with open-source LLMs for clinical question answering using a structured, single-textbook corpus. It compares twelve general-purpose and biomedical-specific embedding models under two chunking strategies. It finds that embedding model choice affects reliability and performance significantly more than chunking strategy, and that general-purpose embeddings outperformed biomedical-specific ones.
- **Key findings (as stated in the abstract):**
  - Embedding model choice had significantly greater impact on RAG reliability and performance than chunking strategy.
  - General-purpose embeddings, particularly Jina-Embeddings-v3 and BGE-base-en-v1.5, outperformed biomedical-specific encoders in both retrieval and generation.
  - Higher retrieval precision translated into improved lexical and semantic alignment with gold references.
  - 35.6% of answered questions lacked supporting evidence under the operational definition; the best configuration (BGE-base-en-v1.5, token-level) achieved the lowest rate at 26.1%.
- **Methodology:** The abstract states that twelve embedding models were compared under token-level and character-level chunking on 232 questions, with retrieval evaluated using rank-based metrics and generation quality using standard measures.
- **Limitations:** The abstract states that the evidence-grounding measure is not a guarantee of correctness. It also notes that the findings come from a structured, single-textbook corpus in a textbook-based clinical QA setting.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 1 (source: OpenAlex)
- **Source:** DOI [10.1038/s41598-026-74252-6](https://doi.org/10.1038/s41598-026-74252-6) | [publication page](https://doi.org/10.1038/s41598-026-74252-6) | [open-access copy](https://www.nature.com/articles/s41598-026-74252-6_reference.pdf)
- **Found via:** openalex
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record)

#### [11] Implementing Self-Discover Reasoning for Trustworthy Medical Question Answering A Restricted-Retrieval Reasoning System (MedSAFE) for Reducing Hallucination in Clinical Question Answering

- **Authors:** Simin Kim
- **Year:** 2026
- **Venue:** unavailable
- **Type:** preprint (peer review: preprint)
- **Relevance:** 85/100 (Strongly relevant)
- **Score breakdown:** topic 35/40, question 24/30, method and domain 17/20, scope 9/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Restricted-retrieval reasoning system with citations explicitly aimed at reducing clinical QA hallucination, evaluated via LLM-as-judge; evaluation is small and weak.
- **Relevant concepts:** restricted retrieval, citation grounding, Self-Discover reasoning, LLM-as-a-Judge, hallucination mitigation
- **Impact:** Too early to tell. Too recent to judge by citations (not cited so far).
- **Summary:** The abstract reports MedSAFE, a clinical question-answering system that adapts the Self-Discover reasoning framework and restricts evidence retrieval to PubMed, ClinicalTrials.gov, and the FDA to reduce hallucination. It answers only from retrieved records and exposes reasoning traces and citations. In an LLM-as-a-Judge evaluation against ChatGPT and Gemini on ten clinical questions, the abstract reports results consistent with improved trustworthiness, at the cost of slower and more narrowly scoped responses.
- **Key findings (as stated in the abstract):**
  - On a representative anticoagulation question (nonvalvular atrial fibrillation with stage 5 chronic kidney disease), MedSAFE scored 20 of 20, compared with 17 for Gemini and 15 for ChatGPT.
  - MedSAFE's largest relative advantages were in consistency and safety netting.
  - The authors state that restricting retrieval to vetted, current sources and making reasoning auditable is consistent with improved trustworthiness, at the cost of slower and more narrowly scoped responses.
- **Methodology:** The abstract describes a prototype using Self-Discover Select, Adapt, and Implement stages with retrieval restricted to three authoritative sources, evaluated via an LLM-as-a-Judge protocol against ChatGPT and Gemini on ten clinical questions scored on ten rubric dimensions worth two points each.
- **Limitations:** The abstract states a small evaluation set, a single judge model, and reliance on a demonstration rather than a controlled trial; it also notes slower and more narrowly scoped responses.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 0 (source: Crossref)
- **Source:** DOI [10.2139/ssrn.7145318](https://doi.org/10.2139/ssrn.7145318) | [publication page](https://doi.org/10.2139/ssrn.7145318)
- **Found via:** crossref
- **Verification:** verified (Record retrieved directly from Crossref, the DOI registration agency)

#### [12] Retrieval-Augmented Generation (RAG) vs. Fine-Tuning: A Systematic Review of Hallucination Mitigation in Medical LLMs

- **Authors:** Hassan Jubair
- **Year:** 2026
- **Venue:** Authorea
- **Type:** preprint (peer review: preprint)
- **Relevance:** 84/100 (Strongly relevant)
- **Score breakdown:** topic 33/40, question 26/30, method and domain 16/20, scope 9/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** A systematic review focused on hallucination mitigation in medical LLMs, comparing RAG with fine-tuning, which is directly relevant to reducing hallucination. It is less explicit about evaluation metrics and about QA specifically.
- **Relevant concepts:** hallucination mitigation, RAG vs fine-tuning, medical LLMs, systematic review
- **Impact:** Too early to tell. Too recent to judge by citations (cited once so far).
- **Summary:** The abstract reports a systematic review of 50 peer-reviewed studies published between 2023 and 2025 comparing retrieval-augmented generation (RAG) and fine-tuning for mitigating hallucination in medical LLMs. It reports that RAG is the superior strategy for clinical safety, while fine-tuning is better at adapting to domain-specific syntax and reasoning styles but has high computational costs and risks catastrophic forgetting. The authors recommend hybrid frameworks combining both approaches.
- **Key findings (as stated in the abstract):**
  - The review reports that evidence consistently shows RAG significantly reduces hallucination rates by accessing up-to-date knowledge without retraining.
  - Fine-tuning is reported to excel at adapting to domain-specific syntax and clinical reasoning styles.
  - Fine-tuning is reported to incur high computational costs and carry a significant risk of catastrophic forgetting.
  - The authors conclude that RAG provides factual guardrails for patient-facing applications and that future work should prioritize hybrid frameworks.
- **Methodology:** The abstract describes a systematic review synthesizing findings from 50 peer-reviewed studies published between 2023 and 2025.
- **Limitations:** Not stated in the abstract.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 1 (source: OpenAlex)
- **Source:** DOI [10.22541/au.176903295.54191070/v1](https://doi.org/10.22541/au.176903295.54191070/v1) | [publication page](https://doi.org/10.22541/au.176903295.54191070/v1) | [open-access copy](https://www.authorea.com/doi/pdf/10.22541/au.176903295.54191070/v1)
- **Found via:** crossref, openalex
- **Verification:** verified (Record retrieved directly from Crossref, the DOI registration agency; Listed under the same identifier by 2 sources: crossref, openalex)

#### [13] Survey of Retrieval-Augmented Generation Methods for Medical Question Answering

- **Authors:** LI Yanpeng, Qintu Si, Siriguleng Wang
- **Year:** 2026
- **Venue:** Jisuanji kexue yu tansuo
- **Type:** journal-article (peer review: published-venue)
- **Relevance:** 83/100 (Strongly relevant)
- **Score breakdown:** topic 34/40, question 23/30, method and domain 17/20, scope 9/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Survey of medical RAG for QA discussing hallucination mitigation via knowledge sources and generation control; less emphasis on evaluation metrics.
- **Relevant concepts:** medical RAG survey, hallucination mitigation, knowledge graphs, evidence traceability, generation control
- **Impact:** Moderate impact. Venue is on the CWTS core list of international scientific sources; too recent to judge by citations (not cited so far).
- **Impact data (OpenAlex):** citation percentile 0; field-weighted citation impact 0.00 (1.0 is average); venue citation rate 0.8; venue on the CWTS core list
- **Summary:** The abstract reports a survey of medical retrieval-augmented generation (RAG) methods aimed at addressing hallucination, delayed knowledge updating, and insufficient evidence traceability in LLM-based medical question answering. It organizes existing methods by knowledge source enhancement, system workflow, and application scenarios. It summarizes the characteristics, scope, and limitations of existing methods and discusses future research directions.
- **Methodology:** The abstract describes a literature review organizing medical RAG studies by knowledge sources (knowledge graphs, authoritative literature, electronic health records, multimodal data), workflow stages (intent recognition, retrieval, integration, generation control), and application scenarios.
- **Limitations:** Not stated in the abstract.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 0 (source: OpenAlex)
- **Source:** DOI [10.3778/j.issn.1673-9418.2601010](https://doi.org/10.3778/j.issn.1673-9418.2601010) | [publication page](https://doaj.org/article/0d5373934661452a8903304f8613b27e) | [open-access copy](https://doaj.org/article/0d5373934661452a8903304f8613b27e)
- **Found via:** openalex
- **Verification:** partially-verified (DOI is registered (doi.org); DOI is not in Crossref or DataCite, so its metadata was not cross-checked)

### 2025

#### [10] Evaluating Retrieval-Augmented Generation Architectures for Clinical Guideline Question Answering: A Case Study in Obstetrics

- **Authors:** Daniel Betancur-Vasquez, Nicolás Hoyos-Giraldo, Jhon Hander Mejia-Muñoz, Andrés Felipe Giraldo-Forero
- **Year:** 2025
- **Venue:** International Conference on Soft Computing & Machine Intelligence (ISCMI)
- **Type:** conference-paper (peer review: published-venue)
- **Relevance:** 85/100 (Strongly relevant)
- **Score breakdown:** topic 34/40, question 24/30, method and domain 18/20, scope 9/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Compares RAG architectures for obstetric guideline QA using RAGAS faithfulness as a hallucination proxy, directly addressing measurement and retrieval-design mitigation; small 10-question set limits depth.
- **Relevant concepts:** RAG architectures, RAGAS faithfulness, HyDE, clinical guideline QA, hallucination reduction
- **Impact:** Limited impact so far. Venue averages 1.7 citations per paper over two years; too recent to judge by citations (not cited so far).
- **Impact data (OpenAlex):** citation percentile 0; field-weighted citation impact 0.00 (1.0 is average); venue citation rate 1.7
- **Summary:** The abstract reports a comparison of four RAG architectures for answering obstetrics questions drawn from an official clinical guideline: Simple Semantic, Hybrid, HyDE and Query Rewriting. The authors conclude that HyDE is most suitable for clinical contexts requiring reliability. Query Rewriting is described as advantageous for broader or ambiguous queries that require evidence coverage.
- **Key findings (as stated in the abstract):**
  - HyDE achieved the highest faithfulness scores, significantly reducing hallucinations.
  - Query Rewriting maximized response relevancy and context recall.
  - Simple Semantic and HyDE provided greater context precision, whereas Hybrid introduced noise due to lexical matches.
  - Nano models combined with HyDE delivered competitive results at lower computational cost.
- **Methodology:** The abstract states that four RAG architectures were applied to ten obstetrics questions from an official clinical guideline using four OpenAI models, with evaluation conducted using the RAGAS framework.
- **Limitations:** Not stated in the abstract.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 0 (source: OpenAlex)
- **Source:** DOI [10.1109/iscmi67495.2025.11358608](https://doi.org/10.1109/iscmi67495.2025.11358608) | [publication page](https://doi.org/10.1109/iscmi67495.2025.11358608)
- **Found via:** openalex
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record)

#### [14] MedHallu: A Comprehensive Benchmark for Detecting Medical Hallucinations in Large Language Models

- **Authors:** Shrey Pandit, Jiawei Xu, Junyuan Hong, Zhangyang Wang, Tianlong Chen, Kaidi Xu, et al.
- **Year:** 2025
- **Venue:** Conference on Empirical Methods in Natural Language Processing (EMNLP)
- **Type:** conference-paper (peer review: published-venue)
- **Relevance:** 82/100 (Strongly relevant)
- **Score breakdown:** topic 32/40, question 26/30, method and domain 15/20, scope 9/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Medical hallucination detection benchmark built on PubMedQA, with findings that domain knowledge and abstention improve detection; not RAG-specific but squarely on measuring medical QA hallucination.
- **Relevant concepts:** medical hallucination benchmark, PubMedQA, hallucination detection, domain knowledge grounding, medical QA
- **Impact:** Exceptional impact. In the top 1% most cited for its field and year (cited 145 times); published in a highly cited venue (22.6 citations per paper over two years).
- **Impact data (OpenAlex):** citation percentile 99; field-weighted citation impact 17.94 (1.0 is average); venue citation rate 22.6
- **Summary:** The abstract reports MedHallu, presented as the first benchmark specifically designed for medical hallucination detection, comprising 10,000 question-answer pairs derived from PubMedQA with hallucinated answers generated through a controlled pipeline. Experiments show that state-of-the-art LLMs struggle with the binary hallucination detection task. The abstract also reports that harder-to-detect hallucinations are semantically closer to ground truth and that adding domain knowledge and a "not sure" category improves performance.
- **Key findings (as stated in the abstract):**
  - State-of-the-art LLMs, including GPT-4o, Llama-3.1, and UltraMedical, struggle with the task, with the best model achieving an F1 score as low as 0.625 on "hard" category hallucinations.
  - Using bidirectional entailment clustering, harder-to-detect hallucinations are shown to be semantically closer to ground truth.
  - Incorporating domain-specific knowledge and a "not sure" answer category improves precision and F1 scores by up to 38% relative to baselines.
- **Methodology:** The abstract describes constructing a benchmark of 10,000 PubMedQA-derived question-answer pairs with systematically generated hallucinated answers, evaluating LLMs on binary hallucination detection, and analysing results with bidirectional entailment clustering.
- **Limitations:** Not stated in the abstract.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 145 (source: OpenAlex)
- **Source:** DOI [10.18653/v1/2025.emnlp-main.143](https://doi.org/10.18653/v1/2025.emnlp-main.143) | [publication page](https://doi.org/10.18653/v1/2025.emnlp-main.143) | [open-access copy](https://aclanthology.org/2025.emnlp-main.143.pdf)
- **Found via:** openalex, arxiv
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record; Listed under the same identifier by 2 sources: openalex, arxiv)
- **Flag:** A preprint and a published version of this work were both found

### 2024

#### [8] Benchmarking Retrieval-Augmented Generation for Medicine

- **Authors:** Guangzhi Xiong, Qiao Jin, Zhiyong Lu, Aidong Zhang
- **Year:** 2024
- **Venue:** Findings of the Association for Computational Linguistics: ACL (Findings of ACL)
- **Type:** conference-paper (peer review: published-venue)
- **Relevance:** 87/100 (Strongly relevant)
- **Score breakdown:** topic 36/40, question 22/30, method and domain 19/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** MIRAGE benchmark and MedRAG toolkit systematically evaluate medical RAG configurations motivated by hallucination; strong on benchmarks and retrieval design, though measured by accuracy rather than explicit hallucination metrics.
- **Relevant concepts:** medical QA benchmarks, retrieval-augmented generation, MedRAG, retriever/corpus design, lost-in-the-middle
- **Impact:** Exceptional impact. In the top 1% most cited for its field and year (cited 1045 times); published in a highly cited venue (17.7 citations per paper over two years).
- **Impact data (OpenAlex):** citation percentile 100; field-weighted citation impact 60.94 (1.0 is average); venue citation rate 17.7
- **Summary:** The abstract reports that the authors propose MIRAGE, a benchmark of 7,663 questions from five medical QA datasets, to systematically evaluate RAG systems for medicine. Using the MedRAG toolkit, they ran large-scale experiments across combinations of corpora, retrievers and backbone LLMs. The authors intend the evaluations to serve as practical guidelines for implementing medical RAG systems.
- **Key findings (as stated in the abstract):**
  - MedRAG improved the accuracy of six different LLMs by up to 18% over chain-of-thought prompting.
  - MedRAG raised the performance of GPT-3.5 and Mixtral to GPT-4-level.
  - Combining various medical corpora and retrievers gave the best performance.
  - The authors observed a log-linear scaling property and "lost-in-the-middle" effects in medical RAG.
- **Methodology:** The abstract states that experiments using over 1.8 trillion prompt tokens were run on 41 combinations of corpora, retrievers and backbone LLMs through the MedRAG toolkit on the MIRAGE benchmark.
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
- **Relevance:** 77/100 (Strongly relevant)
- **Score breakdown:** topic 32/40, question 22/30, method and domain 18/20, scope 5/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Retrieval-augmented LLM for clinical questions with physician evaluation showing factuality and safety gains; highly on-topic but published 2023, outside the window.
- **Relevant concepts:** retrieval-augmented LLM, clinical QA, physician factuality evaluation, guideline grounding
- **Impact:** High impact. Cited 122 times (no field-normalised figure is available).
- **Summary:** The abstract reports Almanac, a large language model framework augmented with retrieval capabilities for medical guideline and treatment recommendations, motivated by LLMs' tendency to generate incorrect or toxic statements. It was evaluated on a novel dataset of 130 clinical scenarios by a panel of 5 board-certified and resident physicians. The abstract reports significant increases in factuality across specialties, with improvements in completeness and safety.
- **Key findings (as stated in the abstract):**
  - Almanac showed significant increases in factuality (mean of 18% at p-value &lt; 0.05) across all specialties.
  - Improvements in completeness and safety were reported.
  - The authors emphasize the importance of careful testing and deployment to mitigate shortcomings.
- **Methodology:** The abstract describes developing a retrieval-augmented LLM framework and evaluating it on a novel dataset of clinical scenarios (n = 130) assessed by a panel of 5 board-certified and resident physicians.
- **Limitations:** Not stated in the abstract.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 122 (source: OpenAlex)
- **Source:** DOI [10.21203/rs.3.rs-2883198/v1](https://doi.org/10.21203/rs.3.rs-2883198/v1) | [publication page](https://doi.org/10.21203/rs.3.rs-2883198/v1) | [open-access copy](https://www.researchsquare.com/article/rs-2883198/latest.pdf)
- **Found via:** openalex
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record)

## Literature synthesis

Each statement is labelled: _reported by authors_, _synthesized across papers_, or _inferred by PaperTrail_. Numbers in brackets refer to the reference list.

### Foundational and background work

- [15] It predates the window (2023), carries a high impact label, and is an early demonstration that retrieval augmentation raises physician-rated factuality in clinical QA.
- [8] Its MIRAGE benchmark and MedRAG toolkit (impact: exceptional) set up systematic evaluation of corpora, retrievers and LLMs for medical RAG.
- [14] Its MedHallu benchmark (impact: exceptional) is presented as the first benchmark designed specifically for detecting medical hallucinations.

### Year-by-year evolution

- **2023:** Early retrieval-augmented clinical LLM frameworks were evaluated by physician panels for factuality, completeness and safety [15].
- **2024:** Work turned to large-scale systematic benchmarking of medical RAG configurations across corpora, retrievers and backbone LLMs [8].
- **2025:** Work produced dedicated hallucination-detection benchmarks [14] and compared RAG architectures on guideline QA using automated RAGAS metrics [10].
- **2026:** Most studies are domain-specific evaluations of guideline-grounded RAG with physician or LLM-judge ratings [3, 4, 5, 6, 9, 11]. Others build claim-level verification and fact-checking pipelines and audit them critically [1, 2], propose abstention and calibration frameworks [7], and synthesise the field in reviews [12, 13].

### Major research themes

- **Benchmarks and measurement of medical hallucination:** Large-scale benchmarks for medical RAG accuracy and for hallucination detection, plus purpose-built clinical question sets rated by physicians or automated judges. [8, 14, 1, 4, 6, 5]
- **Guideline- and knowledge-base-grounded RAG for hallucination reduction:** Domain-specific RAG systems grounded in clinical guidelines, textbooks or curated drug knowledge, compared against no-retrieval baselines. [15, 4, 5, 6, 3, 10, 9]
- **Claim-level verification, fact-checking and self-correction:** Pipelines that break answers into atomic claims, check them against sources and revise or redact them, along with audits of how reliable the verifier is. [1, 2, 7]
- **Retrieval design choices:** Effects of embedding models, chunking, hybrid versus dense retrieval, re-ranking, HyDE and query rewriting on faithfulness and grounding. [9, 10, 8, 5, 1]
- **Traceability versus clinical reliability and safety:** Evidence that real citations and grounded evidence do not by themselves ensure correct or safe answers, and approaches built around abstention and auditable reasoning. [3, 9, 7, 11, 6]
- **Reviews and surveys:** Syntheses of medical RAG methods and comparisons of RAG with fine-tuning for hallucination mitigation. [12, 13]

### Common methodologies

- Paired comparisons of the same base models with and without retrieval are a common design for isolating the effect of RAG on hallucination, accuracy, safety and faithfulness [3, 4, 5, 6]. _(synthesized across papers)_
- Physician or expert rating on multi-criterion scales (Likert or 0–1) remains the main reference standard, sometimes source-blinded and checked with inter-rater reliability statistics [3, 4, 6, 15, 2]. _(synthesized across papers)_
- Automated evaluation uses LLM-as-judge protocols [6, 11], RAGAS-style faithfulness and context metrics [10], rank-based retrieval metrics and recall@k [6, 9], and lexical or semantic similarity to gold answers [9]. _(synthesized across papers)_
- Claim-level decomposition with verification against a knowledge base, combined with manual audit of verifier decisions and blind expert probes of accepted claims, is used both to mitigate and to measure hallucination [1, 2]. _(synthesized across papers)_
- Hallucination-detection benchmarks are built by generating controlled hallucinated answers from an existing QA dataset and scoring detection as binary classification with F1 [14]. _(reported by authors)_
- Citation and traceability checks verify that retrieved references exist or measure citation groundedness from retrieval logs [3, 6]. _(synthesized across papers)_

### Emerging approaches

- Atomic fact-checking that verifies and corrects each claim against guidelines and links it to its source, giving fact-level explainability [2]. _(reported by authors)_
- Treating verifier reliability as something to measure, using multi-run unions, independent re-judging and blind probes, because correction can introduce errors [1]. _(reported by authors)_
- Answerability control that answers, redacts unsupported claims, or abstains and escalates, using risk-tiered conformal calibration; this is proposed but not yet validated empirically [7]. _(reported by authors)_
- Retrieval restricted to a small set of vetted authoritative sources, combined with structured, auditable reasoning traces [11]. _(reported by authors)_
- Evaluating evidence traceability separately from clinical correctness and safety, and deploying local open-weight models in non-English or low-resource settings [3, 4]. _(synthesized across papers)_
- Hybrid frameworks that combine RAG with fine-tuning are recommended as a future direction [12]. _(reported by authors)_

### Areas of agreement

- Grounding answers in guidelines or curated knowledge bases generally reduces measured hallucination and improves factuality compared with no-retrieval baselines [4, 5, 6, 15, 12, 8]. _(synthesized across papers)_
- No grounded configuration removes hallucination entirely, and residual errors call for clinical oversight [4, 6, 1, 15]. _(synthesized across papers)_
- RAG gains are concentrated in weaker base models, and base-model choice matters as much as retrieval [4, 6, 8]. _(synthesized across papers)_
- Evidence grounding or traceability is not the same as correctness, so it should be measured separately [3, 9]. _(synthesized across papers)_
- Retrieval design choices (embedding model, retrieval architecture, combinations of corpora and retrievers) substantially affect reliability [8, 9, 10]. _(synthesized across papers)_

### Areas of disagreement

- Reviews and several studies report consistent hallucination reductions from RAG [12, 5, 6]. In contrast, one physician-rated IBD study found no reliable safety benefit and a significant drop in faithfulness with RAG for one model [3]. _(synthesized across papers)_
- Hybrid dense-plus-sparse retrieval is used as a design choice in one guideline RAG system [4], whereas an obstetrics comparison found that hybrid retrieval introduced noise from lexical matches and favoured HyDE [10]. _(synthesized across papers)_
- One verification pipeline reports an 80% hallucination detection rate [2]. A separate audit found single-run recall of true hallucinations of only 35.6–41.2%, with fewer than half of flagged claims being real hallucinations [1]. These figures suggest verifier performance varies strongly with how it is measured. _(inferred by PaperTrail)_

### Limitations of existing research

- Evaluation sets are often small and purpose-built, for example 10 questions [10, 11], 40 questions [4], 50 questions [3, 6], 150 questions [5] and 160 questions [1]. This limits statistical power and generalisability. _(synthesized across papers)_
- Hallucination is operationalised inconsistently across studies, which makes cross-study comparison difficult. Definitions include an accuracy threshold below 0.70 [4], claim-level refutation [1], atomic-fact verification [2], RAGAS faithfulness [10], evidence-support rates [9] and binary detection labels [14]. _(synthesized across papers)_
- Verification itself is unreliable. One audit found only 44.7-50.6% of flagged claims were true hallucinations and single-run recall was 35.6-41.2% [1]. Corrections introduced 35% of genuine final errors [1]. On a detection benchmark, LLM detectors reached F1 as low as 0.625 on hard cases [14]. _(synthesized across papers)_
- Automated LLM-as-judge evaluation is widely used [6, 10, 11], but its independence is questionable. One benchmark notes that judge-expert agreement reflects shared calibration [6], and another relies on a single judge model [11]. _(synthesized across papers)_
- Blinding of human raters can fail. Experts identified retrieval-augmented answers with 98.5% accuracy [6]. _(reported by authors)_
- Evidence traceability does not ensure correctness or safety. Every retrieved PMID existed, yet RAG did not reliably improve safety and reduced faithfulness for one model [3]. Similarly, an evidence-grounding measure is not a guarantee of correctness [9]. _(synthesized across papers)_
- No configuration eliminated hallucination. Residual errors were described as confident and potentially harmful [4], and residual hallucination still required human oversight [6]. Gains were small or absent for already-strong base models [6, 3]. _(synthesized across papers)_
- Several systems are evaluated on single-source or narrow corpora: a single textbook [9], one guideline [6, 10, 4] or ten medications [5]. Some proposed frameworks report no empirical validation at all [7]. _(synthesized across papers)_

### Potential research gaps

> Potential gaps are hypotheses inferred from the papers retrieved in this search window. A topic missing from these results may still be well studied elsewhere; check before claiming novelty.

- The retrieved papers do not appear to address how verifier reliability could be standardised and reported across medical RAG pipelines. Precision, recall and the rate of errors introduced by correction are reported in detail by only one study [1], while other pipelines report headline detection rates [2] or propose verification without measuring it [7]. _(inferred by PaperTrail)_
- The retrieved papers do not appear to offer a shared, validated hallucination taxonomy and metric suite for clinical QA. Studies use heterogeneous thresholds, judges and frameworks [4, 5, 10, 6]. The benchmarks that exist focus on accuracy [8] or on detection of synthetic hallucinations [14]. _(inferred by PaperTrail)_
- The retrieved papers do not appear to examine in depth why RAG sometimes lowers faithfulness or fails to improve safety. A model-by-retrieval interaction was observed in one study [3], and the importance of base model choice was noted in others [4, 6]. Neither finding was mechanistically explained. _(inferred by PaperTrail)_
- The retrieved papers do not appear to empirically test abstention and escalation policies for medical RAG. Such a policy is proposed without results [7]. A 'not sure' option improved detection [14], and restricted-scope answering was demonstrated only on 10 questions [11]. _(inferred by PaperTrail)_
- The retrieved papers do not appear to evaluate hallucination mitigation in real clinical deployment or with patient outcomes. Evidence is mostly from offline benchmarks and vignettes [1, 2, 15]. A systematic review summarises comparative efficacy [12] but does not report deployment evidence. _(inferred by PaperTrail)_
- The retrieved papers do not appear to address in depth multilingual and low-resource settings. Only one study covers a non-English (Bangla) context [4], and one German-guideline study [6] is the other non-English source. _(inferred by PaperTrail)_

### Suggested future research directions

- Report verifier precision, recall and correction-induced error rates using manual audits and multi-run ensembles. This follows the audit protocol in [1] and would make atomic fact-checking claims [2] comparable. _(inferred by PaperTrail)_
- Build larger, multi-guideline clinical QA benchmarks with claim-level hallucination annotations. These could combine MIRAGE-style scale [8] with MedHallu-style detection labels [14] and physician-rated safety [3, 4]. _(inferred by PaperTrail)_
- Evaluate traceability, faithfulness, correctness and safety as separate endpoints, as recommended in [3]. Rater-independent retrieval metrics such as citation groundedness and recall@5 [6] could serve as complements to human ratings. _(inferred by PaperTrail)_
- Empirically validate risk-calibrated abstention and redaction policies on public biomedical QA datasets, as specified but not yet performed for the framework in [7]. These could be compared against restricted-retrieval designs [11]. _(inferred by PaperTrail)_
- Systematically ablate retrieval design choices on multi-source corpora and measure their effect on hallucination. Choices of interest include embeddings [9], HyDE versus query rewriting [10], hybrid retrieval [4] and re-ranking [5]. Hybrid RAG with fine-tuning, as recommended by [12], could be included. _(inferred by PaperTrail)_
- Develop evaluation designs robust to unblinding and to shared bias between LLM judges and expert raters. Options include multiple independent judges and blinded format normalisation, motivated by [6, 11, 3]. _(inferred by PaperTrail)_

### Recommended reading order

1. [13] A survey that maps medical RAG knowledge sources, workflows and applications, useful for orientation.
2. [15] An early, pre-window clinical RAG framework with a physician-rated factuality evaluation.
3. [8] A large-scale benchmark establishing how corpora, retrievers and LLMs interact in medical RAG.
4. [14] Introduces medical hallucination detection as a benchmark task and shows how hard it is.
5. [6] A carefully designed paired benchmark using both human and automated hallucination and groundedness metrics, including a discussion of blinding and judge limitations.
6. [3] A key counterpoint showing that traceable sources do not ensure safe or correct answers.
7. [2] A representative atomic fact-checking mitigation pipeline validated by experts.
8. [1] A critical audit of verify-and-revise pipelines showing verifier reliability as the bottleneck.
9. [9] Examines retrieval design choices and the gap between evidence grounding and correctness.
10. [7] A forward-looking framework for abstention and calibrated answerability in high-stakes RAG.

## References

[1] Ilkin Masimov, Rufana Baghirli, Muhammad Rashid (2026). Mitigating Hallucinations in Medical Question Answering on ESC Cardiology Guidelines: Evaluation and Retrieval Optimization. arXiv. <https://arxiv.org/abs/2611.34427>

[2] Juraj Vladika, Annika Domres, Mai Nguyen, Rebecca Moser, Jana Nano, Felix Busch, et al. (2026). Improving Reliability and Explainability of Medical Question Answering Through Atomic Fact-Checking in Retrieval-Augmented Large Language Models: Creation and Validation Study. Journal of medical Internet research. <https://doi.org/10.2196/92090>

[3] Wenjing Hu, Yaoyao Cai, Liang Sun, Baojun Huang (2026). Authentic Sources, Potentially Unsafe Conclusions: Evidence Traceability Does Not Ensure Clinical Reliability in Retrieval-Augmented Generation for Perioperative IBD. Journal of multidisciplinary healthcare. <https://doi.org/10.2147/jmdh.s640102>

[4] Kamrul Nahid, Mahfuz Anam, Md. Shahadat Hossain, Omma Hafsa Any, K. M. Rockybul Hassan, Md. Musfique Anwar (2026). BanglaDiaHallu: Hallucinations of large language models and the effect of guideline-grounded retrieval-augmented generation in Bangla diabetes question answering. medRxiv. <https://doi.org/10.64898/2026.10.14.26365587>

[5] Pratik Kumar, Rajat Verma (2026). Retrieval-Augmented Generation for Reducing Hallucinations in Drug-Related Question Answering Systems. Research Square. <https://doi.org/10.21203/rs.3.rs-10186581/v1>

[6] Andreas Vollmer, Lara Schorn, Felix Schrader, Norbert Kübler, Christoph K. Sproll, Michael Vollmer, et al. (2026). A Self-Controlled Benchmark of Retrieval-Augmented Generation for Large Language Models on Clinical Guideline Questions. Diagnostics. <https://doi.org/10.3390/diagnostics16152456>

[7] Prudvi Saisaran Ponduru (2026). CARE-RAG: Clinically Aligned Risk-Calibrated Evidence-Aware Retrieval-Augmented Generation for Safe Medical Question Answering. INTERANTIONAL JOURNAL OF SCIENTIFIC RESEARCH IN ENGINEERING AND MANAGEMENT. <https://doi.org/10.55041/ijsrem62213>

[8] Guangzhi Xiong, Qiao Jin, Zhiyong Lu, Aidong Zhang (2024). Benchmarking Retrieval-Augmented Generation for Medicine. Findings of the Association for Computational Linguistics: ACL (Findings of ACL). <https://doi.org/10.18653/v1/2024.findings-acl.372>

[9] Ayesha Qasim, Jesus Jaime Moreno Escobar, Christian Efraín Maldonado-Sifuentes, Zia-ud-din Akhtar, Shazia Qasim, Hiram Calvo (2026). Evidence-based clinical question answering using retrieval-augmented generation (RAG) and open-source large language models. Scientific Reports. <https://doi.org/10.1038/s41598-026-74252-6>

[10] Daniel Betancur-Vasquez, Nicolás Hoyos-Giraldo, Jhon Hander Mejia-Muñoz, Andrés Felipe Giraldo-Forero (2025). Evaluating Retrieval-Augmented Generation Architectures for Clinical Guideline Question Answering: A Case Study in Obstetrics. International Conference on Soft Computing & Machine Intelligence (ISCMI). <https://doi.org/10.1109/iscmi67495.2025.11358608>

[11] Simin Kim (2026). Implementing Self-Discover Reasoning for Trustworthy Medical Question Answering A Restricted-Retrieval Reasoning System (MedSAFE) for Reducing Hallucination in Clinical Question Answering. <https://doi.org/10.2139/ssrn.7145318>

[12] Hassan Jubair (2026). Retrieval-Augmented Generation (RAG) vs. Fine-Tuning: A Systematic Review of Hallucination Mitigation in Medical LLMs. Authorea. <https://doi.org/10.22541/au.176903295.54191070/v1>

[13] LI Yanpeng, Qintu Si, Siriguleng Wang (2026). Survey of Retrieval-Augmented Generation Methods for Medical Question Answering. Jisuanji kexue yu tansuo. <https://doi.org/10.3778/j.issn.1673-9418.2601010>

[14] Shrey Pandit, Jiawei Xu, Junyuan Hong, Zhangyang Wang, Tianlong Chen, Kaidi Xu, et al. (2025). MedHallu: A Comprehensive Benchmark for Detecting Medical Hallucinations in Large Language Models. Conference on Empirical Methods in Natural Language Processing (EMNLP). <https://doi.org/10.18653/v1/2025.emnlp-main.143>

[15] William Hiesinger, Cyril Zakka, Akash Chaurasia, Rohan Shad, Alex R. Dalal, Jennifer Lynn Kim, et al. (2023). Almanac: Retrieval-Augmented Language Models for Clinical Medicine. Research Square. <https://doi.org/10.21203/rs.3.rs-2883198/v1>

## How this search was run

- **Queries:** “retrieval-augmented generation for clinical question answering”; “retrieval-augmented generation clinical question answering hallucination”; “medical large language model hallucination evaluation benchmark”; “reducing hallucination RAG medical LLM”; “faithfulness factuality metrics biomedical question answering”
- **openalex:** 5 queries, 74 records
- **crossref:** 5 queries, 75 records
- **arxiv:** 5 queries, 75 records
- **europepmc:** 5 queries, 75 records
- **semanticscholar:** skipped (SEMANTIC_SCHOLAR_API_KEY is not set (keyless access is rate limited))
- **Pipeline:** 315 records retrieved, 237 after de-duplication, 70 scored, 15 selected; 13 LLM calls (89,038 input and 25,180 output tokens, as reported by the provider)
- **Filters:** year from: 2024, year to: 2026, max results: 15, min relevance: 40, peer review: any, open access only: False, include foundational: True

### Limitations of this search

- 221 candidate works matched the filters; 54 were assessed for relevance: those with the strongest keyword match, plus up to 9 of the most cited among the rest.
- Impact levels come from OpenAlex citation and venue data. They show how much attention a paper and its venue have received, not whether it is correct, and they say little about papers from the last year or two.
- Results are limited to works published 2024-2026 that the searched providers index; this is not an exhaustive review.
- Up to 5 older, highly cited works may be included as background reading; that search is limited to OpenAlex and is not a complete history of the field.

---
Generated by PaperTrail 0.1.0. Session 20261222-194821-699221.
