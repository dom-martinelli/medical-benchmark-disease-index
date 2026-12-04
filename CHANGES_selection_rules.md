# Disease index selection and annotations, December 3, 2026

The disease index includes **37,728 questions from 20 sources**. The comparison retains **323 leaderboards across 23 evaluation releases**, with protocol scores, denominators, saved attempts and source links. HealthBench prompts remain readable in the comparison.

## Selection

The archive catalog covers 59 benchmarks with recorded question-level results. Three MIMIC-derived benchmarks and six sources without permission to display their questions were excluded before forming the candidate bank. LiveClin contributes source-coded reference cases. The other sources require public question-level results from at least two model configurations, medical or clinical content, one correct answer that can be scored exactly, and permission to show the question. [Protocol](docs/benchmark_selection_protocol.md) · [Source-paper review](config/benchmark_peer_review_FIRST_PASS.csv)

| Rule in application order | Questions removed | Questions remaining |
| --- | ---: | ---: |
| Candidate bank, 51 sources | | 75,597 |
| `preprint_only` | 10,009 | 65,588 |
| `source_paper_unverified` | 3,139 | 62,449 |
| `not_english` | 16,786 | 45,663 |
| `not_closed_ended` | 5,137 | 40,526 |
| `not_patient_question` | 1,287 | 39,239 |
| `needs_image` | 1,511 | 37,728 |

The English-language rule excludes PeruMedQA and CSEDB in full. For the three mixed-language MMLU sources it classifies each question with langid after collapsing whitespace and taking the first 400 characters. The closed-ended rule removes 4,298 AfriMed-QA short-answer questions, 689 MedicationQA questions and 150 MEDIQA-QA questions from the index. All three retain their comparison leaderboards. MedCalc-Bench numeric answers, MEDEC error flags, PubMedQA yes/no/maybe answers and MTBBench MSK yes/no options remain eligible. Image dependence is recorded per question. Remove one benchmark row from the selection config to restore that source wherever its questions satisfy the remaining rules. Rebuild both readers. The catalog records applicable reason codes in `exclusion_reason` and the underlying display restrictions in `text_exclusion_reason`. Its membership-based counts can overlap because a shared question can appear under multiple benchmarks. The flow counts each canonical question once by its primary source. [Selection config](config/selection_rules.csv) · [Per-source flow](docs/selection_flow_counts.csv) · [Catalog](config/benchmark_catalog_v2.csv)

## Annotations and scores

| Origin among included questions | With an annotation | With a named condition | With an ICD code |
| --- | ---: | ---: | ---: |
| First release, including LiveClin | 14,807 | 11,329 | 10,343 |
| Newly imported | 8,268 | 5,691 | 5,648 |
| Copied from exact normalized-text duplicates | 4,290 | 3,148 | 2,860 |
| **Total** | **27,365** | **20,168** | **18,851** |

**10,363 questions still have no annotation** and retain the existing uncoded display. In total **18,877 questions have no ICD code**, including questions with a no-condition category or a named condition without a code. **26,204 questions have at least one linked score**, accounting for 667,557 question × model × protocol scores. Coverage counts include every model with a recorded score, including models below the comparison display cutoff.

Conditions are named from the question text and coded by searching the official ICD-10-CM April 1, 2026 code set; a code that is not in the code set is left blank. The import preserves named conditions, roles and no-condition categories. It uses the existing ICD chapter mapping and AHRQ CCSR v2026.1, including descendant-based CCSR assignment for code headers. LiveClin retains its native case diagnoses.

All 454 input files were read. Of 11,350 supplied IDs, 11 belonged to previously excluded MedDialog, HQA or HQA2 questions outside the candidate bank. Of the 11,339 matched questions, 8,268 passed selection. Existing annotations take precedence. For copying, the entire question is lowercased, runs of non-word characters become single spaces, and the result is trimmed. Empty strings are ineligible. If several direct donors share a stem, the import prefers first-release annotations, then the lowest item ID within the same origin.

## Rebuild and verify

From the repository root, use the prepared Parquet tables and the recorded evaluation archive. To repeat the import, pass the two directories containing the completed batches. Each must contain `batch_*/labels.jsonl`. Rebuilding from the committed tables needs no annotation inputs.

```sh
python scripts/import_condition_labels.py --codebook ~/icd_label_runs/codebook/codes.tsv "$BATCH_DIRECTORY_1" "$BATCH_DIRECTORY_2"
```

```sh
python scripts/build_answer_browser.py --archive ../output/recorded-medical-benchmarks
python scripts/rebuild_public_explorer.py
python scripts/selection_flow.py
python scripts/validate_index_v2.py
python scripts/validate_answer_browser.py --local data/comparison_v2
```

The item table retains the candidate bank for reproducible selection and comparison prompt permissions. An empty `selection_reason` identifies the disease-index cohort. The static explorer publishes only that cohort. The comparison uses full native protocol cohorts for unfiltered scores and only offers disease-index links for included items.
