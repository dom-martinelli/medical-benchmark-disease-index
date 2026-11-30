"""Estimate one labeling pass from a local tokenizer and prior outputs, without inference."""

import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd
from tokenizers import Tokenizer

from index_leaderboards import DATA, PROMPT, PROMPT_VERSION, WORKSPACE
from stages.common import json_for_prompt


def token_lengths(tokenizer, strings):
    batch = []
    for value in strings:
        batch.append(value)
        if len(batch) == 128:
            yield from (
                len(row.ids)
                for row in tokenizer.encode_batch(batch, add_special_tokens=False)
            )
            batch = []
    yield from (
        len(row.ids) for row in tokenizer.encode_batch(batch, add_special_tokens=False)
    )


def previous_outputs(labels):
    selected = labels[
        labels.prompt_version.eq(PROMPT_VERSION)
        & labels.model_name.str.contains("qwen2.5:7b", regex=False)
        & labels.no_condition_category.ne("label_failed")
    ]
    for _, group in selected.groupby("item_id"):
        conditions = [
            dict(
                condition_name=r.condition_name,
                role=r.role,
                supporting_quote=r.supporting_quote,
                confidence=r.confidence,
            )
            for r in group.itertuples()
            if r.condition_name
        ]
        yield json.dumps(
            dict(
                conditions=conditions,
                no_condition_category=group.iloc[0].no_condition_category or None,
            ),
            ensure_ascii=False,
        )


def estimate(tokenizer_path, prior_labels):
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    template = PROMPT.read_text()
    items = pd.read_parquet(WORKSPACE / "data/items.parquet")
    prompts = (
        template.replace("{{ITEM_JSON}}", json_for_prompt(item._asdict()))
        for item in items.itertuples(index=False)
    )
    inputs = list(token_lengths(tokenizer, prompts))
    output_sample = list(
        token_lengths(tokenizer, previous_outputs(pd.read_parquet(prior_labels)))
    )
    if not inputs or not output_sample:
        raise ValueError(
            "The estimate needs both queued inputs and prior successful labels"
        )
    output = len(inputs) * sum(output_sample) / len(output_sample)
    return dict(
        items=len(inputs),
        prompt_version=PROMPT_VERSION,
        prompt_sha256=hashlib.sha256(PROMPT.read_bytes()).hexdigest(),
        tokenizer_sha256=hashlib.sha256(tokenizer_path.read_bytes()).hexdigest(),
        input_tokens=sum(inputs),
        max_input_tokens=max(inputs),
        prompts_over_8192_tokens=sum(n > 8192 for n in inputs),
        previous_outputs=len(output_sample),
        projected_output_tokens=round(output),
        gemini_standard_usd_at_010_input_040_output_per_million=round(
            (sum(inputs) * 0.10 + output * 0.40) / 1_000_000, 2
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--tokenizer",
        required=True,
        type=Path,
        help="Local Qwen2.5-7B-Instruct tokenizer.json",
    )
    parser.add_argument("--prior-labels", default=DATA / "labels.parquet", type=Path)
    args = parser.parse_args()
    print(json.dumps(estimate(args.tokenizer, args.prior_labels), indent=2))
