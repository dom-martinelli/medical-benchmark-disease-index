# Recorded model answers in the disease index

Choose a specialty or enter an ICD prefix, select a leaderboard, then pick a question. The score table gives the original full-protocol rank, each model’s score on the selected questions and the denominator. The answer table places models side by side. Expand an attempt to inspect the stored answer, its score and the original file or row. From the content index, **Compare models on these questions** carries the current filters into the comparison. **Compare model answers** opens a single index item. [Open the browser](https://dom-martinelli.github.io/medical-benchmark-disease-index/demo/?view=evidence) · [Example with type 2 diabetes on MedHELM MedQA](https://dom-martinelli.github.io/medical-benchmark-disease-index/demo/?view=evidence&icd=E11&board=medhelm-medqa-v4-0-0-test-d57c80f)

## Coverage on November 27, 2026

| What is counted | Count |
| --- | ---: |
| Evaluation releases with overlapping saved, scored answers for two or more systems | 23 |
| Benchmark entries within those releases | 80 |
| Qualifying leaderboards, including separate configurations, metrics and splits | 323 |
| Question IDs, distinct within release and benchmark | 94,143 |
| Question appearances across the 323 protocols | 143,740 |
| Appearances with question text in the public browser | 88,004 |
| Appearances with question text in the full local archive | 143,540 |
| Saved attempt records for displayed systems, including cutoff ties | 982,029 |
| Attempt records displaying an answer or parsed choice publicly | 785,016 |
| Leaderboards with at least one ICD-coded question in any role | 107 |
| Distinct questions in the original 20,693-item index with a linked score | 11,939 |
| Linked index question × system × protocol scores | 263,272 |

An exam question can recur across systems, releases, protocols and metrics. The public index’s **Scored** counter counts each distinct index ID once. It includes a question if at least one displayed system has a recorded score. The neighboring validation counter tracks independent human review of the disease labels. This release has no such reviews. The local archive retains 200 TJH mortality-forecasting items for which the release supplies predictions and outcomes without the clinical prompt.

## How to interpret a filtered score

- **Which systems appear.** Columns start with the highest-ranked ten systems on the full protocol. A tie retains the source-derived competition rank and uses model name to order the display. Seventeen protocols offer an additional cutoff-tie switch. Eighty protocols have at least ten ranked configurations. The other 243 show all available ranked configurations. Some names identify variants of a single model or prompting system.
- **Which questions count.** Each conventional leaderboard uses the shared scored question set fixed when that leaderboard was built. A disease filter intersects that same set. Repeated scored attempts are averaged within a question, and those question scores receive equal weight. Items outside the common cohort are still available in the question reader and identified there. A question search narrows the reader while the slice score continues to use the disease and specialty selection.
- **Pairwise preferences.** Real-POCQi uses actual physician judgments. The filtered score weights those judgments and displays both questions and judgments for each system. Models can have different opponents and different denominators. A missing score is distinct from zero.
- **Metric and scale.** The protocol identifies the grading rule and whether higher or lower is better. Use the CSV button to export the selected model scores, metric, filter settings and denominators. Small disease slices are descriptive. The browser keeps scores within their original benchmark and protocol.

## How questions get ICD codes

1. The index supplies the condition, role, code and provenance when the native evaluation question has a verified match. HealthBench matches by the original prompt ID and the index hash. For other banks the match requires a unique normalized question, the same correct answer text and the same set of answer options. This preserves the meaning of previously labeled distractors. The item view shows both IDs.
2. An additional 96 native question IDs received a tested-condition label by an exact rule. The stem explicitly asks for a diagnosis and the keyed answer exactly matches one unambiguous official ICD-10-CM description. The index supplies the chapter and CCSR grouping from the same release. The lookup uses FY2026 ICD-10-CM, April 1 update, and CCSR v2026.1. [CMS code descriptions](https://www.cms.gov/files/zip/april-1-2026-code-descriptions-tabular-order.zip) · [AHRQ CCSR reference](https://hcup-us.ahrq.gov/toolssoftware/ccsr/DXCCSR-v2026-1.zip)
3. The default disease filter selects the **tested** condition. Other roles are clinical context, ruled-out diagnosis, incorrect option and source-provided case diagnosis. **Any indexed role** includes all of them. Specialty presets select the ICD prefixes shown next to their names. A prefix covers a disease class and can span multiple clinical specialties. An independent **Publisher specialty** filter uses the labels supplied in AfriMed-QA, Real-POCQi or the named PeruMedQA specialty exam. Questions with no disease code remain browsable by leaderboard.

## Text, attribution and access

The public browser uses the same item scores as the local archive. Text availability varies by source and field. An option letter or parsed category is displayed when that is the available public answer. The question and attempt panels link to the original records. A restricted underlying case can require separate access, and a redacted model response may be unavailable even to users with access to the questions.

- The public AfriMed-QA questions and outputs used here come from the AfriMed-QA team’s 2024 GitHub evaluator records. Their text and the reformatted records derived from it carry **CC BY-NC-SA 4.0**. This applies to the AfriMed-QA banks. Non-AfriMed companion material follows its own source rules. The separate Hugging Face question bank asks users to sign in and accept its terms. [Pinned evaluation files](https://github.com/intron-innovation/AfriMed-QA/tree/9bb0ffc03ef41a0568c3f47223a23997922afb52/results) · [License](https://creativecommons.org/licenses/by-nc-sa/4.0/) · [Gated question bank](https://huggingface.co/datasets/intronhealth/afrimedqa_v2)
- Source licenses and attribution appear under **Scoring and data sources**. Full-text collections include the released MMLU and MMLU-Pro medical subsets, CSEDB, EpiKG, HIVMedQA, Real-POCQi, MedRank and PeruMedQA. The KorMedMCQA question bank was joined by the evaluator’s profession and row identifier and checked against all 3,009 recorded keys. The original source links identify any image needed to interpret a question. [KorMedMCQA revision](https://huggingface.co/datasets/sean0042/KorMedMCQA/tree/79efd6f91edfc8036330d7a4daa88b9f2deb9a82)
- HealthBench publishes released evaluations with an anti-contamination request. Its public panels here show IDs, scores, links and available disease labels. MedBullets question text is also withheld. The full local reader shows the text and saved output that the archive actually contains. [HealthBench](https://openai.com/index/healthbench/) · [MedHELM data access](https://medhelm.org/reproducing_leaderboards)
- The Medmarks releases checked provide aggregate tables for the published models. An item-keyed release of those runs could not be verified. Additional candidate sources require Hugging Face access for ClinicalBench or Measurement DB, or PhysioNet credentialing, training and a data-use agreement for DischargeBench or ReFiSco. These access-dependent records are outside the published 323. [Medmarks](https://github.com/MedARC-AI/medmarks) · [ClinicalBench](https://huggingface.co/datasets/canyuchen/clinicalbench-results) · [Measurement DB](https://huggingface.co/datasets/measurement-db/measurement-db) · [DischargeBench](https://physionet.org/content/mimic-iv-ext-dischargebench/1.0.0/) · [ReFiSco](https://physionet.org/content/refisco/1.0/)

## Rebuilding from the recorded archive

Run from the repository root with the local normalized archive available. The build reads the protocol and rank CSVs, strict index crosswalk, per-release items and responses, and original common-cohort IDs. The validation checks every displayed model’s full-protocol denominator and score, each consolidated item score, public redactions and the public/local identity of the attempts. Building these pages uses the recorded runs.

```sh
ARCHIVE="../output/recorded-medical-benchmarks"
python3 scripts/build_answer_browser.py --archive "$ARCHIVE"
python3 scripts/rebuild_public_explorer.py
python3 scripts/validate_answer_browser.py --local "$ARCHIVE/compare-data"
```

The public packets live under `docs/demo/compare-data`. The local top-ten reader loads the `compare-data` directory beside its own HTML file. The public, item-keyed scores are also available as [Parquet](../../data/explorer_evaluations.parquet). Each row contains the source URL and locator, native and index IDs, model, protocol, metric, item score, count of scored attempts and shared-cohort membership.

## Extending ICD coverage locally

The archived questions have a separate local classification queue. It contains **57,905 distinct classifier inputs** for **71,781 native question IDs** in this snapshot. Preparation skips existing index matches, existing exact codes, empty prompts and items with a recorded image dependency. An identical question, ordered options and reference share one classifier input across repeated protocols and releases. This queue includes uncoded questions that may have no disease to assign.

```sh
ARCHIVE="../output/recorded-medical-benchmarks"
export BENCHMARK_INDEX_WORKSPACE="$(cd .. && pwd)/output/leaderboard-icd-classification"
python3 scripts/answer_classification.py --archive "$ARCHIVE" --workspace "$BENCHMARK_INDEX_WORKSPACE"
export BENCHMARK_INDEX_LOCAL_ONLY=1 OLLAMA_MODEL=qwen2.5:7b-instruct
.venv/bin/python run.py --stage label --skip-model-pull
```

The last command uses the existing local condition-labeling prompt and produces the project’s 50-question pilot for review in `$BENCHMARK_INDEX_WORKSPACE/data/pilot_labels.md`. The input contains only the benchmark question, options and reference. After reviewing the pilot, the project’s `run.py --stage label --approve-pilot --skip-model-pull` command resumes the checkpoints with the same environment. The classification queue and checkpoints stay outside the public repository. The posted results use the previously indexed and exact-match labels described above.

To include a completed coding run, keep the workspace environment set and run the following. The optional import verifies native question fingerprints, official code membership, roles and reference versions. It records labeler, prompt and lookup provenance, leaves unmatched conditions uncoded and preserves existing links.

```sh
.venv/bin/python run.py --stage code
python3 scripts/build_answer_browser.py --archive "$ARCHIVE" --classification-workspace "$BENCHMARK_INDEX_WORKSPACE"
python3 scripts/rebuild_public_explorer.py
python3 scripts/validate_answer_browser.py --local "$ARCHIVE/compare-data"
```
