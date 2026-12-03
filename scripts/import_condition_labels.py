"""Import completed question annotations and transfer labels across exact matching stems."""
import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from stages.code import _ccsr_with_headers, _load_ccsr, icd_chapter
from stages.common import write_parquet_atomic

DATA = ROOT / "data"
SOURCE = "codebook_lookup_2026_12"
ROLES = {"tested", "context", "ruled_out", "wrong_option"}


def normalize(text):
    return re.sub(r"\W+", " ", text.lower()).strip()


def merge(directories, codebook):
    descriptions = pd.read_csv(codebook, sep="\t", dtype=str).set_index("code", verify_integrity=True).description
    groups = _ccsr_with_headers(_load_ccsr(DATA / "reference/DXCCSR-v2026-1.zip"))
    path = DATA / "explorer_coded.parquet"
    coded = pd.read_parquet(path)
    if "label_source" not in coded:
        coded["label_source"] = "first_release"
    items = pd.read_parquet(DATA / "explorer_items.parquet").set_index("item_id", verify_integrity=True)
    indexed = set(coded.item_id)
    seen, unknown, rows = {}, set(), []
    files = 0
    for directory in directories:
        batches = sorted(directory.glob("batch_*/labels.jsonl"))
        if not batches:
            raise ValueError(f"No label files in {directory}")
        for batch in batches:
            files += 1
            with batch.open() as stream:
                for line in stream:
                    record = json.loads(line)
                    iid = record["item_id"]
                    if iid in seen and record != seen[iid]:
                        raise ValueError(f"Conflicting input records for {iid}")
                    repeated = iid in seen
                    seen[iid] = record
                    conditions = record["conditions"]
                    category = record["no_condition_category"] or ""
                    if not conditions and not category:
                        raise ValueError(f"Missing annotation for {iid}")
                    for condition in conditions or [{}]:
                        code = condition.get("icd10cm_code")
                        code = code if code in descriptions else ""
                        if condition and condition["role"] not in ROLES:
                            raise ValueError(f"Unknown role for {iid}")
                        if iid not in items.index:
                            unknown.add(iid)
                            continue
                        if iid in indexed or repeated:
                            continue
                        group, group_desc = groups.get(code.replace(".", ""), ("", ""))
                        rows.append(dict(item_id=iid, source=items.at[iid, "source"],
                            condition_name=condition.get("condition_name", ""), role=condition.get("role", ""),
                            supporting_quote=condition.get("supporting_quote", ""), confidence=condition.get("confidence", ""),
                            no_condition_category=category, code=code, icd10cm_description=descriptions.get(code, ""),
                            ccsr_category=group, ccsr_description=group_desc, icd_chapter=icd_chapter(code) if code else "",
                            code_system="ICD-10-CM" if code else "", code_provenance="ICD-10-CM April 1, 2026 code set",
                            label_provenance="Question text", label_scope="question or answer option",
                            source_stage="", label_source=SOURCE))
    if rows:
        coded = pd.concat([coded, pd.DataFrame(rows)], ignore_index=True)
    # Prefer original annotations, then direct imports, with a stable tie break on item ID.
    stems = items.question.map(normalize)
    direct = coded.loc[~coded.label_source.str.startswith("copied_from:") & coded.no_condition_category.ne("label_failed"),
                       ["item_id", "label_source"]].drop_duplicates()
    direct["stem"] = direct.item_id.map(stems)
    direct["priority"] = direct.label_source.ne("first_release")
    donors = direct[direct.stem.ne("")].sort_values(["priority", "item_id"]).drop_duplicates("stem").set_index("stem").item_id
    targets = stems[~items.index.isin(coded.item_id)].map(donors).dropna().rename("donor").reset_index()
    if not targets.empty:
        copied = targets.merge(coded.rename(columns={"item_id": "donor"}), on="donor", validate="many_to_many")
        copied["source"] = copied.item_id.map(items.source)
        copied["label_source"] = "copied_from:" + copied.pop("donor")
        coded = pd.concat([coded, copied], ignore_index=True)
    write_parquet_atomic(coded, path)
    print(f"{files} files, {len(seen):,} distinct supplied IDs, {len(unknown)} outside the candidate bank.")
    print(f"Imported {len(rows):,} rows. Copied annotations to {len(targets):,} questions.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codebook", type=Path, required=True)
    parser.add_argument("directories", nargs="+", type=Path)
    args = parser.parse_args()
    merge(args.directories, args.codebook)
