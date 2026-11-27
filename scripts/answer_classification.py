"""Prepare unclassified leaderboard questions for the existing local condition-label and ICD stages."""
import argparse
import hashlib
import json
import shutil
from collections import defaultdict
from pathlib import Path

import pandas as pd

from validate_answer_browser import catalog, load

ROOT = Path(__file__).resolve().parents[1]
ROLES = {"tested", "context", "ruled_out", "wrong_option"}
ICD_VERSION = "FY2026 April 1, 2026 update"
CCSR_VERSION = "v2026.1"


def question_id(question, options, reference):
    # Preserve case, language and option order. Only collapse identical classifier inputs.
    content = json.dumps([question, options, reference], ensure_ascii=False, separators=(",", ":"))
    return "recorded-" + hashlib.sha256(content.encode()).hexdigest()


def write_frame(frame, path):
    temp = path.with_suffix(".tmp")
    frame.to_parquet(temp, index=False, compression="zstd")
    temp.replace(path)


def prepare(archive, workspace):
    folder = archive / "compare-data"
    index = catalog(folder)
    if index["edition"] != "local":
        raise ValueError("Use the full local archive to prepare classifier inputs.")
    workspace = workspace.expanduser().resolve()
    if workspace == ROOT or ROOT in workspace.parents:
        raise ValueError("Choose a separate directory outside the public repository for private question text.")
    data = workspace / "data"
    data.mkdir(parents=True, exist_ok=True)
    if (data / "items.parquet").exists() and not (data / "native_links.parquet").exists():
        raise ValueError("This workspace already has an unrelated question collection.")
    rows, links, seen = {}, [], set()
    for board in index["boards"]:
        detail = load(folder, board["packet"])
        for page_num, page in enumerate(detail["pages"]):
            start = page_num * detail["pageSize"]
            ids = board["items"][start:start + detail["pageSize"]]
            if all(q in seen for q in ids):
                continue
            for offset, (native_key, item) in enumerate(zip(ids, load(folder, page)["items"], strict=True)):
                if native_key in seen:
                    continue
                seen.add(native_key)
                index_id, existing_codes, _ = index["registry"].get(str(native_key), ["", [], ""])
                question, options, reference, _, _, image = item
                if index_id or existing_codes or image or not question:
                    continue
                item_id = question_id(question, options, reference)
                if item_id not in rows:
                    rows[item_id] = (item_id, board["source"], question, options or "[]", reference or "", "")
                native_id = detail["rows"][start + offset][0]
                links.append((board["source"], board["benchmark"], native_id, item_id))
    items = pd.DataFrame(rows.values(), columns=["item_id", "source", "question", "options", "answer_key", "explanation"])
    native = pd.DataFrame(links, columns=["source", "benchmark", "native_item_id", "item_id"])
    if native.duplicated(["source", "benchmark", "native_item_id"]).any():
        raise ValueError("A source question maps to multiple classifier inputs.")
    if (data / "checkpoints" / "labels.jsonl").exists():
        previous = set(pd.read_parquet(data / "items.parquet", columns=["item_id"]).item_id)
        if previous != set(items.item_id):
            raise ValueError("This classification run has checkpoints for a different queue. Choose a fresh directory.")
    write_frame(native, data / "native_links.parquet")
    write_frame(items, data / "items.parquet")
    ref = data / "reference"
    ref.mkdir(exist_ok=True)
    for name in ("icd10cm-April-1-2026.zip", "icd10cm-April-1-2026-tables-index.zip", "DXCCSR-v2026-1.zip",
                 "icd_description_embeddings.npy", "icd_description_embeddings.sha256"):
        source = ROOT / "data" / "reference" / name
        if source.exists() and not (ref / name).exists():
            shutil.copy2(source, ref / name)
    print(f"{len(items):,} distinct classifier inputs for {len(native):,} native question IDs, prepared in {workspace}")


def read_coded_workspace(workspace, descriptions):
    data = workspace.expanduser() / "data"
    links = pd.read_parquet(data / "native_links.parquet")
    if links.duplicated(["source", "benchmark", "native_item_id"]).any():
        raise ValueError("Duplicate native question in classifier links.")
    coded = pd.read_parquet(data / "coded.parquet")
    input_ids = set(links.item_id)
    if not set(coded.item_id).issubset(input_ids):
        raise ValueError("Classifier and native-link files refer to different questions.")
    tags = defaultdict(set)
    for r in coded.itertuples():
        if r.code == "unmatched" or r.role not in ROLES or not r.condition_name:
            continue
        if r.code not in descriptions or (r.icd_version, r.ccsr_version) != (ICD_VERSION, CCSR_VERSION):
            raise ValueError(f"Unrecognized classifier code or reference version for {r.item_id}")
        provenance = f"AI condition label ({r.model_name}, prompt {r.prompt_version}); {r.match_method} ICD-10-CM lookup, {r.icd_version}"
        tags[r.item_id].add((r.code, descriptions[r.code], r.role, r.icd_chapter, r.ccsr_description, provenance))
    return {
        (r.source, r.benchmark, r.native_item_id): (r.item_id, sorted(tags[r.item_id]))
        for r in links.itertuples() if r.item_id in tags
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--workspace", required=True, type=Path)
    args = parser.parse_args()
    prepare(args.archive, args.workspace)
