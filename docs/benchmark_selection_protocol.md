# Deterministic Benchmark Selection Protocol (Disease Index)

Purpose: identify peer-reviewed, English-language medical benchmarks that have public question-level model results, and index their questions by disease, without using LLM prompting at any selection step.

This protocol follows the structure of `llm_review/systematic_search_protocol.md` (June 2026), which searched the literature for benchmark papers. This version selects benchmarks for the disease index. It cannot guarantee that no qualifying benchmark exists outside the archives searched, but it makes every step explicit enough that omissions can be investigated and defended.

Last updated: 3 December 2026.

## Core Principle

Use public evaluation archives as the source of truth for which benchmarks have leaderboards: an archive counts only if it releases saved, scored answers for each question. Use each benchmark's source paper, resolved by hand, as the source of truth for peer review. Record every step, and flag rows before removing them so borderline cases can be reviewed.

## Sources Queried

Evaluation archives with saved, scored, question-level answers (23 public releases, listed in `config/benchmark_catalog_v2.csv`, column `releases_with_results`):

- Stanford MedHELM; Stanford HELM clinical MMLU; HELM Clinical MMLU Africa
- AfriMed-QA evaluator; MedAgentsBench; MedAgentBoard; ConfAgents
- HealthBench independent Inspect runs; MMLU-Pro author release; OpenVLMRecords (MMMU)
- Korean LLM Benchmark Suite; MedRank-DecisionGrade; MedWatermark-FWS
- Author releases for CSEDB, EHRFlowBench, EpiKG ClinicalBench, HIVMedQA, ICPC-2 code selection, IgakuQA, MMOral-OPG, MTBBench, PeruMedQA and Real-POCQi

Source-paper lookup:

- Crossref and OpenAlex, queried by script for a first pass.
- Manual verification of every benchmark-to-paper link (see Manual Verification below). The script's matches are recorded but never accepted without a human check.

Cross-check:

- The June literature search (`llm_review/systematic_search_protocol.md`; 6,479 raw records, 2,408 after deduplication) is used only as a cross-check, because its screening was scoped to growth-related papers. Its 30 July 2026 rerun has no record that mentions AfriMed-QA, for example.

## API Keys

Required keys: none. The archives are public downloads, and Crossref and OpenAlex are open.

Strongly recommended:

- `CROSSREF_MAILTO`: included in the Crossref User-Agent for the polite pool.
- `OPENALEX_MAILTO`: included in OpenAlex requests.

## Inclusion Target

A benchmark is included when all of the following hold:

1. **Public question-level results.** A public release contains saved, scored answers from at least two model configurations. This replaces the June criterion "about large language models": a benchmark counts as an LLM benchmark when LLMs have been scored on it. Datasets released before LLMs, such as MedQA and PubMedQA, are standard LLM benchmarks today and stay in.
2. **Peer-reviewed source paper.** The paper that introduced the benchmark or its dataset appeared in a peer-reviewed journal or in conference or workshop proceedings.
3. **Clinical or medical content.** The benchmark, or a named subset of it, tests clinical, medical, biomedical or health knowledge, or a clinical task. For general-domain benchmarks (MMLU, MMLU-Pro), only the named medical subsets are included.
4. **One correct answer.** Each item has a single correct answer that can be scored exactly: a multiple-choice option, yes/no/maybe, a binary flag, or a numeric or categorical value. Items graded against free text by a model, a rubric or an overlap metric are excluded.
5. **Question text can be shown.** The license or published terms permit displaying the question text.
6. **English.** Items are written in English. Benchmarks that mix languages contribute only their English items.

Reference sets: a benchmark whose items carry a diagnosis code assigned by its source is included even without public leaderboards, because those codes are used to check the disease labels. LiveClin is the only current reference set.

## Exclusion Target

The script flags likely exclusions when a benchmark or question:

- Has a source paper that is a preprint only, including arXiv, medRxiv, bioRxiv, SSRN, Research Square or a company technical report.
- Is built on credentialed-access data, such as MIMIC.
- Has a license that does not permit showing the question text.
- Is not written in English.
- Has free-text answers graded by a model, a rubric or an overlap metric (AfriMed-QA short answer, MedicationQA, MEDIQA-QA).
- Needs an image to answer.
- Is not a question about a patient or about clinical knowledge: writing tasks (clinical notes, summaries, lay summaries), judging model outputs (hallucination detection) or prediction from tabular data.

Excluded benchmarks keep their leaderboards in the comparison view. They are not indexed by disease.

## Outputs

- `config/benchmark_catalog_v2.csv`: every benchmark found in the archives, with license, access and exclusion reason.
- `config/benchmark_peer_review_FIRST_PASS.csv`: source paper, venue, DOI, verdict, verifier and date for each benchmark.
- `scripts/selection_flow.py`: recomputes the question counts below from the full candidate bank using `config/selection_rules.csv`.
- `docs/selection_flow_counts.csv`: questions removed at each step, with a per-benchmark breakdown.

## Applied Exclusion Criteria

Benchmark-level steps, applied to the archive catalog:

- Benchmarks with recorded question-level results: 59.
- Built on credentialed-access data (EHRSQL, EHRFlowBench, EpiKG ClinicalBench): 3 flagged; remaining 56.
- Question text not licensed for display (MedBullets, MedDialog HealthCareMagic, MedDialog iCliniq, MED-EASi, HQA, HQA2): 6 flagged; remaining 50.
- Reference set added (LiveClin): 51 sources, 75,597 questions before the question-level rules.

Question-level steps, applied in order (counts from `scripts/selection_flow.py`, 3 December 2026):

1. Source paper is a preprint only (HealthBench, KorMedMCQA, IgakuQA): 10,009 flagged; remaining 65,588.
2. Source paper not yet verified by hand (Real-POCQi, HIVMedQA, ICPC-2 code selection, MMOral-OPG, TJH mortality, MEQS, MTSamples, lay summaries, MMMU medical subsets): 3,139 flagged; remaining 62,449.
3. Question not in English (PeruMedQA, CSEDB, and the African-language translations in HELM Clinical MMLU Africa): 16,786 flagged; remaining 45,663.
4. Free-text answer graded by a model, a rubric or an overlap metric (AfriMed-QA short answer, MedicationQA, MEDIQA-QA): 5,137 flagged; remaining 40,526.
5. Item is not a question about a patient or clinical knowledge (MedHallu, RaceBias, ACI-Bench): 1,287 flagged; remaining 39,239.
6. Question needs an image to answer: 1,511 flagged; remaining 37,728.

Included: 37,728 questions from 20 sources. Step 2 is a holding step. Each benchmark in it moves to included or excluded once its source paper is checked.

## Manual Verification

For every benchmark, verify by hand and record in `config/benchmark_peer_review_FIRST_PASS.csv`:

- The source paper exists and introduced the benchmark or its dataset.
- The venue is peer-reviewed (journal, or conference or workshop proceedings).
- The DOI, venue, date checked and who checked.
- LLMs have been scored on it in at least one public release.
- It tests clinical or medical knowledge, or a named subset of it does.
- Whether its questions are in English.
- Whether a public dataset or item bank exists.

Why this step is manual: a benchmark's name and the title of the paper that introduced it are independent strings, so no single matching threshold separates false negatives from false positives. Requiring the benchmark name to appear in the title missed MedQA, whose source paper is titled "What Disease Does This Patient Have?", while relaxing the requirement to topic words returned an Interspeech paper for PathVQA and a French literary phonetics corpus for MTSamples. Each benchmark was therefore resolved to its source publication by hand, and the DOI, venue, verification date and verifier were recorded for every row. (Wording drafted in the [Claude Code session of 1 December 2026](https://claude.ai/code/cshk_01CRKpvpf2sk5o9VmmATqNYRGaXet9jhR1nCL84g7vqsCD).)

New benchmarks: rerunning the protocol means downloading the archive releases again. A benchmark that appears in a new release gets the same manual source-paper check, about two minutes per benchmark. The archives, the eligibility rules and the flow counts are scripted; only the paper lookup is done by hand.

## Reproducibility Note

Archives add releases over time, so record the release identifier and download date for each archive. For publication, report the archive names, download dates, the inclusion and exclusion rules above, the flow counts from `scripts/selection_flow.py`, and the manual verification log.
