# Disease index v2 · all recorded leaderboards

This entry documents the November 29 release at `5aad179`. The December 1 release updates the counts, eligibility rule and HealthBench display policy. [Current release](CHANGES_text_policy.md)

The 80 release-specific entries in the recorded comparison resolve to **59 benchmarks**. The index now includes 56 of them. Forty-five have their first index representation, and 11 share material with the original index. LiveClin remains a separate, previously indexed collection. The 57,744 new items are browsable by benchmark while their condition labels await approval. [Benchmark catalog](config/benchmark_catalog_v2.csv)

| Count | Before | After |
| --- | ---: | ---: |
| Distinct index items | 20,693 | 78,437 |
| Distinct index items with at least one recorded score | 11,939 | 64,849 |
| Linked model × item × protocol scores | 263,272 | 1,281,668 |
| Published index condition rows | 27,232 | 27,232 |
| Independently human-validated index items | 0 | 0 |

The comparison covers 23 releases, 323 protocols and 94,143 distinct release/benchmark/item identities. The index crosswalk covers all 92,723 eligible native identities, representing 69,683 distinct index IDs. The 1,420 excluded identities belong to the three benchmarks below. In both readers, 117,339 of 143,740 protocol-question appearances display the question. The public index displays text for 70,596 of its 78,437 distinct items.

## Excluded benchmarks

| Benchmark | Native items | Access | Reason |
| --- | ---: | --- | --- |
| EHRSQL | 1,000 | Credentialed | Built on MIMIC-III and eICU. [Source repository](https://github.com/glee4810/EHRSQL) |
| EHRFlowBench | 20 | Public | Part of the released benchmark uses the MIMIC-IV demo. The complete benchmark is excluded under the MIMIC rule. [HealthFlow source](https://github.com/yhzhu99/HealthFlow) |
| EpiKG ClinicalBench | 400 | Credentialed | Uses 43 MIMIC-IV patient records. [Dataset card](https://huggingface.co/datasets/alexstinard/epikg-clinicalbench) |

Their comparison boards retain their original score, denominator and source information. The disease index, its crosswalk and its label queue have zero rows for these benchmarks. MEDEC in this archive uses the public MEDEC-MS test material. The MedAgentBoard mortality board uses the Tongji Hospital cohort. Other tasks in the release inventories without a qualifying leaderboard fall outside the 80 entries. [MEDEC license and release](https://github.com/abachaa/MEDEC) · [MedAgentBoard released logs](https://zenodo.org/records/22299495)

## Benchmarks included

Each suite task has its own row. MedQA appears once with five result sources. AfriMed-QA multiple-choice releases share a benchmark, and short-answer AfriMed-QA has a separate row. MMLU subject boards and the released pooled MMLU medical board keep their memberships. An item can belong to more than one row. The table counts distinct IDs within a benchmark, so its columns should not be summed to obtain index totals.

“On boards” counts canonical items observed on that benchmark's qualifying protocols, including ungraded attempts. “New IDs” counts newly created index IDs in that membership. “In index” also includes previously indexed questions outside those protocols. “Prior” indicates that some previously indexed items belonged to the benchmark.

| Benchmark | Prior | On boards | New IDs | In index |
| --- | --- | ---: | ---: | ---: |
| ACI-Bench | no | 120 | 120 | 120 |
| AfriMed-QA (MCQ) | no | 14,325 | 14,325 | 14,325 |
| AfriMed-QA (short answer) | no | 4,298 | 4,298 | 4,298 |
| CSEDB | no | 2,069 | 2,069 | 2,069 |
| HeadQA | no | 1,000 | 1,000 | 1,000 |
| HealthBench | yes | 5,000 | 0 | 5,000 |
| HIVMedQA | no | 63 | 63 | 63 |
| HQA | no | 200 | 200 | 200 |
| HQA2 | no | 200 | 200 | 200 |
| ICPC-2 code selection | no | 435 | 435 | 435 |
| IgakuQA | no | 2,000 | 2,000 | 2,000 |
| KorMedMCQA | no | 3,009 | 3,009 | 3,009 |
| Lay summaries · cochrane | no | 100 | 100 | 100 |
| Lay summaries · elife | no | 100 | 100 | 100 |
| Lay summaries · med_easi | no | 100 | 100 | 100 |
| Lay summaries · PLABA | no | 100 | 100 | 100 |
| Lay summaries · plos_genetics | no | 100 | 100 | 100 |
| MedBullets | yes | 320 | 32 | 340 |
| MedCalc-Bench | no | 1,000 | 1,000 | 1,000 |
| MedDialog · healthcaremagic | no | 1,000 | 1,000 | 1,000 |
| MedDialog · icliniq | no | 1,000 | 1,000 | 1,000 |
| MEDEC | no | 597 | 597 | 597 |
| MedExQA | no | 1,035 | 1,035 | 1,035 |
| MedHallu | no | 1,000 | 1,000 | 1,000 |
| MedicationQA | no | 689 | 689 | 689 |
| MEDIQA-QA | no | 150 | 150 | 150 |
| MedMCQA | yes | 3,411 | 281 | 4,464 |
| MedQA | yes | 1,992 | 246 | 2,791 |
| MedXpertQA Reasoning | no | 2,058 | 2,058 | 2,058 |
| MedXpertQA Understanding | no | 877 | 877 | 877 |
| MEQS | no | 200 | 200 | 200 |
| MMLU anatomy | yes | 135 | 0 | 149 |
| MMLU clinical knowledge | yes | 3,493 | 3,315 | 3,609 |
| MMLU college medicine | yes | 2,318 | 2,228 | 2,423 |
| MMLU medical | yes | 1,026 | 252 | 1,026 |
| MMLU medical genetics | yes | 100 | 0 | 111 |
| MMLU professional medicine | yes | 272 | 0 | 303 |
| MMLU virology | no | 2,024 | 2,024 | 2,024 |
| MMLU-Pro Health | no | 1,184 | 1,184 | 1,184 |
| MMMU · Basic Medical Science | no | 35 | 35 | 35 |
| MMMU · Clinical Medicine | no | 35 | 35 | 35 |
| MMMU · Diagnostics and Laboratory Medicine | no | 35 | 35 | 35 |
| MMMU · Pharmacy | no | 35 | 35 | 35 |
| MMMU · Public Health | no | 35 | 35 | 35 |
| MMOral-OPG | no | 491 | 491 | 491 |
| MTBBench HANCOCK | no | 390 | 390 | 390 |
| MTBBench MSK | no | 183 | 183 | 183 |
| MTSamples | no | 427 | 427 | 427 |
| MTSamples Procedures | no | 128 | 128 | 128 |
| PathVQA | no | 200 | 200 | 200 |
| PeruMedQA | no | 8,380 | 8,380 | 8,380 |
| PubMedQA | yes | 1,149 | 149 | 1,149 |
| RaceBias | no | 167 | 167 | 167 |
| Real-POCQi | no | 620 | 620 | 620 |
| TJH mortality | no | 200 | 200 | 200 |
| VQA-RAD | no | 200 | 200 | 200 |

## Item identity and scores

The private pipeline item table and the public explorer item table both contain 78,437 stable IDs. Each carries clinical task, care setting, user role, response format, evaluation method, reference standard and harmonization provenance. Benchmark-level descriptions supply the harmonized task context. Evaluation methods come from the native protocols. An item's memberships and native source locators are available in the crosswalk. [Public item table](data/explorer_items.parquet) · [Native-to-index crosswalk](data/benchmark_crosswalk_v2.parquet)

The importer retains original identifiers for strict archive matches, including the original HealthBench prompt-hash mapping. Across compatible text banks it matches an unambiguous normalized question, the full set of option texts and the resolved reference. Different distractors, ambiguous copies, case-dependent prompts, and visual inputs without a verified cross-release identity keep release-scoped IDs. The old crosswalk's looser relationships are retained as metadata. For 398 ungraded MedAgentsBench questions filed under an earlier subtask, the input and labeled choices exactly match a unique corrected input. Those native attempts keep their original missing grade.

Graded attempts from **every recorded model** in an eligible protocol contribute to the index. The 1,281,668 results summarize 1,438,643 graded attempts out of 1,486,670 attempts. Each result identifies its model, metric, cohort membership, native item, source URL and locator. Missing grades stay missing. The browser preserves its original top-ten ranking with cutoff ties, including 982,029 attempt records across 2,114 ranked entries. Real-POCQi supplies physician pairwise preferences and has no written gold answer. [Scored results](data/explorer_evaluations.parquet) · [Comparison guide](docs/demo/comparison-data.md)

The importer recovered all 200 Tongji mortality prompts from the released MedAgentBoard logs by native ID and checked that the saved outcome agreed across runs and with the normalized bank. The 3,009 KorMedMCQA inputs use the recorded profession and row identifiers, checked against every released answer key. Their prompt and reference provenance remain traceable. [Tongji logs](https://zenodo.org/records/22299495) · [KorMedMCQA revision](https://huggingface.co/datasets/sean0042/KorMedMCQA/tree/79efd6f91edfc8036330d7a4daa88b9f2deb9a82)

## Question text and access

The CSV records the license name, evidence URL, access category, verification date, reference coverage and publication decision per benchmark. License evidence comes from the Hugging Face dataset API or the primary LICENSE file for 51 rows. For eight rows the publisher instead records the terms in a deposit, notice, government policy or README, or offers no dataset license. The catalog links the actual evidence in each case. Access refers to the underlying question bank. For example, AfriMed-QA requires login there, while the evaluator provides openly licensed results and question text. [Catalog and evidence URLs](config/benchmark_catalog_v2.csv)

- **HealthBench and MedBullets.** All 5,000 HealthBench items retain their IDs and resolver. Both editions suppress the prompts, options, references, answer prose and previews. All 340 MedBullets items withhold question text because the source provides no data license. Numerical grades and safe answer-choice letters remain available. [HealthBench publication request](https://huggingface.co/datasets/openai/healthbench) · [MedBullets source](https://github.com/HanjieChen/ChallengeClinicalQA)
- **Additional third-party material.** Both MedDialog tasks withhold 2,000 questions, MED-EASi withholds 100, and HQA/HQA2 withhold 400. The applicable source terms do not establish onward permission for these texts. The HQA evaluation code's Apache license is recorded alongside the underlying HealthQA access terms. [MedDialog](https://huggingface.co/datasets/bigbio/meddialog) · [HealthQA authors](https://github.com/mingzhu0527/HAR)
- **Attribution and images.** The Japanese Ministry of Health, Labour and Welfare is credited for the original Japanese IgakuQA exam text. The reader displays 1,999 prompts and withholds one with third-party attribution. It links to the original exam for images. MTSamples.com is credited for the transcription text. Its notice requests notification before external distribution. This branch was rebuilt locally. [Japan Ministry terms](https://www.mhlw.go.jp/chosakuken/) · [MTSamples notice](https://raw.githubusercontent.com/microsoft/clinical_visit_note_summarization_corpus/dde247562873c6f0169e3f1501bde2ff3a03e044/NOTICE)
- **Image dependence.** A benchmark is marked “yes” if its covered items include a known or possible visual input. The item flag uses native modality tags where available, visual-task provenance, and explicit references to a figure in the released text. A source narrative can mention an image without requiring it for every downstream question. HANCOCK has mixed modality without per-step tags. The label queue flags 2,135 such items and supplies their recorded text and reference. The condition prompt receives no image pixels.

## Condition-label queue and estimates

All **57,744** new canonical IDs have a nonempty recorded question and a ready Stage 2 input. The tracked queue contains identifiers and status. The private workspace contains the actual inputs, including protected source text. The approved future labeling run can target this queue with `BENCHMARK_INDEX_WORKSPACE="$PWD/data/label_queue_v2"`. Each ID appears once. The existing 27,232 condition rows are preserved. The comparison also retains its historical exact-diagnosis rule for 96 native questions. [Queue manifest](data/condition_queue_v2.parquet)

The exact prompt header is `# Condition labeling prompt, version 1.2.0`. SHA-256 of the full template is `a345ead6702c18672458c2723de5057dd9f5d0cb1870d153b2df3cd784660cf7`. Stage 2 replaces `{{ITEM_JSON}}` with the stable item ID, question, choices, answer key or reference, and explanation. [Full prompt template](prompts/label_conditions.md)

| Model | Estimated elapsed time for one pass | Estimated USD |
| --- | --- | ---: |
| Local Ollama `qwen2.5:7b` | About 291 hours (12.1 days) at the median prior throughput. Historical range 90–452 hours. | $0 in model/API fees, excluding electricity |
| Gemini 2.5 Flash-Lite, standard paid inference | 32–96 hours at an assumed 30–10 completed items/minute | $8.38 |

The local estimate uses five earlier 20-item timing blocks for the installed `qwen2.5:7b-instruct` tag on this machine. They ranged from 2.13 to 10.72 items/minute, with a median of 3.31. Gemini throughput is a planning assumption. Its elapsed time depends on account quotas, latency and retries. Both estimates assume one successful response per queued item.

A local Qwen tokenizer measured **71,181,904 input tokens** in the rendered prompts. Re-encoding normalized outputs from 14,084 prior successful Qwen items using the same prompt version projects **3,150,853 output tokens**. The Gemini estimate applies standard rates of $0.10 per million input and $0.40 per million output tokens. Actual Gemini tokenization, request framing, response length and repeated requests can change the bill. The longest input is 10,146 Qwen tokens. For a future local run, the supported setting `BENCHMARK_OLLAMA_NUM_CTX=12288` leaves room for the 1,024-token output allowance. Model calls and labeling spend during this build were zero. [Google pricing](https://ai.google.dev/gemini-api/docs/pricing#gemini-2.5-flash-lite) · [Google rate limits](https://ai.google.dev/gemini-api/docs/rate-limits)

## Rebuild and check locally

From this checkout, the rebuild reads the original local Stage 1 items, the checked-in public baseline and the sibling recorded archive. It writes the extended private table to `data/items.parquet`, the ready Stage 2 inputs to `data/label_queue_v2/data/items.parquet`, and the local comparison packets to `data/comparison_v2/`. Only redistribution-safe artifacts belong in Git. The prepared static readers work directly from the checked-in data.

```sh
.venv/bin/python scripts/index_leaderboards.py
.venv/bin/python scripts/build_answer_browser.py --archive ../output/recorded-medical-benchmarks
.venv/bin/python scripts/rebuild_public_explorer.py
.venv/bin/python scripts/validate_index_v2.py
.venv/bin/python scripts/validate_answer_browser.py --local data/comparison_v2
```

The Tongji cache can be reconstructed from the checked-in v2 items and crosswalk. For an initial build without either, supply `--tjh-logs /path/to/MedAgentBoard_full_log.zip`. To reproduce the token estimate, supply the public Qwen tokenizer file to the offline estimator below. The tokenizer SHA-256 used here is `c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539`. [Qwen tokenizer](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct/blob/main/tokenizer.json)

```sh
.venv/bin/python scripts/estimate_label_queue.py --tokenizer /path/to/tokenizer.json
python3 -m http.server 55290 --bind 127.0.0.1 --directory docs
```

Leave the server terminal open. In a browser, open the [explorer](http://127.0.0.1:55290/demo/) or [comparison](http://127.0.0.1:55290/demo/?view=evidence).

The index validator reconciled every eligible native ID, grade mean and attempt denominator for every model against the archive. The comparison validator checked all 323 boards in both editions, including text visibility, native and canonical IDs, ranked scores and denominators. Browser checks covered desktop and mobile layouts, the 1,000 MedCalc-Bench items, a round trip between an item and its recorded evidence, the MEDEC collection, MIMIC exclusions, the HealthBench resolver, and MedBullets redaction.

The offline unit checks passed with 14 ICD lookup checks across four test methods deferred because they invoke a local embedding model. The Gradio benchmark filter returned all 1,000 MedCalc-Bench items and zero when the E11 condition filter was added. A repeat import reproduced byte-identical catalog, crosswalk, public and private items, queue and Stage 2 inputs.

Condition labels for the new items await approval. Missing reference answers, grades, underlying images, and third-party redistribution grants cannot be recovered from these result files. The catalog reports the available reference count for each benchmark and the readers link back to the source when text is withheld.
