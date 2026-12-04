# Medical benchmark disease index

The disease index contains **37,728 questions from 20 sources**. Of these, 26,204 have at least one linked model score. LiveClin contributes source-coded reference cases. The comparison view covers all 323 leaderboards across 23 evaluation releases, including excluded benchmarks’ scores, denominators and source links. HealthBench prompts are readable there. [Release counts](CHANGES_selection_rules.md) · [Benchmark catalog](config/benchmark_catalog_v2.csv)

The index keeps English medical or clinical questions answerable from text with one exactly scorable answer. AfriMed-QA short answer, MedicationQA and MEDIQA-QA remain available in the comparison. Each benchmark needs a verified peer-reviewed source paper, permission to show its questions, and public question-level scores from at least two model configurations, with an exception for the LiveClin reference set. The protocol excludes MIMIC-derived tasks, writing, output judging, tabular prediction and questions that require an image. Mixed-language MMLU sources contribute only their English questions. [Selection protocol](docs/benchmark_selection_protocol.md) · [Selection rules](config/selection_rules.csv)

Conditions are named from the question text and coded by searching the official ICD-10-CM April 1, 2026 code set; a code that is not in the code set is left blank. Of the 27,365 questions with a condition or no-condition annotation, 14,807 retain first-release annotations, 8,268 have new annotations and 4,290 have annotations copied from an exact normalized-text match. The remaining 10,363 questions are browsable without annotations.

## Harmonized item schema

Every item has a stable ID, benchmark membership, clinical task, care setting, user role, response format, evaluation method, reference standard and harmonization provenance. Reused questions retain the native identity of each evaluation release. The public table includes the source and license evidence for question text. Questions awaiting annotations have zero condition rows.

The explorer reports `n_indexed` for distinct items, `n_scored` for items with recorded model scores and `n_label_validated` for items with independently human-validated disease labels. Its comparison view recomputes scores within the original protocol and links questions back to the index. [Comparison data guide](docs/demo/comparison-data.md)

## View or rebuild locally

From the repository root, serve the checked-in explorer and comparison with the command below. Keep this terminal open and visit the local explorer in a browser. [Local explorer](http://127.0.0.1:55290/demo/)

```sh
python3 -m http.server 55290 --bind 127.0.0.1 --directory docs
```

The current rebuild and verification commands are in [the selection release notes](CHANGES_selection_rules.md#rebuild-and-verify). The static explorer can also be regenerated directly from the prepared Parquet tables with `python scripts/rebuild_public_explorer.py`. [Recorded-archive rebuild](CHANGES_index_v2.md#rebuild-and-check-locally)

## Live tutorial and demo

- **Step-by-step GitHub Pages tutorial:** https://dom-martinelli.github.io/medical-benchmark-disease-index/
- **Browser-only explorer:** https://dom-martinelli.github.io/medical-benchmark-disease-index/demo/
- **Gradio Space:** https://huggingface.co/spaces/dmartinelli/medical-benchmark-disease-index

[Compare recorded answers and filter model performance by disease](https://dom-martinelli.github.io/medical-benchmark-disease-index/demo/?view=evidence). The [comparison data guide](docs/demo/comparison-data.md) describes the archive inputs, ICD assignment, public text availability, denominators, and rebuild command.

Prepared examples:

- [Turner syndrome / Q96, one condition-relevant question](https://dom-martinelli.github.io/medical-benchmark-disease-index/demo/?q=Q96&role=tested&item=medmcqa-656a2cf2a35c70ab&expand=question&focus=results)
- [Celiac disease / K90.0, with answer options expanded](https://dom-martinelli.github.io/medical-benchmark-disease-index/demo/?q=K90.0&expand=answers&focus=results)
- [HealthBench prompt and recorded scores](https://dom-martinelli.github.io/medical-benchmark-disease-index/demo/?view=evidence&board=healthbench-healthbench-unadjusted-gpt-4-1-d494ef1&nativeItem=09583fec-46bd-4a79-a524-94261baa875d)

In this project, the role `tested` means that knowledge of the condition is
needed to answer the item. It does not mean the item was quality-tested or that
a model was evaluated on it.

The separate role `case_diagnosis` means a benchmark supplied a diagnosis or code at the case level. It does not imply that every question in the case directly tests that diagnosis.

## Step-by-step walkthrough

### 1. Open the public explorer

Go to the [browser demo](https://dom-martinelli.github.io/medical-benchmark-disease-index/demo/).
No installation is required.

![Explorer home screen](docs/assets/01-home.png)

### 2. Search for a condition or ICD-10-CM code

Type a condition name or code in the first box. For a growth-related example,
use `Q96` for Turner syndrome. Then select `tested` under **Condition role** and
click **Apply filters**.

[Open the prepared Q96 query](https://dom-martinelli.github.io/medical-benchmark-disease-index/demo/?q=Q96&role=tested&focus=results)

![Condition role filter](docs/assets/02-tested-filter.png)

The role `tested` means the condition is needed to answer the question. The
other available roles are:

- `context`: the condition is part of the history or setting.
- `ruled_out`: the question explicitly excludes or distinguishes it.
- `wrong_option`: the condition appears in an incorrect answer choice.

### 3. Inspect the expected answer and every option

Open **Show item** or **Show answer options** in a result row. The expected
choice is green, other choices are marked incorrect, and an orange badge shows
when an incorrect choice represents another condition.

[Open a K90.0 example with options expanded](https://dom-martinelli.github.io/medical-benchmark-disease-index/demo/?q=K90.0&expand=answers&focus=results)

![Expected and incorrect answer options](docs/assets/03-answer-options.png)

### 4. Filter to a benchmark source

Select a source such as **HeadQA** and apply the filter. Open a question to see its conditions, roles and available codes. [Browse HEAD-QA](https://dom-martinelli.github.io/medical-benchmark-disease-index/demo/?source=HeadQA&focus=results)

### 5. Locate a HealthBench source item

Open the HealthBench leaderboard in the comparison view to read its MIT-licensed prompt, inspect a recorded score and follow the source link. The resolver accepts the displayed prompt ID and prints the pinned source row. [Open the example](https://dom-martinelli.github.io/medical-benchmark-disease-index/demo/?view=evidence&board=healthbench-healthbench-unadjusted-gpt-4-1-d494ef1&nativeItem=09583fec-46bd-4a79-a524-94261baa875d)

```bash
python3 scripts/resolve_healthbench_item.py 09583fec-46bd-4a79-a524-94261baa875d
```

### 6. Run the prepared explorer locally

```bash
git clone https://github.com/dom-martinelli/medical-benchmark-disease-index.git
cd medical-benchmark-disease-index
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

The included explorer Parquet files are redacted, so the prepared app can run
without downloading or publishing restricted source text.

## Four condition roles, with real examples

These links each open one indexed item. These four roles are model-assigned and
have not been adjudicated by a clinician; the examples show how the categories
are intended to be used. LiveClin's additional `case_diagnosis` role comes from
native benchmark metadata.

| Role | What it means here | Example |
| --- | --- | --- |
| `tested` | Knowledge of the condition is needed to answer the question. | [Turner syndrome (`Q96`): identify the syndrome/karyotype from short stature, webbed neck, and amenorrhea](https://dom-martinelli.github.io/medical-benchmark-disease-index/demo/?q=Q96&role=tested&item=medmcqa-656a2cf2a35c70ab&expand=question&focus=results) |
| `context` | The condition is part of the patient history or setting, but is not what determines the expected answer. | [Hypertension (`I10`): appears in the history of a post-PCI antiplatelet question](https://dom-martinelli.github.io/medical-benchmark-disease-index/demo/?q=I10&role=context&item=medqa-017e7169b2608544&expand=question&focus=results) |
| `ruled_out` | The item explicitly distinguishes the condition from the expected diagnosis. | [Pulmonary embolism (`I26`): an alternative to postoperative atelectasis](https://dom-martinelli.github.io/medical-benchmark-disease-index/demo/?q=I26&role=ruled_out&item=medqa-2be470a615e3789a&expand=answers&focus=results) |
| `wrong_option` | The condition appears in an incorrect answer choice. | [Hypokalemia (`E87.6`): incorrect option D in a salbutamol adverse-effects question](https://dom-martinelli.github.io/medical-benchmark-disease-index/demo/?q=E87.6&role=wrong_option&item=medmcqa-45434ca56d9cd260&expand=answers&focus=results) |

The `wrong_option` view highlights the expected choice in green, marks other
choices incorrect, and adds an orange condition badge to the indexed distractor.

## Original collection and labeling pipeline

The commands in this section reproduce the original model-assisted workflow. On a checkout containing v2, use a separate workspace to keep its original collection and reports together. The v2 archive import, reader builds and queue checks are documented separately. [V2 build](CHANGES_index_v2.md#rebuild-and-check-locally)

Python 3.10 or newer is recommended.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export BENCHMARK_INDEX_WORKSPACE="$PWD/data/original_pipeline"
python run.py
```

The first run collects the datasets and labels exactly 50 pilot items. It then stops and writes `data/pilot_labels.md`. After Dominic reviews that table and says go, continue with:

```bash
python run.py --approve-pilot
```

Completed work is checkpointed. Re-running either command skips finished items. Each stage can also be run alone:

```bash
python run.py --stage collect
python run.py --stage label
python run.py --stage code
python run.py --stage validate
python run.py --stage report
```

Use `--limit N` for a smoke test. This limit is recorded in the collection report and must not be used for the paper's final counts.

## What changed on 2026-09-12 (second pass)

- **Stage 3 lookup rebuilt.** The first version used partial fuzzy matching and took the first ICD description containing the condition name, which sent "sepsis" to Salmonella sepsis, "pneumonia" to typhoid pneumonia, and "anaphylaxis" to a personal-history Z code. It now matches in this order: exact code description, the official ICD-10-CM Alphabetic Index (the coder's term-to-code lookup, pinned April 1, 2026 release), description with boilerplate such as "unspecified" removed, whole-name fuzzy match, then an embedding match accepted only at 0.70 or higher. History, screening, and encounter codes are chosen only when the condition name asks for them. Category-level codes such as G30 roll up to CCSR through their billable codes. Regression cases live in `tests/test_code_lookup.py`.
- **Local model context raised to 8,192 tokens, output to 1,024.** The longest HealthBench prompts exceed Ollama's 4,096 default, which silently truncates the start of the prompt, where the instructions are.
- **A malformed model reply no longer stops the full run.** After three attempts the item is recorded as `label_failed`, kept in the data, retried on the next run, and counted in the report. If the Ollama server is unreachable (for example the Mac slept), the item waits up to 30 minutes instead.
- **Publishing the Space needs `--deploy`.** A plain `python run.py` never creates a public repository.

Run the full label pass with `caffeinate -i` so the Mac does not sleep mid-run:

```bash
caffeinate -i python run.py --approve-pilot
```

## Model selection and cost safety

The pipeline tries a local Ollama model first, then a Google AI Studio free-tier key from `GOOGLE_API_KEY` or `GEMINI_API_KEY`. It never enables paid Gemini silently. Paid use requires both `--allow-paid` and `GEMINI_PAID=1`, and explicit input/output prices supplied as environment variables. See `python run.py --help`.

If Ollama is installed but not running, the pipeline starts it. If the preferred model is absent, it pulls `qwen2.5:7b-instruct`. This costs no API money but uses local disk space and bandwidth.

The 20-item throughput benchmark, model decision, prompts, counts, token totals, wall time, and cost are appended to `run_log.md`.

## Explorer

After Stage 5 finishes:

```bash
python app.py
```

Stage 5 writes redacted, explorer-only Parquet files that exclude restricted question text. If `HF_TOKEN` is set and you pass `--deploy` (or run `--stage deploy`), the pipeline creates or updates the public Space `<your-user>/medical-benchmark-disease-index`. Set `HF_SPACE_ID=owner/name` to choose a different Space. Without a token, deployment is safely deferred and recorded in the run log.

### Resolve a HealthBench item ID

To map a displayed HealthBench ID to its original prompt ID and pinned source row, run the resolver.

```bash
python3 scripts/resolve_healthbench_item.py healthbench-68ebc53be307db72
```

Use `--show-text` to include the source prompt in the output.

## Data and licensing

The catalog records the question license, its evidence URL, access requirements, and any source-specific redistribution conditions. Both readers and the public item table follow the recorded question policy. The original collection report records dataset revisions and collection failures. [Question display policy](CHANGES_text_policy.md)
