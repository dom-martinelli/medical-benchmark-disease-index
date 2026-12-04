"""Apply the disease-index protocol to the full, display-permitted candidate bank."""
import re
from pathlib import Path

import langid
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "config/selection_rules.csv"
STEPS = {
    "preprint_only": "A. source paper is a preprint only",
    "source_paper_unverified": "B. source paper not yet verified by hand",
    "not_english": "C. question is not in English",
    "not_closed_ended": "D. item has a free-text answer graded by a model, a rubric or an overlap metric",
    "not_patient_question": "E. item is not a question about a patient or clinical knowledge",
    "needs_image": "F. question needs an image to answer",
}


def lang(text):
    t = re.sub(r"\s+", " ", str(text))[:400]
    return langid.classify(t)[0] if t.strip() else "empty"


def selection_reasons(items, rules):
    """First failing rule per question. Only mixed-language sources require langid."""
    reasons = pd.Series("", index=items.index)
    if set(rules.reason) - STEPS.keys():
        raise ValueError("Unknown selection reason")
    for reason in STEPS:
        for rule in rules[rules.reason.eq(reason)].itertuples():
            scope = reasons.eq("")
            if rule.benchmark != "*":
                scope &= items.source.eq(rule.benchmark)
            if rule.applies_to == "non_english_text":
                texts = items.loc[scope, "question"]
                languages = {q: lang(q) for q in texts.unique()}
                scope.loc[scope] = texts.map(languages).ne("en")
            elif rule.applies_to == "image_dependent":
                scope &= items.image_dependent.eq(True)
            elif rule.applies_to != "all":
                raise ValueError(f"Unknown rule scope {rule.applies_to}")
            reasons.loc[scope] = reason
    return reasons


def breakdown(sources):
    return "; ".join(f"{source} {n}" for source, n in sources.value_counts().items())


def flow(items, reasons):
    rows = [("start: indexed questions", len(items), items.source.nunique(), "")]
    for reason, title in STEPS.items():
        removed = items.loc[reasons.eq(reason), "source"]
        rows.append((title, -len(removed), None, breakdown(removed)))
    kept = items.loc[reasons.eq(""), "source"]
    rows.append(("included", len(kept), kept.nunique(), breakdown(kept)))
    return pd.DataFrame(rows, columns=["step", "questions", "sources", "detail"])


if __name__ == "__main__":
    candidates = pd.read_parquet(ROOT / "data/explorer_items.parquet",
                                 columns=["source", "question", "image_dependent"])
    counts = flow(candidates, selection_reasons(candidates, pd.read_csv(RULES)))
    counts.to_csv(ROOT / "docs/selection_flow_counts.csv", index=False)
    print(counts[["step", "questions", "sources"]].to_string(index=False))
