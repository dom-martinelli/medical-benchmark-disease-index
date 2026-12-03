"""Build the disease-index item and identity tables from recorded leaderboard questions.

Usage and counting conventions are in CHANGES_index_v2.md. This module only
reads recorded data. The private label workspace uses the Stage 2 input schema.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

from build_answer_browser import korean_questions, public_text, unpack

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from stages.common import prompt_version, write_parquet_atomic  # noqa: E402

DATA = ROOT / "data"
CATALOG = ROOT / "config/benchmark_catalog_v2.csv"
CROSSWALK = DATA / "benchmark_crosswalk_v2.parquet"
QUEUE = DATA / "condition_queue_v2.parquet"
PROMPT = ROOT / "prompts/label_conditions.md"
ARCHIVE = ROOT.parent / "output/recorded-medical-benchmarks"
NATIVE = ["source", "benchmark", "item_id"]
PUBLIC = DATA / "explorer_items.parquet"
WORKSPACE = DATA / "label_queue_v2"


def read_catalog():
    catalog = pd.read_csv(CATALOG, dtype=str, keep_default_na=False).set_index(
        "benchmark", verify_integrity=True
    )
    if "text_exclusion_reason" not in catalog:
        catalog["text_exclusion_reason"] = catalog.exclusion_reason
    entries = {}
    for name, row in catalog.iterrows():
        if not row.text_exclusion_reason and row.text_policy not in {"show", "prompt only", "Japanese exam text"}:
            raise ValueError(f"{name} needs permission to display question text or an exclusion reason")
        for release, benches in json.loads(row.archive_entries).items():
            for bench in benches:
                if (release, bench) in entries:
                    raise ValueError(f"Duplicate archive entry {release}/{bench}")
                entries[release, bench] = name
    return catalog, entries


def text_value(value):
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def norm(value):
    return " ".join(unicodedata.normalize("NFKC", text_value(value)).casefold().split())


def json_text(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def fields(row):
    """HELM stores expected free-text completions in its 'options' list too."""
    options = unpack(row.options)
    ref = unpack(row.reference)
    if isinstance(ref, list) and len(ref) == 1:
        ref = ref[0]
    choices = {}
    if isinstance(options, dict):
        choices = {str(k): str(v) for k, v in options.items() if v is not None}
    elif isinstance(options, list) and len(options) > 1 and len(options) <= 26:
        choices = {chr(65 + i): str(v) for i, v in enumerate(options) if v is not None}
    # Some HELM references are literal answer text, even when that text is A/B.
    by_letter = {k.casefold(): k for k in choices}

    def resolve(value):
        text = text_value(value)
        if row.source == "medhelm" and text in choices.values():
            return text
        return choices.get(by_letter.get(text.casefold()), text)

    if isinstance(ref, list):
        answer = json_text([resolve(v) for v in ref])
        key = ""
    else:
        answer = resolve(ref)
        matching = [k for k, v in choices.items() if norm(v) == norm(answer)]
        key = matching[0] if len(matching) == 1 else ""
    return choices, key, answer


def tjh_prompts(bank, logs):
    """Only open Tongji mortality records. Validate the native ID and observed outcome."""
    cache = DATA / "reference/medagentboard-tjh-22299495.parquet"
    if logs:
        records = {}
        with zipfile.ZipFile(logs) as archive:
            for path in sorted(archive.namelist()):
                if not path.startswith(
                    "MedAgentBoard/logs/ehr/tjh/mortality/"
                ) or not path.endswith("-result.json"):
                    continue
                # Some released files have invalid JSON after the model answer.
                prefix = archive.read(path).split(b'"case_history"', 1)[0].rstrip()
                obj = json.loads(
                    prefix.rstrip(b",") + b"}" if prefix.endswith(b",") else prefix
                )
                key = str(obj["qid"])
                info = (obj["question"], float(obj["ground_truth"]))
                if key in records and records[key] != info:
                    raise ValueError(f"Conflicting TJH patient prompt or outcome {key}")
                records[key] = info
        recovered = pd.DataFrame(
            [(k, *v) for k, v in records.items()],
            columns=["item_id", "question", "outcome"],
        )
        cache.parent.mkdir(parents=True, exist_ok=True)
        write_parquet_atomic(recovered, cache)
    if not cache.exists() and CROSSWALK.exists():
        native = pd.read_parquet(CROSSWALK)
        native = native.loc[
            native.source.eq("medagentboard") & native.benchmark.eq("TJH mortality"),
            ["item_id", "index_item_id"],
        ]
        published = pd.read_parquet(
            PUBLIC, columns=["item_id", "question", "expected_answer"]
        ).rename(columns={"item_id": "index_item_id"})
        restored = native.merge(published, on="index_item_id", validate="one_to_one")
        if (
            len(restored) == bank.benchmark.eq("TJH mortality").sum()
            and restored.question.str.strip().ne("").all()
        ):
            restored["outcome"] = restored.expected_answer.astype(float)
            write_parquet_atomic(restored[["item_id", "question", "outcome"]], cache)
    if not cache.exists():
        raise FileNotFoundError(
            "Pass --tjh-logs with the MedAgentBoard_full_log.zip from Zenodo record 22299495."
        )
    recovered = pd.read_parquet(cache).set_index("item_id", verify_integrity=True)
    target = bank.benchmark.eq("TJH mortality")
    rows = bank.loc[target]
    matched = recovered.loc[rows.item_id]
    if not (
        matched.outcome.to_numpy() == rows.reference.astype(float).to_numpy()
    ).all():
        raise ValueError("TJH outcomes do not reconcile")
    bank.loc[target, "question"] = matched.question.to_numpy()
    return bank


def read_archive(archive, catalog, entries, logs):
    boards = pd.read_csv(archive / "answer_backed_protocols.csv")
    if set(boards[["source", "benchmark"]].itertuples(index=False, name=None)) != set(
        entries
    ):
        raise ValueError("The comparison entries differ from the reviewed v2 catalog.")
    frames = []
    for release, group in boards.groupby("source", sort=True):
        folder = archive / "data" / release
        protocols = group[["benchmark", "protocol"]].drop_duplicates()
        responses = pd.read_parquet(
            folder / "responses.parquet",
            columns=["benchmark", "protocol", "item_id", "score"],
        )
        observed = responses.merge(protocols, validate="many_to_one")
        native = (
            observed.groupby(["benchmark", "item_id"], as_index=False)
            .score.count()
            .rename(columns={"score": "scored_attempts"})
        )
        bank = pd.read_parquet(folder / "items.parquet")
        if release == "kormedmcqa":
            bank = korean_questions(bank, folder)
        elif release == "medagentboard":
            bank = tjh_prompts(bank, logs)
        joined = native.merge(
            bank,
            on=["benchmark", "item_id"],
            how="left",
            validate="one_to_one",
            indicator=True,
        )
        if not joined._merge.eq("both").all():
            raise ValueError(f"Absent native question in {release}")
        joined["name"] = [entries[release, b] for b in joined.benchmark]
        frames.append(joined.drop(columns="_merge"))
    bank = (
        pd.concat(frames, ignore_index=True).sort_values(NATIVE).reset_index(drop=True)
    )
    return boards, bank


def identity_family(name):
    return "MMLU" if name.startswith("MMLU ") else name


def signature(name, question, choices, answer):
    # For PubMedQA, match question-only and contextual wrappers to the baseline
    # through its audited crosswalk. Never infer identity from the last line of
    # arbitrary clinical narratives or collapse cases that share a generic stem.
    return json_text(
        [
            identity_family(name),
            norm(question),
            sorted(norm(v) for v in choices.values()),
            norm(answer),
        ]
    )


def assign_ids(rows, old_links, base):
    strict = old_links[old_links.option_set.isin(["same", "rubric"])]
    native_links = {
        tuple(r[:3]): r[3]
        for r in strict[NATIVE + ["index_item_id"]].itertuples(index=False, name=None)
    }
    anchored = defaultdict(set)
    multiplicity = Counter()
    prepared = []
    for row in rows.itertuples(index=False):
        native = (row.source, row.benchmark, row.item_id)
        choices, key, answer = fields(row)
        # Cross-release matching needs a known reference, and cannot establish
        # identity for a visual question or a generic prompt about a specific case.
        mergeable = bool(
            row.question
            and answer
            and (choices or row.name == "AfriMed-QA (short answer)")
        )
        sig = (
            signature(row.name, row.question, choices, answer)
            if mergeable and not row.image
            else ""
        )
        if sig:
            multiplicity[native[:2], sig] += 1
            if native in native_links:
                anchored[sig].add(native_links[native])
        prepared.append((native, sig, choices, key, answer))
    # Include originals that were not linked by the archive's older normalizer.
    for r in base.itertuples(index=False):
        choices = unpack(r.options) or {}
        if not isinstance(choices, dict) or not choices or not r.answer_key:
            continue
        answer = choices.get(r.answer_key, r.answer_key)
        anchored[signature(r.source, r.question, choices, answer)].add(r.item_id)
    ambiguous = {sig for (_, sig), n in multiplicity.items() if n > 1}
    ids, rules = [], []
    for native, sig, *_ in prepared:
        if native in native_links:
            iid = native_links[native]
            rule = (
                "archive crosswalk: native rubric ID"
                if native[0] == "healthbench"
                else "archive crosswalk: identical options"
            )
        elif sig and sig not in ambiguous and len(anchored[sig]) == 1:
            iid = next(iter(anchored[sig]))
            rule = "unique normalized question, option texts and reference"
        else:
            if sig and sig not in ambiguous and not anchored[sig]:
                basis, rule = sig, "normalized question, option texts and reference"
            else:
                basis, rule = json_text(native), "release, benchmark and native ID"
            iid = "recorded-" + hashlib.sha256(basis.encode()).hexdigest()[:32]
        ids.append(iid)
        rules.append(rule)
    # Some MedAgentsBench runs put a recorded prompt under the wrong subtask.
    # Reconcile an ungraded copy only against a unique corrected input, with
    # identical option labels AND text. Keep its own native grade missing.
    corrected = defaultdict(set)
    questions = rows.question.tolist()

    def released_input(row_number):
        native, _, opts, _, _ = prepared[row_number]
        question = questions[row_number]
        return norm(question), tuple(sorted((k, norm(v)) for k, v in opts.items()))

    agents = [
        j
        for j, (native, *_) in enumerate(prepared)
        if native[0] == "medicalagentsbench"
    ]
    for j in agents:
        native, _, opts, _, answer = prepared[j]
        if opts and answer and not native[2].startswith("legacy/"):
            corrected[released_input(j)].add(ids[j])
    occupied = {
        (native[:2], ids[j])
        for j, (native, *_) in enumerate(prepared)
        if not native[2].startswith("legacy/")
    }
    for j in agents:
        native = prepared[j][0]
        if not native[2].startswith("legacy/"):
            continue
        targets = corrected.get(released_input(j), set())
        if len(targets) == 1:
            target = next(iter(targets))
            if (native[:2], target) not in occupied:
                ids[j], rules[j] = (
                    target,
                    "ungraded copy of unique corrected input with identical option labels/text",
                )
                occupied.add((native[:2], target))
    rows = rows.copy()
    rows["index_item_id"], rows["match_rule"] = ids, rules
    rows["choices"] = [x[2] for x in prepared]
    rows["answer_key"] = [x[3] for x in prepared]
    rows["answer"] = [x[4] for x in prepared]
    repeated = rows[
        rows.duplicated(["source", "benchmark", "index_item_id"], keep=False)
    ]
    if not repeated.match_rule.str.startswith("archive crosswalk").all():
        raise ValueError(
            "Ambiguous native aliases outside the verified archive crosswalk"
        )
    return rows


# Some released text protocols include questions that still direct the reader to a figure.
# Mark those for review even when the evaluation did not supply the original asset.
VISUAL_REFERENCE = re.compile(
    r"\b(?:shown|illustrated|presented|seen) (?:in|on) (?:the |this |the accompanying )?"
    r"(?:image|figure|photograph|picture|radiograph|diagram|micrograph|exhibit)\b"
    r"|\b(?:image|figure|photograph|picture|radiograph|diagram|micrograph|exhibit|x-ray|ECG|EKG) "
    r"(?:shown|below|above|provided)\b"
    r"|\b(?:see|refer to) (?:the |this |the accompanying )?(?:image|figure|photograph|diagram|exhibit)\b"
    r"|\b(?:imagen|figura|radiografía|fotografía) (?:adjunta|mostrada|que se muestra)\b"
    r"|<image[ >]",
    re.IGNORECASE,
)


def visual_input(row, catalog):
    evidence = catalog.at[row.name, "image_evidence"]
    if evidence == "native text_only tag":
        return not unpack(row.tags)["text_only"]
    return evidence in {"visual evaluation", "mixed modality without per-step tags"}


def write_private_items(base_raw, public, jobs):
    """Preserve original stems/explanations while extending Stage 1's local item table."""
    prior = base_raw.set_index("item_id", verify_integrity=True)
    lookup = jobs.set_index("item_id", verify_integrity=True)
    public = public.set_index("item_id", verify_integrity=True)
    if not set(prior.index) <= set(public.index):
        raise ValueError("Local items outside the current index require reconciliation")
    # Existing collection-only fields stay attached to the original IDs.
    fields = [
        "source",
        "question",
        "options",
        "answer_key",
        "explanation",
        "has_answer_key",
        "split",
        "retrieved_on",
        "dataset_id",
        "dataset_revision",
        "near_duplicate_item_ids",
        "max_cross_source_similarity",
        "prompt_text",
        "model_name",
        "model_settings",
    ]
    raw = prior.reindex(public.index, columns=fields)
    new_ids = lookup.index
    raw.loc[new_ids, ["question", "options", "answer_key", "explanation"]] = lookup[
        ["question", "options", "answer_key", "explanation"]
    ]
    live = public.index[public.source.eq("LiveClin") & ~public.index.isin(prior.index)]
    raw.loc[live, ["question", "options", "answer_key"]] = public.loc[
        live, ["question", "answer_options", "expected_answer_key"]
    ].to_numpy()
    raw.loc[live, "split"] = "2025_H1/test"
    raw.loc[new_ids, "split"] = "recorded evaluation"
    generated = new_ids.union(live)
    raw.loc[generated, "dataset_id"] = public.loc[generated, "source"]
    raw.loc[generated, "has_answer_key"] = (
        raw.loc[generated, "answer_key"].fillna("").ne("")
    )
    raw.loc[generated, "near_duplicate_item_ids"] = "[]"
    raw.loc[generated, "model_name"] = "none"
    raw.loc[generated, "model_settings"] = "{}"
    raw["has_answer_key"] = raw.has_answer_key.eq(True)
    for field in [
        "explanation",
        "answer_key",
        "dataset_revision",
        "prompt_text",
        "retrieved_on",
    ]:
        raw[field] = raw[field].fillna("")
    for field in public.columns:
        if field not in {
            "question",
            "expected_answer",
            "expected_answer_key",
            "answer_options",
            "wrong_option_map",
        }:
            raw[field] = public[field]
    write_parquet_atomic(raw.reset_index(), DATA / "items.parquet")


def build(archive, logs):
    catalog, entries = read_catalog()
    boards, observed = read_archive(archive, catalog, entries, logs)
    excluded = set(catalog.index[catalog.text_exclusion_reason.ne("")])
    rows = observed[~observed.name.isin(excluded)].copy()
    rows["image"] = [visual_input(r, catalog) for r in rows.itertuples(index=False)]
    old_links = pd.read_csv(
        archive / "index_crosswalk.csv", dtype=str, keep_default_na=False
    )
    base_raw = pd.read_parquet(DATA / "items.parquet")
    eligible_sources = (set(catalog.index) - excluded) | {"LiveClin"}
    base_raw = base_raw[~base_raw.item_id.str.startswith("recorded-") & base_raw.source.isin(eligible_sources)].copy()
    items = pd.read_parquet(PUBLIC)
    # Original ids and LiveClin survive repeat builds. New recorded ids are
    # regenerated only from their reviewed archive identities.
    base = (
        items[~items.item_id.str.startswith("recorded-") & items.source.isin(eligible_sources)]
        .copy()
        .set_index("item_id", verify_integrity=True)
    )
    prompt_only = set(catalog.index[catalog.text_policy.eq("prompt only")])
    prompt_ids = base.index[base.source.isin(prompt_only)]
    prompts = base_raw.set_index("item_id").loc[prompt_ids, "question"].map(public_text)
    if not prompts.fillna("").str.strip().ne("").all():
        raise ValueError("Missing source prompt for a prompt-only item")
    base.loc[prompt_ids, "question"] = prompts
    base.loc[prompt_ids, "question_redistribution_allowed"] = True
    rows = assign_ids(rows.reset_index(drop=True), old_links, base_raw)
    # Text protocols can repeat the same released text across runs even when that
    # text refers to an unavailable figure. Preserve that textual evaluation identity.
    rows["image"] |= rows.question.str.contains(VISUAL_REFERENCE, na=False)
    ordered = rows.assign(
        has_reference=rows.answer.ne(""), has_text=rows.question.notna()
    ).sort_values(
        ["has_text", "has_reference", *NATIVE],
        ascending=[False, False, True, True, True],
    )
    by_id = ordered.groupby("index_item_id", sort=True)
    method = boards.groupby(["source", "benchmark"]).metric.unique().to_dict()
    new, queue, all_jobs, memberships = [], [], [], {}
    base_evidence = {}
    for iid, group in by_id:
        row = group.iloc[0]
        if iid in base.index:
            actual = base.at[iid, "source"]
            memberships[iid] = sorted(set(group["name"]) | {actual})
            metrics = sorted(
                {m for r in group.itertuples() for m in method[r.source, r.benchmark]}
            )
            base_evidence[iid] = (row.item_source_url, " / ".join(metrics))
            continue
        # Prefer the release with a question and reference, then a stable native
        # locator. Different option orders can share the same keyed answer text.
        name = row["name"]
        visual = bool(group.image.any()) if len(group) > 1 else bool(row.image)
        spec = catalog.loc[name]
        methods = sorted(
            {m for r in group.itertuples() for m in method[r.source, r.benchmark]}
        )
        q = text_value(row.question)
        allowed = bool(q)
        if spec.text_policy == "Japanese exam text" and re.search(
            r"出典|転載|著作権|©", q
        ):
            allowed = False
        choices = json_text(row.choices)
        native = group[list(NATIVE)].itertuples(index=False, name=None)
        prov = "Catalog task and setting; recorded protocol metric. " + ", ".join(
            sorted({s + "/" + b for s, b, _ in native})
        )
        state = "ready" if q else "awaiting question"
        all_jobs.append(
            dict(
                item_id=iid,
                source=name,
                queue_status=state,
                image_dependent=visual,
                prompt_version=PROMPT_VERSION,
            )
        )
        if state == "ready":
            queue.append(
                dict(
                    item_id=iid,
                    source=name,
                    question=q,
                    options=choices,
                    answer_key=row.answer_key or row.answer,
                    explanation="",
                )
            )
        new.append(
            dict(
                item_id=iid,
                source=name,
                question=public_text(q) if allowed else "",
                question_redistribution_allowed=allowed,
                license=spec.license,
                license_url=spec.license_url,
                expected_answer_key=row.answer_key if allowed else "",
                expected_answer=public_text(row.answer) if allowed else "",
                answer_options=public_text(choices) if allowed else "{}",
                wrong_option_map="{}",
                clinical_task=spec.clinical_task,
                care_setting=spec.care_setting,
                user_role=spec.user_role,
                response_format=spec.response_format,
                evaluation_method=" / ".join(methods),
                reference_standard=spec.reference_standard,
                harmonization_provenance=prov,
                native_stage="",
                evaluation_availability=(
                    "reference_available" if row.answer else "no_item_reference"
                ),
                label_validated=False,
                source_url=row.item_source_url,
                label_status=state,
                image_dependent=visual,
            )
        )
        memberships[iid] = sorted(set(group["name"]))
    base["license_url"] = [
        (
            catalog.at[s, "license_url"]
            if s in catalog.index
            else "https://huggingface.co/api/datasets/AQ-MedAI/LiveClin"
        )
        for s in base.source
    ]
    base["license"] = [
        catalog.at[s, "license"] if s in catalog.index else lic
        for s, lic in zip(base.source, base.license)
    ]
    base["source_url"] = [
        base_evidence[i][0] if i in base_evidence else url
        for i, url in zip(base.index, base.license_url)
    ]
    base["evaluation_method"] = [
        base_evidence[i][1] if i in base_evidence else method
        for i, method in zip(base.index, base.evaluation_method)
    ]
    visual_ids = set(rows.loc[rows.image, "index_item_id"])
    visual_ids.update(
        base.index[base.question.str.contains(VISUAL_REFERENCE, na=False)]
    )
    visual_ids.update(
        base_raw.loc[
            base_raw.question.str.contains(VISUAL_REFERENCE, na=False), "item_id"
        ]
    )
    base["image_dependent"] = base.index.isin(visual_ids)
    base["label_status"] = "existing"
    # Corrections to metadata (e.g. MedQA's parent MIT license) apply to all old items.
    # Keep the v1 harmonization and labels for previously indexed records.
    all_items = pd.concat([base.reset_index(), pd.DataFrame(new)], ignore_index=True)
    all_items["benchmark_memberships"] = [
        json_text(memberships.get(i, [s]))
        for i, s in zip(all_items.item_id, all_items.source)
    ]
    hidden = ~all_items.question_redistribution_allowed
    all_items.loc[all_items.source.isin(prompt_only), [
        "expected_answer_key", "expected_answer", "answer_options", "wrong_option_map"
    ]] = ["", "", "{}", "{}"]
    all_items.loc[
        hidden,
        [
            "question",
            "expected_answer_key",
            "expected_answer",
            "answer_options",
            "wrong_option_map",
        ],
    ] = ["", "", "", "{}", "{}"]
    scored = set(rows.loc[rows.scored_attempts.gt(0), "index_item_id"])
    all_items.loc[all_items.item_id.isin(scored), "evaluation_availability"] = (
        "item_level_results"
    )
    # The text-only prompt receives the recorded stem and key for visual cases too.
    jobs = pd.DataFrame(all_jobs)
    if len(queue) != len(jobs):
        raise ValueError(
            "A new archive item lacks the text required by the condition prompt"
        )
    if set(jobs.item_id) != set(all_items.item_id) - set(base.index):
        raise ValueError("New-item queue does not reconcile")
    workspace_data = WORKSPACE / "data"
    workspace_data.mkdir(parents=True, exist_ok=True)
    if (workspace_data / "checkpoints/labels.jsonl").exists():
        old_queue = pd.read_parquet(workspace_data / "items.parquet")
        if not old_queue.equals(pd.DataFrame(queue)):
            raise ValueError(
                "The label workspace contains checkpoints for different inputs"
            )
    inputs = pd.DataFrame(queue)
    write_parquet_atomic(inputs, workspace_data / "items.parquet")
    write_private_items(base_raw, all_items, inputs)
    write_parquet_atomic(jobs, QUEUE)
    links = rows[
        NATIVE
        + ["name", "index_item_id", "match_rule", "item_source_url", "scored_attempts"]
    ].copy()
    links = links.merge(
        old_links[NATIVE + ["index_item_id", "option_set"]].rename(
            columns={
                "index_item_id": "v1_related_item_id",
                "option_set": "v1_option_set",
            }
        ),
        how="left",
        on=NATIVE,
        validate="one_to_one",
    )
    write_parquet_atomic(links, CROSSWALK)
    write_parquet_atomic(all_items, PUBLIC)
    coded_path = DATA / "explorer_coded.parquet"
    coded = pd.read_parquet(coded_path)
    write_parquet_atomic(coded[coded.item_id.isin(all_items.item_id)], coded_path)
    for name in catalog.index:
        if not json.loads(catalog.at[name, "archive_entries"]):
            continue
        relevant = rows[rows.name.eq(name)]
        member = set(relevant.index_item_id)
        if name not in excluded:
            catalog.at[name, "image_dependent"] = (
                "yes" if relevant.image.any() else "no"
            )
        previous = member.intersection(base.index)
        native = observed[observed.name.eq(name)]
        source_ids = set(base.index[base.source.eq(name)])
        count = len(member) if name not in excluded else len(native)
        refs = (
            relevant.loc[relevant.answer.ne(""), "index_item_id"].nunique()
            if name not in excluded
            else native.reference.notna().sum()
        )
        # Real-POCQi has physician preferences but no gold response, recorded
        # separately in its reference_standard and the evaluation table.
        catalog.loc[
            name,
            [
                "item_count",
                "indexed_item_count",
                "previously_indexed_items",
                "new_items",
                "scored_items",
                "reference_items",
                "answer_key_or_reference_available",
                "already_in_index",
            ],
        ] = [
            str(count),
            str(len(member | source_ids)),
            str(len(previous)),
            str(len(member - previous)),
            str(len(member & scored)),
            str(refs),
            "yes" if count and refs == count else "partial" if refs else "no",
            "yes" if previous or source_ids else "no",
        ]
    catalog.to_csv(CATALOG, lineterminator="\n")
    print(
        f"{len(base):,} baseline + {len(new):,} new = {len(all_items):,} items; {len(links):,} native links; {len(scored):,} scored items."
    )
    print(jobs.queue_status.value_counts().to_string())
    print(
        f"Condition labeling prompt version {PROMPT_VERSION}  SHA-256 {hashlib.sha256(PROMPT.read_bytes()).hexdigest()}"
    )


PROMPT_VERSION = prompt_version(PROMPT)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--archive", type=Path, default=ARCHIVE)
    ap.add_argument(
        "--tjh-logs",
        type=Path,
        help="MedAgentBoard Zenodo ZIP used to restore Tongji prompts on the first build",
    )
    args = ap.parse_args()
    build(args.archive, args.tjh_logs)
