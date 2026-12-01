# Recorded model answers in the disease index

Choose a specialty or enter an ICD prefix, select a leaderboard, then pick a question. The score table gives the original full-protocol rank, each model’s score on the selected questions and the denominator. The answer table places models side by side. Expand an attempt to inspect the stored answer, its score and the original file or row. From the content index, **Compare models on these questions** carries the current filters into the comparison. **Compare model answers** opens a single index item. [Open the browser](https://dom-martinelli.github.io/medical-benchmark-disease-index/demo/?view=evidence) · [Example with type 2 diabetes on MedHELM MedQA](https://dom-martinelli.github.io/medical-benchmark-disease-index/demo/?view=evidence&icd=E11&board=medhelm-medqa-v4-0-0-test-d57c80f)

## Coverage on December 1, 2026

| What is counted | Count |
| --- | ---: |
| Evaluation releases with overlapping saved, scored answers for two or more systems | 23 |
| Benchmark entries within those releases | 80 |
| Qualifying leaderboards, including separate configurations, metrics and splits | 323 |
| Question IDs, distinct within release and benchmark | 94,143 |
| Question appearances across the 323 protocols | 143,740 |
| Appearances with question text in the public browser | 136,681 |
| Appearances with question text in the local comparison reader | 136,681 |
| Saved attempt records for displayed systems, including cutoff ties | 982,029 |
| Attempt records displaying an answer or parsed choice publicly | 780,304 |
| Leaderboards with at least one ICD-coded question in any role | 93 |
| Distinct questions in the 75,597-item index with a linked score | 62,030 |
| Linked index question × system × protocol scores | 1,234,215 |

An exam question can recur across systems, releases, protocols and metrics. The public index’s **Scored** counter counts each distinct index ID once. It includes a question if any eligible system has a recorded score, including systems below the display cutoff. The neighboring validation counter tracks independent human review of the disease labels. This release has no such reviews. The original MedAgentBoard logs supply the clinical inputs for all 200 Tongji Hospital mortality items. [Released logs](https://zenodo.org/records/22299495)

## How to interpret a filtered score

- **Which systems appear.** Columns start with the highest-ranked ten systems on the full protocol. A tie retains the source-derived competition rank and uses model name to order the display. Seventeen protocols offer an additional cutoff-tie switch. Eighty protocols have at least ten ranked configurations. The other 243 show all available ranked configurations. Some names identify variants of a single model or prompting system.
- **Which questions count.** Each conventional leaderboard uses the shared scored question set fixed when that leaderboard was built. A disease filter intersects that same set. Repeated scored attempts are averaged within a question, and those question scores receive equal weight. Items outside the common cohort are still available in the question reader and identified there. A question search narrows the reader while the slice score continues to use the disease and specialty selection.
- **Pairwise preferences.** Real-POCQi uses actual physician judgments. The filtered score weights those judgments and displays both questions and judgments for each system. Models can have different opponents and different denominators. A missing score is distinct from zero.
- **Metric and scale.** The protocol identifies the grading rule and whether higher or lower is better. Use the CSV button to export the selected model scores, metric, filter settings and denominators. Small disease slices are descriptive. The browser keeps scores within their original benchmark and protocol.

## How questions get ICD codes

1. The index supplies the condition, role, code and provenance when the native evaluation question has a verified match. HealthBench matches by the original prompt ID and the index hash. Strong original matches preserve the answer, the question and its options. Further matches and newly assigned IDs follow the v2 crosswalk. The item view shows both IDs. [Identity rules and coverage](../../CHANGES_index_v2.md#item-identity-and-scores)
2. An additional 87 native question IDs received a tested-condition label by an exact rule. The stem explicitly asks for a diagnosis and the keyed answer exactly matches one unambiguous official ICD-10-CM description. The index supplies the chapter and CCSR grouping from the same release. The lookup uses FY2026 ICD-10-CM, April 1 update, and CCSR v2026.1. [CMS code descriptions](https://www.cms.gov/files/zip/april-1-2026-code-descriptions-tabular-order.zip) · [AHRQ CCSR reference](https://hcup-us.ahrq.gov/toolssoftware/ccsr/DXCCSR-v2026-1.zip)
3. The default disease filter selects the **tested** condition. Other roles are clinical context, ruled-out diagnosis, incorrect option and source-provided case diagnosis. **Any indexed role** includes all of them. Specialty presets select the ICD prefixes shown next to their names. A prefix covers a disease class and can span multiple clinical specialties. An independent **Publisher specialty** filter uses the labels supplied in AfriMed-QA, Real-POCQi or the named PeruMedQA specialty exam. Questions with no disease code remain browsable by leaderboard.

## Text, attribution and access

A benchmark enters the disease index only when its license or published terms allow display of its question text. Benchmarks built on MIMIC data stay excluded. Both readers display HealthBench prompts under MIT and link to the original prompt through the ID resolver. Both omit rubrics and ideal completions.

MedBullets, both MedDialog benchmarks (healthcaremagic and icliniq), Lay summaries · med_easi (MED-EASi), HQA and HQA2 appear only in the comparison. Their 23 leaderboards retain scores, denominators and source links. Each question panel reads “Question text not licensed for display.” EHRSQL, EHRFlowBench and EpiKG ClinicalBench remain comparison-only under the MIMIC rule. [Benchmark catalog](../../config/benchmark_catalog_v2.csv) · [Question display policy and counts](../../CHANGES_text_policy.md)

Question and model-output permissions are evaluated separately. Some releases supply a score and withhold the model answer. Others permit displaying an option letter or parsed answer category. A missing grade is displayed explicitly. Restricted inputs, options and previews use the same publication rules for both editions.

The AfriMed-QA team’s 2024 GitHub evaluator provides the recorded AfriMed-QA questions and outputs under CC BY-NC-SA 4.0. Its separate Hugging Face question bank requires login. Non-AfriMed companion questions follow their own source licenses. All 3,009 KorMedMCQA keys were checked against the published profession and test-row identifiers. [AfriMed-QA results](https://github.com/intron-innovation/AfriMed-QA/tree/9bb0ffc03ef41a0568c3f47223a23997922afb52/results) · [KorMedMCQA revision](https://huggingface.co/datasets/sean0042/KorMedMCQA/tree/79efd6f91edfc8036330d7a4daa88b9f2deb9a82)

## Rebuild and check the comparison

The public packets live under `docs/demo/compare-data` and the local reader’s data live under `data/comparison_v2`. With the archive and v2 crosswalk available, run the following from the repository root.

```sh
.venv/bin/python scripts/build_answer_browser.py --archive ../output/recorded-medical-benchmarks
.venv/bin/python scripts/rebuild_public_explorer.py
.venv/bin/python scripts/validate_answer_browser.py --local data/comparison_v2
```

Each record in the downloadable score table carries the two item IDs, source release and locator, model, protocol, metric, mean grade, contributing attempt count and shared-cohort membership. The original ranks and comparison display cutoff are preserved. [Score table](../../data/explorer_evaluations.parquet) · [Full rebuild and validation](../../CHANGES_index_v2.md#rebuild-and-check-locally)

## Condition-label queue

The index queue contains one row for each of the 55,212 new canonical items. These questions can be browsed while condition labels are pending. The comparison also retains the original deterministic exact-diagnosis annotations for 87 native IDs. Labeling requires a separate approval. [Queue, prompt and estimates](../../CHANGES_index_v2.md#condition-label-queue-and-estimates)
