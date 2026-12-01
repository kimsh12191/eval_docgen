"""Match visible labels before comparing values, retaining repeated fields in reading order."""
import re
from collections import defaultdict

from fidelity import key
from fidelity_v5 import prepare
from fidelity_v8 import score as score_v8


def label_base(label):
    if not re.search(r"[가-힣]", label):
        return key(label)
    # Remove a trailing English gloss only. Keep Korean qualifiers and distinct roles.
    return key(re.sub(r"\s*\([A-Za-z][A-Za-z0-9\s./,&'’:-]*\)\s*$", "", label))


def score(reference, candidate, form=""):
    documents = [prepare(doc, form) for doc in (reference, candidate)]
    ambiguous = set()
    glosses = defaultdict(set)
    for doc in documents:
        spellings = defaultdict(set)
        for field in doc["fields"]:
            label = field["label"]
            base = label_base(label)
            spelling = key(label)
            spellings[base].add(spelling)
            if base != spelling:
                glosses[base].add(spelling)
        ambiguous.update(base for base, labels in spellings.items() if len(labels) > 1)
    ambiguous.update(base for base, labels in glosses.items() if len(labels) > 1)
    for doc in documents:
        for field in doc["fields"]:
            base = label_base(field["label"])
            if base and base not in ambiguous:
                field["label"] = base
    result = score_v8(*documents, pool_repeated=False)
    result["missing"] = [reference["fields"][d["ref"]]["label"] for d in result["details"]
                         if d["candidate"] is None]
    return result
