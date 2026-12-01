# Question text policy · December 1, 2026

The disease index includes a benchmark only when its license or published terms allow display of its question text. Benchmarks built on MIMIC data stay excluded. The catalog records the display policy, source evidence and exclusion reason for each reviewed benchmark. [Catalog](config/benchmark_catalog_v2.csv)

| Coverage | November 29 | December 1 |
| --- | ---: | ---: |
| Indexed benchmarks, including LiveClin | 57 | 51 |
| Distinct indexed items | 78,437 | 75,597 |
| Distinct indexed items with at least one linked model score | 64,849 | 62,030 |
| Linked model × item × protocol scores | 1,281,668 | 1,234,215 |

Fifty indexed benchmarks have recorded leaderboards. LiveClin contributes the remaining collection. One IgakuQA item has third-party attribution and retains its item-level text restriction. In total, 75,596 indexed items display question text.

## HealthBench

The explorer and comparison display all 5,000 MIT-licensed HealthBench prompts. Hard and Consensus reuse the original prompt IDs. Conversation turns keep their order and speaker, and each view retains the ID resolver. Both readers omit rubrics and ideal completions. The rebuild reused existing condition labels and recorded scores. [HealthBench source](https://huggingface.co/datasets/openai/healthbench) · [ID resolver](scripts/resolve_healthbench_item.py)

## Comparison-only benchmarks

| Removed from the disease index | Index items removed | Display rights recorded in the catalog |
| --- | ---: | --- |
| MedBullets | 340 | The source and mirror lack a question-text license. |
| MedDialog · healthcaremagic | 1,000 | The originating website retains rights to the conversations. |
| MedDialog · icliniq | 1,000 | The originating website retains rights to the conversations. |
| Lay summaries · med_easi (MED-EASi) | 100 | The software license does not cover the third-party passages. |
| HQA | 200 | The evaluator license does not cover the underlying HealthQA passages. |
| HQA2 | 200 | The same underlying HealthQA terms apply. |

These six benchmarks account for 2,840 removed items, of which 2,819 had linked scores. Their 23 comparison leaderboards retain model scores, denominators and source links. The question panel reads “Question text not licensed for display.” EHRSQL, EHRFlowBench and EpiKG ClinicalBench remain excluded under the MIMIC rule.

The comparison still covers 323 leaderboards across 23 evaluation releases. The validators reconcile the index with the archive and check question visibility, saved grades and denominators in both comparison editions. [Comparison data guide](docs/demo/comparison-data.md)
