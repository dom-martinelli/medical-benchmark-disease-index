"""Reconcile every comparison entry, native item, grade and queued input offline."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from index_leaderboards import (
    ARCHIVE,
    CROSSWALK,
    DATA,
    NATIVE,
    PROMPT,
    PROMPT_VERSION,
    PUBLIC,
    QUEUE,
    WORKSPACE,
    read_catalog,
)
from build_answer_browser import public_text
from resolve_healthbench_item import index_item_id
from selection_flow import RULES, flow, selection_reasons
from import_condition_labels import SOURCE, normalize
from stages.code import _ccsr_with_headers, _load_ccsr, icd_chapter
from build_answer_browser import official_descriptions


def validate(archive):
    catalog, entries = read_catalog()
    boards = pd.read_csv(archive / "answer_backed_protocols.csv")
    pairs = set(boards[["source", "benchmark"]].itertuples(index=False, name=None))
    assert pairs == set(entries) and len(pairs) == 80 and boards.source.nunique() == 23
    assert boards.figure_id.is_unique and len(boards) == 323
    assert catalog.access.isin(["public", "login", "credentialed"]).all()
    assert catalog.image_dependent.isin(["yes", "no"]).all()
    assert catalog.license_url.str.startswith("https://").all()
    items = pd.read_parquet(PUBLIC).set_index("item_id", verify_integrity=True)
    cross = pd.read_parquet(CROSSWALK)
    assert not cross.duplicated(NATIVE).any() and set(cross.index_item_id) <= set(
        items.index
    )
    excluded = set(catalog.index[catalog.text_exclusion_reason.ne("")])
    assert {"MedBullets", "MedDialog · healthcaremagic", "MedDialog · icliniq",
            "Lay summaries · med_easi", "HQA", "HQA2",
            "EHRSQL", "EHRFlowBench", "EpiKG ClinicalBench"} <= excluded
    assert set(catalog.index[catalog.text_policy.isin(["withhold", "MIMIC exclusion"])]) <= excluded
    assert set(items.source).isdisjoint(excluded)
    assert set(cross.name).isdisjoint(excluded)
    queue = pd.read_parquet(QUEUE).set_index("item_id", verify_integrity=True)
    inputs = pd.read_parquet(WORKSPACE / "data/items.parquet").set_index(
        "item_id", verify_integrity=True
    )
    new = set(items.index[items.index.str.startswith("recorded-")])
    assert new == set(queue.index) and set(inputs.index) == set(
        queue.index[queue.queue_status.eq("ready")]
    )
    assert (
        queue.prompt_version.eq(PROMPT_VERSION).all()
        and inputs.question.str.strip().ne("").all()
    )
    raw = pd.read_parquet(DATA / "items.parquet").set_index(
        "item_id", verify_integrity=True
    )
    assert set(raw.index) == set(items.index)
    assert raw.loc[inputs.index, "question"].equals(inputs.question)
    assert items.loc[raw.index, "harmonization_provenance"].equals(
        raw.harmonization_provenance
    )
    required_fields = [
        "clinical_task",
        "care_setting",
        "user_role",
        "response_format",
        "evaluation_method",
        "reference_standard",
        "harmonization_provenance",
    ]
    assert (
        items[required_fields].notna().all().all()
        and items[required_fields].ne("").all().all()
    )
    assert items.loc[queue.index, "image_dependent"].equals(queue.image_dependent)
    old = set(items.index) - new
    assert len(old) == 20385
    coded = pd.read_parquet(DATA / "explorer_coded.parquet")
    assert set(coded.item_id) <= set(items.index)
    label_sources = coded[["item_id", "label_source"]].drop_duplicates().set_index("item_id", verify_integrity=True)
    assert set(label_sources.index[label_sources.label_source.eq("first_release")]) == old
    assert label_sources.label_source.str.fullmatch("first_release|" + SOURCE + "|copied_from:.+").all()
    direct = coded[coded.label_source.eq(SOURCE)]
    book = official_descriptions(DATA)
    ccsr = _ccsr_with_headers(_load_ccsr(DATA / "reference/DXCCSR-v2026-1.zip"))
    for row in direct.drop_duplicates(["code", "icd10cm_description", "icd_chapter", "ccsr_category", "ccsr_description"]).itertuples():
        assert row.code in book or row.code == ""
        assert row.icd10cm_description == book.get(row.code, "")
        assert row.icd_chapter == (icd_chapter(row.code) if row.code else "")
        assert (row.ccsr_category, row.ccsr_description) == ccsr.get(row.code.replace(".", ""), ("", ""))
    copies = coded[coded.label_source.str.startswith("copied_from:")].copy()
    copies["donor"] = copies.label_source.str.removeprefix("copied_from:")
    stems = items.question.map(normalize)
    assert copies.item_id.map(stems).equals(copies.donor.map(stems))
    labels = coded.drop(columns=["source", "label_source"]).set_index("item_id")
    donors = copies[["item_id", "donor"]].drop_duplicates()
    expected = donors.merge(labels, left_on="donor", right_index=True)
    pd.testing.assert_frame_equal(copies[expected.columns].reset_index(drop=True), expected.reset_index(drop=True))
    assert not set(stems[~stems.index.isin(label_sources.index)]) & set(stems[label_sources.index].replace("", None).dropna())
    rules = pd.read_csv(RULES)
    reasons = selection_reasons(items, rules)
    assert reasons.equals(items.selection_reason)
    selected = items[reasons.eq("")]
    saved = pd.read_csv(DATA.parent / "docs/selection_flow_counts.csv", keep_default_na=False)
    assert saved.to_csv(index=False) == flow(items, reasons).to_csv(index=False)
    hidden = items[~items.question_redistribution_allowed]
    health = items[items.source.eq("HealthBench")]
    assert len(health) == 5000 and health.question_redistribution_allowed.all()
    assert health[["expected_answer", "expected_answer_key"]].eq("").all().all()
    assert health[["answer_options", "wrong_option_map"]].eq("{}").all().all()
    bank = pd.read_parquet(archive / "data/healthbench/items.parquet", columns=["item_id", "question"])
    for record in bank.itertuples(index=False):
        turns = [t for t in json.loads(record.question) if t["content"].strip()]
        if len(turns) == 1 and turns[0]["role"] == "user":
            prompt = turns[0]["content"]
        else:
            prompt = "\n\n".join(f"[{t['role'].upper()}] {t['content']}" for t in turns)
        assert health.at[index_item_id(record.item_id), "question"] == public_text(prompt.strip()), record.item_id
    assert (
        hidden[["question", "expected_answer", "expected_answer_key"]]
        .eq("")
        .all()
        .all()
    )
    assert hidden[["answer_options", "wrong_option_map"]].eq("{}").all().all()
    assert (
        items.loc[items.question_redistribution_allowed, "question"]
        .str.strip()
        .ne("")
        .all()
    )
    groups = items.benchmark_memberships.map(json.loads).explode()
    assert set(groups) == (set(catalog.index) - excluded) | {"LiveClin"}
    memberships = selected.benchmark_memberships.map(json.loads).explode()
    free_text_sources = set(rules.loc[rules.reason.eq("not_closed_ended"), "benchmark"])
    assert set(items.loc[reasons.eq("not_closed_ended"), "source"]) == free_text_sources
    assert free_text_sources.isdisjoint(memberships)
    assert {"AfriMed-QA (MCQ)", "MedCalc-Bench", "MEDEC", "PubMedQA", "MTBBench MSK"} <= set(memberships)
    labeled = selected.index.isin(label_sources.index)
    assert selected.label_status.eq("labeled").equals(pd.Series(labeled, index=selected.index))
    for name, spec in catalog.iterrows():
        native = cross[cross.name.eq(name)]
        assert (
            native.index_item_id.nunique() == int(spec.item_count) or name in excluded
        )
        ids = memberships.index[memberships.eq(name)]
        assert len(ids) == int(spec.indexed_item_count)
        assert selected.loc[ids].evaluation_availability.eq("item_level_results").sum() == int(spec.scored_items)
        assert set(reasons[items.source.eq(name)]) - {""} <= set(spec.exclusion_reason.split(", "))
        assert len(set(native.index_item_id) & new) == int(spec.new_items)
    evidence = pd.read_parquet(DATA / "explorer_evaluations.parquet")
    assert not evidence.duplicated(["run_id", "item_id", "metric_name"]).any()
    expected_scored = set(
        items.index[items.evaluation_availability.eq("item_level_results")]
    )
    assert set(evidence.item_id) == expected_scored
    n_attempts = n_grades = n_native = 0
    excluded_native_counts = {name: 0 for name in excluded}
    for source, defs in boards.groupby("source", sort=True):
        df = pd.read_parquet(
            archive / "data" / source / "responses.parquet",
            columns=["benchmark", "protocol", "item_id", "model", "score"],
        )
        df = df.merge(
            defs[["benchmark", "protocol", "figure_id"]],
            on=["benchmark", "protocol"],
            validate="many_to_one",
        )
        df["name"] = [entries[source, b] for b in df.benchmark]
        skipped = df[df.name.isin(excluded)]
        for name, g in skipped.groupby("name"):
            excluded_native_counts[name] += len(g[["benchmark", "item_id"]].drop_duplicates())
        df = df[~df.name.isin(excluded)]
        links = cross[cross.source.eq(source)]
        assert set(
            df[["benchmark", "item_id"]].itertuples(index=False, name=None)
        ) == set(links[["benchmark", "item_id"]].itertuples(index=False, name=None))
        df = df.merge(
            links[["benchmark", "item_id", "index_item_id"]],
            on=["benchmark", "item_id"],
            validate="many_to_one",
        )
        # Independent aggregation and equality of keys, non-null denominators and means,
        # including all models outside the comparison's top-ten display.
        keys = ["figure_id", "item_id", "model"]
        gold = (
            df.dropna(subset=["score"])
            .groupby(keys)
            .agg(
                mean=("score", "mean"),
                n=("score", "count"),
                iid=("index_item_id", "first"),
            )
            .sort_index()
        )
        actual = evidence[evidence.release_id.eq(source)].rename(
            columns={"item_id": "iid", "native_item_id": "item_id", "model_id": "model"}
        )
        actual = actual.set_index(keys, verify_integrity=True).sort_index()
        if len(gold):
            assert gold.index.equals(actual.index) and np.array_equal(
                gold.n, actual.n_scored_attempts
            ), source
            assert np.array_equal(gold.iid, actual.iid), source
            np.testing.assert_allclose(gold["mean"], actual.score, rtol=0, atol=1e-12)
        else:
            assert actual.empty
        assert len(df.dropna(subset=["score"])) == links.scored_attempts.sum()
        n_attempts += len(df)
        n_grades += int(df.score.notna().sum())
        n_native += len(links)
    assert n_grades == evidence.n_scored_attempts.sum()
    assert all(n == int(catalog.at[name, "item_count"]) for name, n in excluded_native_counts.items())
    print(
        f"{len(pairs)} archive entries; {len(catalog)} sources including LiveClin; {len(excluded)} excluded by access or display terms."
    )
    print(
        f"{n_native:,} eligible native IDs; {n_attempts:,} attempts; {n_grades:,} scored attempts; {len(evidence):,} linked results."
    )
    print(
        f"{len(selected):,} indexed from {selected.source.nunique()} sources; {len(set(selected.index) & expected_scored):,} scored index items."
    )
    print(f"{labeled.sum():,} questions with labels; {(~labeled).sum():,} questions uncoded.")
    print(
        f"Question text displayed on {items.question_redistribution_allowed.sum():,} candidate items."
    )
    print(
        f"Prompt version {PROMPT_VERSION}  SHA-256 {hashlib.sha256(PROMPT.read_bytes()).hexdigest()}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    validate(parser.parse_args().archive)
