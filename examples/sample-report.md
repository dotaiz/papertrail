# PaperTrail research report: retrieval-augmented generation for clinical question answering

_Follow the evidence. Discover the research._

- **Research question:** How is hallucination measured and reduced?
- **Search date:** 2026-12-22T14:41:25+00:00
- **Publication window:** 2024-2026
- **Papers in this report:** 12 (requested up to 12, minimum relevance 40)
- **LLM:** openai / gpt-5.4-mini

> Relevance scores are explainable estimates, not measures of research quality. Summaries are based on abstracts only; PaperTrail has not read the full papers. Check the original publications before citing.

## Topic and scope

This topic covers retrieval-augmented generation systems used for answering clinical or biomedical questions, especially work that evaluates factuality, faithfulness, grounding, attribution, or hallucination reduction strategies. It includes benchmarking, automatic and human evaluation, retrieval design, prompting, verification, and post-generation correction in clinical QA settings. It does not focus on general chatbots outside healthcare unless their methods are directly transferred to clinical QA, and it excludes purely diagnostic decision-making studies unless they explicitly involve question answering with generated responses.

**Key concepts:** retrieval-augmented generation, clinical question answering, hallucination, factuality evaluation, faithfulness / grounding, evidence retrieval, attribution / citation support, hallucination mitigation

## Executive summary

This set of papers shows a 2024–2026 shift in clinical and biomedical retrieval-augmented generation (RAG) from simply improving answer accuracy toward explicitly measuring and controlling hallucination, faithfulness, and answerability. Early in the window, several studies focus on whether retrieval improves factual grounding and reduce fabricated content, while later work adds finer-grained evaluation layers, verifier auditing, traceability checks, and abstention/escalation policies to manage residual risk [5, 7, 8, 9, 10]. The most recent papers increasingly treat hallucination as a pipeline problem spanning retrieval, reasoning, and generation rather than as a single output-level defect [1, 3, 8, 9]. Overall, the literature suggests that retrieval can reduce hallucination, but not reliably on its own: source authenticity, retrieval quality, verifier reliability, and safety calibration all matter, and strong evidence grounding does not guarantee clinical correctness or safety [2, 6, 7, 9]. The direction of the field is toward clinically aligned, auditable systems that combine restricted or hybrid retrieval, post-generation verification, and explicit refusal or correction mechanisms, with evaluation increasingly separating factual consistency from end-use clinical reliability [1, 3, 4, 6, 8, 9].

## Most relevant publications

| # | Relevance | Year | Title | Verification |
|---|---:|---|---|---|
| [1] | 98/100 | 2026 | PubMed Reasoner: Dynamic Reasoning-based Retrieval for Evidence-Grounded Biomedical Question Answering | verified |
| [2] | 96/100 | 2026 | BanglaDiaHallu: Hallucinations of large language models and the effect of guideline-grounded retrieval-augmented generation in Bangla diabetes question answering | verified |
| [3] | 96/100 | 2026 | CARE-RAG: Clinically Aligned Risk-Calibrated Evidence-Aware Retrieval-Augmented Generation for Safe Medical Question Answering | verified |
| [4] | 96/100 | 2026 | Implementing Self-Discover Reasoning for Trustworthy Medical Question Answering A Restricted-Retrieval Reasoning System (MedSAFE) for Reducing Hallucination in Clinical Question Answering | verified |
| [5] | 95/100 | 2026 | Retrieval-Grounded Hallucination Mitigation for Medical Question Answering with LLMs | verified |
| [6] | 91/100 | 2026 | Authentic Sources, Potentially Unsafe Conclusions: Evidence Traceability Does Not Ensure Clinical Reliability in Retrieval-Augmented Generation for Perioperative IBD | verified |
| [7] | 91/100 | 2026 | Evidence-based clinical question answering using retrieval-augmented generation (RAG) and open-source large language models | verified |
| [8] | 91/100 | 2026 | Layered Hallucination Evaluation for Medical Question Answering Across Medical RAG Pipelines | verified |
| [9] | 90/100 | 2026 | Mitigating Hallucinations in Medical Question Answering on ESC Cardiology Guidelines: Evaluation and Retrieval Optimization | verified |
| [10] | 88/100 | 2026 | MedRAG: Retrieval-Augmented Generation for Medical QA-Comparing Base and RAG-Augmented LLM Performance on Evidence from Peer-Reviewed Clinical Research | verified |

## Publications by year

### 2026

#### [1] PubMed Reasoner: Dynamic Reasoning-based Retrieval for Evidence-Grounded Biomedical Question Answering

- **Authors:** Yiqing Zhang, Xiaozhong Liu, Fabrício Murai
- **Year:** 2026
- **Venue:** Proceedings of the conference - Association for Computational Linguistics. Meeting
- **Type:** conference-paper (peer review: published-venue)
- **Relevance:** 98/100 (Highly relevant)
- **Score breakdown:** topic 40/40, question 28/30, method and domain 20/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** This paper directly targets biomedical question answering with retrieval-augmented generation, explicit citations, and evidence-grounded response generation, which is a close match to clinical QA. It also touches the key issue of hallucination indirectly through trustworthiness and evidence grounding, and its retrieval/reflection design is highly relevant to measuring and reducing unsupported answers.
- **Relevant concepts:** retrieval-augmented generation, biomedical question answering, evidence grounding, explicit citations, query refinement
- **Summary:** The abstract describes PubMed Reasoner as a biomedical question answering agent designed to provide accurate answers with current, verifiable evidence. It uses self-critic query refinement, reflective retrieval in batches, and evidence-grounded response generation with explicit citations. The abstract reports that the system achieves strong accuracy on PubMedQA and is preferred by LLM-as-judge evaluations for reasoning soundness, evidence grounding, clinical relevance, and trustworthiness.
- **Key findings (as stated in the abstract):**
  - PubMed Reasoner with a GPT-4o backbone achieves 78.32% accuracy on PubMedQA.
  - It slightly surpasses human experts on PubMedQA.
  - It shows consistent gains on MMLU Clinical Knowledge.
  - LLM-as-judge evaluations prefer its responses across reasoning soundness, evidence grounding, clinical relevance, and trustworthiness.
- **Methodology:** The system uses self-critic query refinement over partial metadata retrieval, reflective batch retrieval, and evidence-grounded response generation with explicit citations.
- **Limitations:** Not stated in the abstract.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 1 (source: OpenAlex)
- **Source:** DOI [10.18653/v1/2026.acl-long.763](https://doi.org/10.18653/v1/2026.acl-long.763) | [publication page](https://doi.org/10.18653/v1/2026.acl-long.763) | [open-access copy](https://aclanthology.org/2026.acl-long.763.pdf)
- **Found via:** openalex, arxiv
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record; Found independently in 2 sources: openalex, arxiv)
- **Flag:** A preprint and a published version of this work were both found

#### [2] BanglaDiaHallu: Hallucinations of large language models and the effect of guideline-grounded retrieval-augmented generation in Bangla diabetes question answering

- **Authors:** Kamrul Hasan Nahid, Mahfuz Anam, Md. Tanvir Hossain Saon, Omma Hafsa Any, Rockybul Hassan, Md. Musfique Anwar
- **Year:** 2026
- **Venue:** medRxiv
- **Type:** preprint (peer review: preprint)
- **Relevance:** 96/100 (Highly relevant)
- **Score breakdown:** topic 39/40, question 29/30, method and domain 18/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** A very close match: it studies hallucinations in Bangla diabetes question answering and tests whether guideline-grounded RAG reduces them, with clinician-rated evaluation. The only slight limitation is the narrow disease/language setting, but the hallucination measurement and RAG grounding are exactly on topic.
- **Relevant concepts:** hallucinations, retrieval-augmented generation, clinical question answering, guideline grounding, physician evaluation
- **Summary:** The abstract examines hallucinations in open-weight LLMs for Bangla diabetes question answering and tests whether guideline-grounded retrieval-augmented generation can reduce them. It evaluates four baseline models and a RAG system that adds hybrid dense and sparse retrieval from a physician-reviewed Bangla guideline knowledge base to Qwen3.5-9B. The abstract reports that guideline grounding lowers hallucinations and improves all evaluated criteria, while noting that some residual errors remain and clinical oversight is still needed.
- **Key findings (as stated in the abstract):**
  - Hallucination rates were 2.5% for Gemma-4-26B-A4B, 3.8% for TigerLLM-9B, 22.5% for Qwen3.6-35B-A3B and 77.5% for Qwen3.5-9B.
  - Guideline grounding lowered the rate of Qwen3.5-9B to 11.3%.
  - Guideline grounding raised every criterion by 0.24 to 0.38 points.
  - BanglaDiaRAG outscored Qwen3.6-35B-A3B on all five criteria and matched or exceeded TigerLLM-9B, but it remained below Gemma-4-26B-A4B in safety, readability and reliability.
- **Methodology:** Forty patient questions across six clinical sub-domains were answered twice under zero-shot prompting by four open-weight LLMs and by BanglaDiaRAG, and two physicians rated 400 de-identified responses for five criteria.
- **Limitations:** The abstract reports that no configuration was free of hallucination and that clinical oversight remains essential before patient-facing use.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 0 (source: Europe PMC)
- **Source:** DOI [10.64898/2026.10.14.26365587](https://doi.org/10.64898/2026.10.14.26365587) | [publication page](https://europepmc.org/article/PPR/PPR1343880) | [open-access copy](https://doi.org/10.64898/2026.10.14.26365587)
- **Found via:** europepmc
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record)

#### [3] CARE-RAG: Clinically Aligned Risk-Calibrated Evidence-Aware Retrieval-Augmented Generation for Safe Medical Question Answering

- **Authors:** Prudvi Saisaran Ponduru
- **Year:** 2026
- **Venue:** INTERANTIONAL JOURNAL OF SCIENTIFIC RESEARCH IN ENGINEERING AND MANAGEMENT
- **Type:** journal-article (peer review: published-venue)
- **Relevance:** 96/100 (Highly relevant)
- **Score breakdown:** topic 38/40, question 29/30, method and domain 19/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** The paper is tightly focused on medical RAG for question answering and explicitly centers answerability control, unsupported claims, citation support, and claim-level verification. Although framed as a protocol/framework rather than results, it squarely targets hallucination reduction and evaluation in clinical QA.
- **Relevant concepts:** medical question answering, retrieval-augmented generation, claim-level entailment verification, contradiction detection, unsupported claims
- **Summary:** The abstract proposes CARE-RAG, a framework for medical question answering and clinical decision support that aims to address unsupported claims, retrieval noise, poor citation support, and unsafe over-answering. The framework combines multiple components including risk-tier classification, hybrid retrieval, evidence graph construction, facet coverage scoring, claim-level verification, and conformal calibration. The abstract presents this as a protocol and framework paper rather than an empirical results paper, positioning it as a foundation for safer and more accountable medical RAG systems.
- **Key findings (as stated in the abstract):**
  - The framework treats answerability control as the central bottleneck in high-stakes medical RAG.
  - The key contribution is an end-to-end decision policy that can answer, redact unsupported claims, or abstain and escalate when evidence is insufficient.
  - The manuscript does not fabricate clinical trial outcomes.
  - It specifies a rigorous pathway for empirical validation on public biomedical QA datasets and governed clinical review.
- **Methodology:** The paper presents a framework with mathematical formulation, system architecture, algorithms, evaluation protocol, safety governance, reproducibility checklist, and limitations.
- **Limitations:** The manuscript does not report clinical trial outcomes and instead specifies a pathway for future empirical validation.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 0 (source: OpenAlex)
- **Source:** DOI [10.55041/ijsrem62213](https://doi.org/10.55041/ijsrem62213) | [publication page](https://doi.org/10.55041/ijsrem62213) | [open-access copy](https://ijsrem.com/download/care-rag-clinically-aligned-risk-calibrated-evidence-aware-retrieval-augmented-generation-for-safe-medical-question-answering/fulltext.pdf)
- **Found via:** openalex
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record)

#### [4] Implementing Self-Discover Reasoning for Trustworthy Medical Question Answering A Restricted-Retrieval Reasoning System (MedSAFE) for Reducing Hallucination in Clinical Question Answering

- **Authors:** Simin Kim
- **Year:** 2026
- **Venue:** unavailable
- **Type:** preprint (peer review: preprint)
- **Relevance:** 96/100 (Highly relevant)
- **Score breakdown:** topic 38/40, question 29/30, method and domain 19/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** MedSAFE is squarely about reducing hallucination in clinical question answering with restricted retrieval, authoritative biomedical sources, and auditable citations. It directly addresses both mitigation strategy and trustworthiness evaluation in the exact clinical QA setting requested.
- **Relevant concepts:** hallucination reduction, restricted retrieval, clinical question answering, citations/attribution, auditable reasoning
- **Summary:** The abstract presents MedSAFE as a restricted-retrieval medical question answering system that adapts the Self-Discover reasoning framework to reduce hallucination in clinical QA. It constrains retrieval to PubMed, ClinicalTrials.gov, and the FDA, then answers only from retrieved records while exposing reasoning traces and citations. The abstract reports that MedSAFE performed better than ChatGPT and Gemini on a small evaluation set and that the approach may improve trustworthiness at the cost of slower and more narrowly scoped responses.
- **Key findings (as stated in the abstract):**
  - MedSAFE scored 20 of 20 on a representative anticoagulation question.
  - Gemini scored 17 and ChatGPT scored 15 on that question.
  - Its largest relative advantages were in consistency and safety netting.
  - The abstract states that restricting retrieval to vetted, current sources and making reasoning auditable improves trustworthiness at the cost of slower and more narrowly scoped responses.
- **Methodology:** MedSAFE applies the Self-Discover Select, Adapt, and Implement stages, constrains retrieval to PubMed, ClinicalTrials.gov, and the FDA, and was evaluated with an LLM-as-a-Judge protocol on ten clinical questions.
- **Limitations:** The abstract reports a small evaluation set, a single judge model, and reliance on a demonstration rather than a controlled trial.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 0 (source: Crossref)
- **Source:** DOI [10.2139/ssrn.7145318](https://doi.org/10.2139/ssrn.7145318) | [publication page](https://doi.org/10.2139/ssrn.7145318)
- **Found via:** crossref
- **Verification:** verified (Record retrieved directly from Crossref, the DOI registration agency)

#### [5] Retrieval-Grounded Hallucination Mitigation for Medical Question Answering with LLMs

- **Authors:** Prathyusha Dokku, Md Belayat Hossain
- **Year:** 2026
- **Venue:** 2026 IEEE International Conference on Systems, Man, and Cybernetics (SMC)
- **Type:** conference-paper (peer review: published-venue)
- **Relevance:** 95/100 (Highly relevant)
- **Score breakdown:** topic 38/40, question 28/30, method and domain 19/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Directly targets medical question answering with retrieval-grounded hallucination mitigation and measures hallucination reduction using NLI-based verification against PubMed abstracts. It fits the requested clinical QA and factuality/faithfulness scope very closely, though it focuses more on post-generation verification than classic answer-generation RAG.
- **Relevant concepts:** medical question answering, hallucination mitigation, retrieval-grounded verification, explanation-level NLI, factual consistency
- **Summary:** The abstract proposes a factuality-aware hallucination mitigation framework for medical question answering that combines retrieval-grounded verification with explanation-level natural language inference. Unlike approaches that condition generation on retrieved text, it uses biomedical literature as external factual memory to verify model-generated explanations after generation. The abstract reports improved factual consistency and reduced hallucination, suggesting the method is a practical way to improve the reliability of medical QA systems.
- **Key findings (as stated in the abstract):**
  - The approach reduced hallucination rates by 63%.
  - It improved Factual Consistency Score from 58.0 to 85.6 for FLAN-T5.
  - It consistently improved Exact Match, F1, ROUGE-L, and BLEU-4.
  - The method does not require gold reference explanations at inference time.
- **Methodology:** The authors fine-tuned FLAN-T5, LED-base and BART on PubMedQA, MedMCQA and BioASQ, then performed sentence-level entailment checks between generated explanations and retrieved PubMed abstracts using an NLI model.
- **Limitations:** Not stated in the abstract.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 0 (source: OpenAlex)
- **Source:** DOI [10.1109/smc63593.2026.11788977](https://doi.org/10.1109/smc63593.2026.11788977) | [publication page](https://doi.org/10.1109/smc63593.2026.11788977)
- **Found via:** crossref, openalex
- **Verification:** verified (Record retrieved directly from Crossref, the DOI registration agency; Found independently in 2 sources: crossref, openalex)

#### [6] Authentic Sources, Potentially Unsafe Conclusions: Evidence Traceability Does Not Ensure Clinical Reliability in Retrieval-Augmented Generation for Perioperative IBD

- **Authors:** Wenjing Hu, Yaoyao Cai, Liang Sun, Baojun Huang
- **Year:** 2026
- **Venue:** Journal of multidisciplinary healthcare
- **Type:** journal-article (peer review: published-venue)
- **Relevance:** 91/100 (Highly relevant)
- **Score breakdown:** topic 35/40, question 27/30, method and domain 19/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** This paper directly examines whether evidence traceability in medical RAG improves clinical reliability for perioperative IBD question answering. It is highly relevant to hallucination measurement because it separates source authenticity, clinical accuracy, safety, and faithfulness, showing that retrieved evidence does not guarantee correct answers.
- **Relevant concepts:** retrieval-augmented generation, clinical question answering, evidence traceability, faithfulness, clinical accuracy
- **Summary:** The abstract evaluates whether full-text-enriched retrieval-augmented generation improves the clinical reliability of locally deployed models for perioperative inflammatory bowel disease question answering. It reports that all retrieved PubMed identifiers were authentic, but RAG did not consistently improve clinical correctness or patient safety, and could still produce incorrect or unsafe conclusions despite traceable evidence. The study contributes evidence that source traceability and clinical reliability should be assessed separately in medical RAG systems.
- **Key findings (as stated in the abstract):**
  - All retrieved PMIDs existed in PubMed (236 verifications; 187 unique).
  - RAG significantly improved Qwen3 accuracy (Δ=+0.44, P&lt;0.001) but not DeepSeek accuracy (Δ=+0.21, P=0.09).
  - Patient safety showed no reliable benefit.
  - Faithfulness decreased significantly with RAG on Qwen3 (Δ=-0.24, P
- **Methodology:** The authors constructed a locally deployed full-text IBD perioperative knowledge base and a 50-question benchmark, then evaluated two 8B models under matched no-retrieval and RAG conditions with three physicians scoring clinical accuracy, patient safety, and faithfulness while verifying retrieved PMIDs against PubMed.
- **Limitations:** The abstract states that PubMed-based retrieval did not consistently improve clinical correctness or safety, and that additional model-external safety mechanisms may be warranted in high-risk settings but require independent validation.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 0 (source: Europe PMC)
- **Source:** DOI [10.2147/jmdh.s640102](https://doi.org/10.2147/jmdh.s640102) | [publication page](https://europepmc.org/article/MED/42992190) | [open-access copy](https://europepmc.org/articles/PMC13738261?pdf=render)
- **Found via:** europepmc
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record)

#### [7] Evidence-based clinical question answering using retrieval-augmented generation (RAG) and open-source large language models

- **Authors:** Ayesha Qasim, Jesus Jaime Moreno Escobar, Christian Efraín Maldonado-Sifuentes, Zia-ud-din Akhtar, Shazia Qasim, Hiram Calvo
- **Year:** 2026
- **Venue:** Scientific Reports
- **Type:** journal-article (peer review: published-venue)
- **Relevance:** 91/100 (Highly relevant)
- **Score breakdown:** topic 36/40, question 27/30, method and domain 18/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** This is a clinical RAG question-answering study that explicitly discusses hallucinated and unsupported outputs and measures evidence grounding across many questions. It is highly relevant to understanding how retrieval quality affects factuality, though it is limited to a single-textbook corpus rather than broader clinical QA.
- **Relevant concepts:** retrieval-augmented generation, clinical QA, hallucination, evidence grounding, retrieval precision
- **Summary:** The abstract describes a clinical RAG system for evidence-based question answering over a structured single-textbook corpus, with a focus on how embedding model choice and chunking strategy affect reliability. It reports that embedding model choice had a larger impact than chunking, and that general-purpose embeddings outperformed biomedical-specific encoders in both retrieval and generation. The work contributes a transparent open-source, evidence-driven approach for textbook-based clinical QA settings.
- **Key findings (as stated in the abstract):**
  - Embedding model choice had significantly greater impact on RAG system reliability and performance than chunking strategy.
  - General-purpose embeddings, particularly Jina-Embeddings-v3 and BGE-base-en-v1.5, outperformed biomedical-specific encoders in both retrieval and generation.
  - Higher retrieval precision translated directly into improved lexical and semantic alignment with gold references.
  - 35.6% of answered questions lacked supporting evidence; the best configuration achieved 26.1%.
- **Methodology:** The system compared twelve embedding models under token-level and character-level chunking, prompted the LLM to answer from retrieved snippets, and evaluated retrieval with rank-based metrics and generation quality with standard measures across 232 questions.
- **Limitations:** The abstract notes that the evidence-grounding measure is not a guarantee of correctness.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 1 (source: OpenAlex)
- **Source:** DOI [10.1038/s41598-026-74252-6](https://doi.org/10.1038/s41598-026-74252-6) | [publication page](https://doi.org/10.1038/s41598-026-74252-6) | [open-access copy](https://www.nature.com/articles/s41598-026-74252-6_reference.pdf)
- **Found via:** openalex
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record)

#### [8] Layered Hallucination Evaluation for Medical Question Answering Across Medical RAG Pipelines

- **Authors:** Eliza Baker, Graham Ward, Nadia Masri
- **Year:** 2026
- **Venue:** Algorithms and Intelligence
- **Type:** journal-article (peer review: published-venue)
- **Relevance:** 91/100 (Highly relevant)
- **Score breakdown:** topic 35/40, question 28/30, method and domain 18/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** The paper is explicitly about layered hallucination evaluation for medical question answering across RAG pipelines, making it highly aligned with measuring hallucination. It focuses more on evaluation methodology than on a specific mitigation system, but that still fits the research question closely.
- **Relevant concepts:** hallucination evaluation, medical question answering, RAG pipelines, layered evaluation, human judgment correlation
- **Summary:** This paper introduces a layered evaluation framework for medical question answering systems using retrieval-augmented generation, aimed at better diagnosing hallucinations across the pipeline. It decomposes the system into retrieval, reasoning, and generation layers to identify where factual inaccuracies arise, and reports that the layered approach correlates better with expert human judgment than holistic end-to-end metrics. The contribution is a structured method for analyzing source-conflicting hallucinations in medical RAG systems.
- **Key findings (as stated in the abstract):**
  - The proposed layered evaluation approach significantly improved correlation with expert human judgment compared with holistic end-to-end evaluation metrics.
  - The framework isolates the origin of factual inaccuracies across retrieval, reasoning, and generation layers.
- **Methodology:** The authors developed a layered framework that decomposes a RAG system into retrieval, reasoning, and generation layers and analyzed its application in simulated clinical scenarios.
- **Limitations:** Not stated in the abstract.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 0 (source: OpenAlex)
- **Source:** DOI [10.66238/alg.intell.v2i2.41](https://doi.org/10.66238/alg.intell.v2i2.41) | [publication page](https://doi.org/10.66238/alg.intell.v2i2.41) | [open-access copy](https://www.algointel.org/index.php/algointel/article/download/41/70)
- **Found via:** crossref, openalex
- **Verification:** verified (Record retrieved directly from Crossref, the DOI registration agency; Found independently in 2 sources: crossref, openalex)

#### [9] Mitigating Hallucinations in Medical Question Answering on ESC Cardiology Guidelines: Evaluation and Retrieval Optimization

- **Authors:** Ilkin Masimov, Rufana Baghirli, Muhammad Rashid
- **Year:** 2026
- **Venue:** arXiv
- **Type:** preprint (peer review: preprint)
- **Relevance:** 90/100 (Highly relevant)
- **Score breakdown:** topic 33/40, question 29/30, method and domain 18/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** One of the closest matches: it directly studies hallucination mitigation in medical QA on cardiology guidelines and measures failures of a verify-and-revise pipeline against human judgment. The paper is especially aligned with your question because it evaluates how hallucination is measured and how verification loops perform.
- **Relevant concepts:** medical question answering, hallucination mitigation, claim-level verification, guideline-grounded retrieval, human judgment evaluation
- **Summary:** The abstract examines a verify-and-revise medical QA pipeline on ESC cardiology guidelines, focusing on whether verifier outputs can be trusted as ground truth. It reports claim-by-claim auditing against human judgment to measure how the pipeline fails in a guideline-grounded clinical setting, and finds that verifier reliability is the limiting factor rather than generation alone. The study contributes evidence that verification should be measured directly rather than assumed to be correct.
- **Key findings (as stated in the abstract):**
  - Only 44.7-50.6% of flagged claims were true hallucinations.
  - Correction loops converged in 85.2-95.1% of cases, yet 35% of genuine final errors were introduced by correction.
  - Single-run true-hallucination recall was 35.6-41.2%, and the three-run union was 71-80%.
  - Final genuine-error rate was 1.7% of answers.
- **Methodology:** The authors built a dataset of 160 questions over four ESC cardiology guidelines and ran a five-stage pipeline under four retrieval configurations and three independent runs, with manual auditing of refuted claims and blind expert review of accepted claims.
- **Limitations:** The abstract reports that verifier agreement was only moderate (kappa = 0.505) and that only 44.7-50.6% of flagged claims were true hallucinations.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** unavailable
- **Source:** DOI [10.48550/arxiv.2611.34427](https://doi.org/10.48550/arxiv.2611.34427) | [publication page](https://arxiv.org/abs/2611.34427) | [open-access copy](https://arxiv.org/pdf/2611.34427)
- **Found via:** openalex, arxiv
- **Verification:** verified (DOI found in DataCite registry; Title matches registry record; Publication year matches registry record; Found independently in 2 sources: openalex, arxiv)

#### [10] MedRAG: Retrieval-Augmented Generation for Medical QA-Comparing Base and RAG-Augmented LLM Performance on Evidence from Peer-Reviewed Clinical Research

- **Authors:** Kunal Dhanda
- **Year:** 2026
- **Venue:** SSRN Electronic Journal
- **Type:** preprint (peer review: preprint)
- **Relevance:** 88/100 (Strongly relevant)
- **Score breakdown:** topic 32/40, question 27/30, method and domain 19/20, scope 10/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** Very relevant to medical QA with RAG and hallucination reduction, using a curated peer-reviewed clinical literature corpus and analyzing fabrication and confident substitution errors. It is slightly less centered on clinical or patient-facing QA than some guideline-based papers, but it directly addresses factuality and grounding.
- **Relevant concepts:** medical QA, retrieval-augmented generation, hallucination patterns, evidence grounding, peer-reviewed clinical research
- **Summary:** The abstract presents MedRAG, a retrieval-augmented generation system for medical QA that indexes peer-reviewed clinical research to improve evidence-grounded answering. It reports that the RAG-augmented model outperformed the base model on a small question set, eliminating fabrication and confident substitution hallucination patterns seen in the base model. The contribution is a lightweight clinical RAG setup showing improved factual accuracy on consumer hardware.
- **Key findings (as stated in the abstract):**
  - The base model achieved 0.760 accuracy while the RAG-augmented system achieved 1.000, a gain of 24 percentage points.
  - Mean gold-keyword hit rate improved from 2.36 to 4.20 keywords per question.
  - RAG eliminated both hallucination patterns identified in the base model: fabrication and confident substitution.
- **Methodology:** The authors indexed 5025 peer-reviewed papers across 104 clinical domains, retrieved via PubMed and the Consensus academic search engine, embedded them with sentence-transformers, stored them in ChromaDB, and evaluated a local LLaMA 3.2 base model against its RAG-augmented counterpart on 25 medical QA questions.
- **Limitations:** Not stated in the abstract.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 1 (source: OpenAlex)
- **Source:** DOI [10.2139/ssrn.6608518](https://doi.org/10.2139/ssrn.6608518) | [publication page](https://doi.org/10.2139/ssrn.6608518) | [open-access copy](https://doi.org/10.2139/ssrn.6608518)
- **Found via:** crossref, openalex
- **Verification:** verified (Record retrieved directly from Crossref, the DOI registration agency; Found independently in 2 sources: crossref, openalex)

### 2023

#### [11] Towards a Retrieval Augmented Generation System for Information on Suicide Prevention

- **Authors:** Pablo Ascorbe, María Campos, César Domínguez, Jónathan Heras, Ana Rosa Terroba-Reinares
- **Year:** 2023
- **Venue:** IEEE EMBS Special Topic Conference on Data Science and Engineering in Healthcare, Medicine and Biology
- **Type:** conference-paper (peer review: published-venue)
- **Note:** older, highly cited work from outside the requested year range, included as background
- **Relevance:** 88/100 (Strongly relevant)
- **Score breakdown:** topic 38/40, question 24/30, method and domain 18/20, scope 8/10 (method: llm-rubric; confidence: high; based on: title and abstract)
- **Why it matches:** This paper directly builds a retrieval-augmented generation question-answering system for suicide prevention using a medically curated corpus. It is relevant to clinical QA and retrieval design, though the abstract does not emphasize hallucination metrics or mitigation beyond using retrieved contexts.
- **Relevant concepts:** retrieval-augmented generation, question-answering system, clinical/public health information, document retrieval, language model generation
- **Summary:** The abstract describes a question-answering system for suicide prevention information built using retrieval-augmented generation. It reports that the system generates answers from a corpus of documents curated by psychologists and psychiatrists, and that alternative components were tested for retrieval and generation. The work presents the system as an initial step toward providing reliable, accessible information for suicide prevention.
- **Key findings (as stated in the abstract):**
  - The best option for retrieval was a BERT-based model.
  - The best alternative for response generation was the Bertin model.
  - The corpus of documents was curated by psychologists and psychiatrists.
- **Methodology:** The abstract states that the authors developed a retrieval-augmented generation question-answering system and tested several alternatives for the embedding model and the language model.
- **Limitations:** Not stated in the abstract.
- **Evidence:** Abstract available; full text not reviewed.
- **Citations:** 6 (source: OpenAlex)
- **Source:** DOI [10.1109/ieeeconf58974.2023.10404508](https://doi.org/10.1109/ieeeconf58974.2023.10404508) | [publication page](http://dx.doi.org/10.1109/ieeeconf58974.2023.10404508)
- **Found via:** openalex
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record)

#### [12] Assessment of Artificial Intelligence Language Models and Information Retrieval Strategies for QA in Hematology

- **Authors:** Maria R Cervera, David Bermejo-Peláez, Miguel Gómez-Álvarez, Marta Hidalgo Soto, Ana Mendoza-Martínez, Adriana Oñós Clausell, et al.
- **Year:** 2023
- **Venue:** Blood
- **Type:** other (peer review: unknown)
- **Note:** older, highly cited work from outside the requested year range, included as background
- **Relevance:** 61/100 (Moderately relevant)
- **Score breakdown:** topic 28/40, question 15/30, method and domain 12/20, scope 6/10 (method: llm-rubric; confidence: low; based on: title and metadata only (no abstract available))
- **Why it matches:** The title indicates evaluation of language models and information retrieval strategies for hematology QA, which is plausibly close to clinical RAG. However, with no abstract, the exact focus on hallucination, grounding, or generated-answer evaluation is uncertain and must be scored conservatively.
- **Relevant concepts:** hematology, question answering, language models, information retrieval, evaluation
- **Evidence:** Metadata only; no abstract was available, so nothing was summarized.
- **Citations:** 6 (source: OpenAlex)
- **Source:** DOI [10.1182/blood-2023-178528](https://doi.org/10.1182/blood-2023-178528) | [publication page](https://doi.org/10.1182/blood-2023-178528)
- **Found via:** openalex
- **Verification:** verified (DOI found in Crossref registry; Title matches registry record; Publication year matches registry record)

## Literature synthesis

Each statement is labelled: _reported by authors_, _synthesized across papers_, or _inferred by PaperTrail_. Numbers in brackets refer to the reference list.

### Foundational and background work

- [11] This earlier RAG question-answering system in a healthcare-adjacent domain provides a pre-window example of curated-document retrieval and component comparison that later clinical QA papers build on conceptually.
- [12] Although the digest gives no findings, the title and metadata indicate earlier work on AI language models and information retrieval strategies for hematology QA, making it plausible background for the 2024–2026 clinical RAG line.

### Year-by-year evolution

- **2023:** The pre-window work establishes the basic retrieval-augmented QA pattern in a healthcare context by curating domain documents and comparing retrieval/generation components, but the digest does not provide enough detail to assess hallucination handling directly. [11, 12]
- **2026:** The 2026 papers broaden the field from accuracy-focused RAG to safer and more diagnostic systems: some reduce hallucinations via guideline or literature grounding, some add verification or layered error analysis, and others propose risk-calibrated abstention and auditable reasoning traces. [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]

### Major research themes

- **Hallucination reduction through retrieval grounding:** Many papers test whether grounding generation in retrieved clinical or biomedical evidence reduces fabricated or unsupported content, often reporting lower hallucination rates and better factual consistency, though not elimination of errors. [2, 5, 10]
- **Verification and post-generation correction:** Several studies move beyond conditioning generation on evidence and instead verify claims or explanations after generation, using entailment, claim auditing, or revise-and-correct loops to catch unsupported statements. [5, 9]
- **Safety, trustworthiness, and answerability control:** A growing strand argues that high-stakes medical RAG needs abstention, escalation, and safety-aware decision policies rather than unconditional answering, because evidence traceability alone is not enough. [3, 6, 4]
- **Evaluation frameworks for factuality and hallucination:** Recent work develops layered or claim-level evaluation to localize where hallucinations arise and to align automatic metrics with expert judgment more closely than end-to-end scoring. [8, 9, 7]
- **Retrieval design and source selection:** Papers compare embedding models, chunking, hybrid retrieval, restricted source pools, and full-text knowledge bases, showing that retrieval architecture strongly shapes reliability and grounding quality. [7, 2, 4, 6, 10]
- **Auditable and clinically aligned reasoning:** Some systems emphasize explicit reasoning traces, citations, and reflective or self-critic mechanisms so that answers can be inspected and tied back to evidence, aiming to improve trustworthiness in clinical use. [1, 4, 3]

### Common methodologies

- Most studies evaluate small to moderate clinical QA benchmarks with human or expert annotation, often using physicians or claim-level auditing to judge factuality, safety, or hallucination. [2, 6, 9] _(reported by authors)_
- Several papers use matched no-retrieval versus RAG comparisons to isolate the effect of grounding on answer quality and hallucination rates. [6, 10] _(reported by authors)_
- Common retrieval designs include hybrid dense-sparse retrieval, restricted-source retrieval, and embedding-model ablations with chunking comparisons. [2, 4, 7, 10] _(reported by authors)_
- Post-generation verification appears in the form of sentence-level entailment checks, claim-by-claim audits, and correction loops that compare generated statements against evidence. [5, 9] _(reported by authors)_
- Some papers use LLM-as-judge evaluation to rate reasoning soundness, grounding, trustworthiness, or consistency alongside standard accuracy metrics. [1, 4] _(reported by authors)_
- Layered decomposition of the pipeline into retrieval, reasoning, and generation is used to localize hallucination sources and compare against holistic metrics. [8] _(reported by authors)_

### Emerging approaches

- Risk-calibrated systems that can answer, redact, or abstain based on evidence sufficiency are becoming a prominent direction for safer clinical RAG. [3] _(reported by authors)_
- Newer systems increasingly expose reasoning traces and citations so that answers are auditable rather than only fluent. [1, 4] _(reported by authors)_
- Post-generation factuality checks using external biomedical literature as a verification memory are emerging as a complement to retrieval-conditioned generation. [5] _(reported by authors)_
- Layered hallucination diagnosis is an emerging evaluation strategy that separates retrieval, reasoning, and generation failures instead of treating the output as a single black box. [8] _(reported by authors)_
- Restricted-retrieval designs that limit evidence to vetted sources such as PubMed, ClinicalTrials.gov, FDA records, or physician-reviewed guidelines are increasingly used to improve trustworthiness. [2, 4] _(reported by authors)_

### Areas of agreement

- Several papers agree that retrieval can reduce hallucination, but only when the retrieved evidence is high quality and the model is constrained to use it carefully. [2, 5, 10] _(synthesized across papers)_
- There is broad agreement that traceable citations or authentic retrieved documents are helpful, yet they do not by themselves guarantee clinical correctness or safety. [1, 6, 7] _(synthesized across papers)_
- Multiple studies converge on the view that hallucination should be measured at more than one level, including claim verification, factual consistency, and clinical safety, not just end-to-end answer similarity. [5, 8, 9] _(synthesized across papers)_
- The papers broadly agree that more controlled source selection and better retrieval design improve grounding, though the best choice depends on the setting. [2, 4, 7, 10] _(synthesized across papers)_

### Areas of disagreement

- Evidence traceability is treated as necessary but insufficient in some studies, because retrieved PMIDs can be authentic while the final answer is still unsafe or incorrect, whereas other papers report that stronger grounding and explicit citations substantially improve perceived trustworthiness and accuracy. [6, 1, 10] _(synthesized across papers)_
- One line of work suggests verification and correction loops can drive final error rates very low, but another argues that verifier outputs themselves are unreliable and must be measured directly rather than trusted as ground truth. [9] _(reported by authors)_

### Limitations of existing research

- Across the retrieved studies, hallucination is often reduced or diagnosed with small benchmarks, simulated scenarios, or restricted question sets rather than large-scale prospective clinical evaluation. [2, 4, 6, 9, 10] _(synthesized across papers)_
- Several papers show that source traceability or retrieval correctness does not guarantee clinical correctness, safety, or faithfulness, so evidence-grounding metrics alone are insufficient as a proxy for reliable answers. [6, 7, 8] _(synthesized across papers)_
- Verification and correction loops can themselves be unreliable: flagged claims are not always true hallucinations, and correction can introduce new errors. [9] _(reported by authors)_
- Restricted or guideline-grounded retrieval can improve factuality, but the retrieved evidence may still leave residual hallucinations and narrower scope, requiring human oversight. [2, 4, 6] _(synthesized across papers)_
- Some papers emphasize that current evaluation pipelines are still incomplete, with limited agreement between automated judges and expert judgment or reliance on a single judge model. [4, 8, 9] _(synthesized across papers)_

### Potential research gaps

> Potential gaps are hypotheses inferred from the papers retrieved in this search window. A topic missing from these results may still be well studied elsewhere; check before claiming novelty.

- The retrieved papers do not appear to fully address how hallucination behaves under broader, multi-domain clinical QA workloads with more diverse question types and longer-answer generation; the closest studies are small or domain-specific benchmarks in Bangla diabetes, perioperative IBD, ESC cardiology, and a textbook corpus. [2, 6, 7, 9, 10] _(inferred by PaperTrail)_
- The retrieved papers do not appear to comprehensively separate retrieval failure, reasoning failure, and generation failure in a unified empirical setting, even though one paper proposes such decomposition and another layered evaluation framework. [3, 8] _(inferred by PaperTrail)_
- The retrieved papers do not appear to establish robust standards for evaluating verifier quality, despite evidence that verifier outputs are only moderately aligned with human judgment and can misclassify non-hallucinations as hallucinations and that layered evaluation better matches expert judgment. [8, 9] _(inferred by PaperTrail)_
- The retrieved papers do not appear to extensively study post-generation correction strategies that prevent correction-induced errors or quantify when verify-and-revise loops should abstain, although one paper shows correction can create new errors and another proposes abstention/escalation as a policy. [3, 9] _(inferred by PaperTrail)_
- The retrieved papers do not appear to compare hallucination reduction strategies under matched clinical safety criteria and cost/latency trade-offs, even though some methods improve factuality while becoming slower, more narrowly scoped, or still requiring oversight. [2, 4, 6, 10] _(inferred by PaperTrail)_

### Suggested future research directions

- Develop larger, multi-domain clinical QA benchmarks that measure hallucination, faithfulness, and safety across diverse specialties, answer lengths, and retrieval conditions, extending the small or domain-restricted settings used here. [2, 6, 7, 9, 10] _(inferred by PaperTrail)_
- Build evaluation protocols that score retrieval, reasoning, generation, and verification separately, so failures can be localized and compared against expert judgment rather than relying only on end-to-end metrics. [8, 9] _(inferred by PaperTrail)_
- Design verifier-calibration and abstention mechanisms that treat uncertain verification as a first-class outcome, reducing the chance that false-positive refutations or correction loops introduce new clinical errors. [3, 9] _(inferred by PaperTrail)_
- Test retrieval strategies that balance factual grounding with scope and latency, for example by comparing restricted vetted-source retrieval, hybrid dense-sparse retrieval, and full-text retrieval under the same clinical QA tasks. [2, 4, 6, 7, 10] _(inferred by PaperTrail)_
- Validate hallucination-reduction methods with prospective or governed clinical review, because several papers are still demonstrations or abstract-level protocols rather than controlled clinical evaluations. [3, 4, 6] _(inferred by PaperTrail)_

### Recommended reading order

1. [7] Start here for a transparent baseline on how retrieval quality, embeddings, and chunking affect evidence-grounded medical QA, including how often answers still lack supporting evidence.
2. [10] Next, read a compact example showing how RAG can eliminate specific hallucination patterns in a small clinical QA setup.
3. [5] Then study a post-generation verification approach that reduces hallucination by checking generated explanations against biomedical literature.
4. [8] Read this to understand how to diagnose where hallucinations arise across retrieval, reasoning, and generation layers.
5. [9] This paper is useful for seeing how claim auditing and correction loops behave in a guideline-grounded clinical pipeline, including verifier failure modes.
6. [2] Read this to see a guideline-grounded RAG system evaluated directly for hallucination reduction in a non-English clinical setting.
7. [6] Use this to learn why evidence authenticity and clinical reliability must be evaluated separately, even when retrieved sources are verifiable.
8. [1] This paper shows a stronger reasoning-and-retrieval agentic design with explicit citations and judge-based assessments of grounding and trustworthiness.
9. [3] Finish with this framework paper to understand the safety-oriented direction of the field, especially abstention and escalation when evidence is insufficient.
10. [4] Include this if you want a concrete restricted-retrieval reasoning system that emphasizes auditable traces and trustworthiness in clinical QA.

## References

[1] Yiqing Zhang, Xiaozhong Liu, Fabrício Murai (2026). PubMed Reasoner: Dynamic Reasoning-based Retrieval for Evidence-Grounded Biomedical Question Answering. Proceedings of the conference - Association for Computational Linguistics. Meeting. https://doi.org/10.18653/v1/2026.acl-long.763

[2] Kamrul Hasan Nahid, Mahfuz Anam, Md. Tanvir Hossain Saon, Omma Hafsa Any, Rockybul Hassan, Md. Musfique Anwar (2026). BanglaDiaHallu: Hallucinations of large language models and the effect of guideline-grounded retrieval-augmented generation in Bangla diabetes question answering. medRxiv. https://doi.org/10.64898/2026.10.14.26365587

[3] Prudvi Saisaran Ponduru (2026). CARE-RAG: Clinically Aligned Risk-Calibrated Evidence-Aware Retrieval-Augmented Generation for Safe Medical Question Answering. INTERANTIONAL JOURNAL OF SCIENTIFIC RESEARCH IN ENGINEERING AND MANAGEMENT. https://doi.org/10.55041/ijsrem62213

[4] Simin Kim (2026). Implementing Self-Discover Reasoning for Trustworthy Medical Question Answering A Restricted-Retrieval Reasoning System (MedSAFE) for Reducing Hallucination in Clinical Question Answering. https://doi.org/10.2139/ssrn.7145318

[5] Prathyusha Dokku, Md Belayat Hossain (2026). Retrieval-Grounded Hallucination Mitigation for Medical Question Answering with LLMs. 2026 IEEE International Conference on Systems, Man, and Cybernetics (SMC). https://doi.org/10.1109/smc63593.2026.11788977

[6] Wenjing Hu, Yaoyao Cai, Liang Sun, Baojun Huang (2026). Authentic Sources, Potentially Unsafe Conclusions: Evidence Traceability Does Not Ensure Clinical Reliability in Retrieval-Augmented Generation for Perioperative IBD. Journal of multidisciplinary healthcare. https://doi.org/10.2147/jmdh.s640102

[7] Ayesha Qasim, Jesus Jaime Moreno Escobar, Christian Efraín Maldonado-Sifuentes, Zia-ud-din Akhtar, Shazia Qasim, Hiram Calvo (2026). Evidence-based clinical question answering using retrieval-augmented generation (RAG) and open-source large language models. Scientific Reports. https://doi.org/10.1038/s41598-026-74252-6

[8] Eliza Baker, Graham Ward, Nadia Masri (2026). Layered Hallucination Evaluation for Medical Question Answering Across Medical RAG Pipelines. Algorithms and Intelligence. https://doi.org/10.66238/alg.intell.v2i2.41

[9] Ilkin Masimov, Rufana Baghirli, Muhammad Rashid (2026). Mitigating Hallucinations in Medical Question Answering on ESC Cardiology Guidelines: Evaluation and Retrieval Optimization. arXiv. https://doi.org/10.48550/arxiv.2611.34427

[10] Kunal Dhanda (2026). MedRAG: Retrieval-Augmented Generation for Medical QA-Comparing Base and RAG-Augmented LLM Performance on Evidence from Peer-Reviewed Clinical Research. SSRN Electronic Journal. https://doi.org/10.2139/ssrn.6608518

[11] Pablo Ascorbe, María Campos, César Domínguez, Jónathan Heras, Ana Rosa Terroba-Reinares (2023). Towards a Retrieval Augmented Generation System for Information on Suicide Prevention. IEEE EMBS Special Topic Conference on Data Science and Engineering in Healthcare, Medicine and Biology. https://doi.org/10.1109/ieeeconf58974.2023.10404508

[12] Maria R Cervera, David Bermejo-Peláez, Miguel Gómez-Álvarez, Marta Hidalgo Soto, Ana Mendoza-Martínez, Adriana Oñós Clausell, et al. (2023). Assessment of Artificial Intelligence Language Models and Information Retrieval Strategies for QA in Hematology. Blood. https://doi.org/10.1182/blood-2023-178528

## How this search was run

- **Queries:** `retrieval-augmented generation for clinical question answering`; `retrieval augmented generation clinical qa`; `medical question answering hallucination`; `clinical question answering factuality`; `grounded generation biomedical qa`
- **openalex:** 5 queries, 60 records
- **crossref:** 5 queries, 60 records
- **arxiv:** 5 queries, 60 records
- **europepmc:** 5 queries, 60 records
- **semanticscholar:** skipped (SEMANTIC_SCHOLAR_API_KEY is not set (keyless access is rate limited))
- **Pipeline:** 256 records retrieved, 199 after de-duplication, 51 scored, 12 selected; 11 LLM calls
- **Filters:** year from: 2024, year to: 2026, max results: 12, min relevance: 40, peer review: any, open access only: False, include foundational: True

### Limitations of this search

- 184 candidate works matched the filters; the 36 with the strongest keyword match were assessed for relevance.
- 1 selected paper(s) had no abstract available and were assessed on title and metadata only.
- Results are limited to works published 2024-2026 that the searched providers index; this is not an exhaustive review.
- Up to 5 older, highly cited works may be included as background reading; that search is limited to OpenAlex and is not a complete history of the field.

---
Generated by PaperTrail 0.1.0. Session `20261222-144125-31d66f`.
