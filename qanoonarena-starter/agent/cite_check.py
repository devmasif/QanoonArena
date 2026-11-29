"""Runtime citation monitor (Step 4, item 2) - Group G22 policy: REPAIR, then DROP.

The agent calls check() in the cite_check node, after generation and before memory_write.
`allowed_ids` holds every document id the bot saw this turn (retrieved + memory).

Policy, in order:
1. Normalise sloppy ids the model writes ("PPC 378", "ppc-378", "Section 378 PPC",
   "PPC-378#2") to the corpus id, if that id was actually seen this turn.
2. Recover: an id the answer text cites in [brackets] but left out of "citations" is
   added, only if it was seen this turn.
3. Drop: every citation that does not exist in the corpus, or was not in the documents
   the bot saw this turn, is removed from the answer and reported as ungrounded.
4. We do NOT block the answer or force an abstention: the answer text is unchanged, so a
   correct answer with one bad citation keeps its correct part. An answer that ends up
   with no citations is flagged "uncited" for error analysis.

Every decision is written to the cite_check span of the trace (the flags dict).
"""
from __future__ import annotations

import dataclasses
import re

_BRACKET_ID = re.compile(r"\[([A-Za-z0-9][A-Za-z0-9\-_.@#/ ]*)\]")
_LOOSE = re.compile(r"^(?:sections?\s+|s\.\s*)?(\d+[A-Za-z]?)\s*(?:of\s+(?:the\s+)?)?([A-Za-z]+)$|^([A-Za-z]+)[\s\-_.]*(?:sections?\s*|s\.\s*)?(\d+[A-Za-z]?)$", re.I)


def _normalise(cid: str, allowed: set[str], allowed_base: set[str]) -> str:
    """Map a messy citation to an allowed corpus id when the mapping is unambiguous."""
    c = cid.strip().strip("[]").split("#")[0].strip()
    if c in allowed or c.split("@")[0] in allowed_base:
        return c
    up = c.upper()
    if up in allowed or up.split("@")[0] in allowed_base:
        return up
    m = _LOOSE.match(c)
    if m:
        num, act = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3))
        guess = f"{act.upper()}-{num.upper()}"
        if guess in allowed or guess in allowed_base:
            return guess
    return c


def check(answer, allowed_ids: set[str], corpus) -> tuple[object, dict]:
    allowed_base = {a.split("@")[0] for a in allowed_ids}

    def grounded(c: str) -> bool:
        return corpus.exists(c) and (c in allowed_ids or c.split("@")[0] in allowed_base)

    original = list(answer.citations)
    normalised, renamed = [], []
    for c in original:
        n = _normalise(c, allowed_ids, allowed_base)
        if n != c:
            renamed.append({"from": c, "to": n})
        if n not in normalised:
            normalised.append(n)

    recovered = []
    for raw in _BRACKET_ID.findall(answer.answer or ""):
        n = _normalise(raw, allowed_ids, allowed_base)
        if n not in normalised and grounded(n):
            normalised.append(n)
            recovered.append(n)

    kept = [c for c in normalised if grounded(c)]
    ungrounded = [c for c in normalised if not grounded(c)]
    not_in_corpus = [c for c in ungrounded if not corpus.exists(c)]

    if ungrounded:
        action = "dropped"
    elif renamed or recovered:
        action = "repaired"
    else:
        action = "none"
    new_answer = dataclasses.replace(answer, citations=kept) if kept != original else answer

    flags = {
        "policy": "repair+drop",
        "action": action,
        "ungrounded": ungrounded,
        "n_ungrounded": len(ungrounded),
        "not_in_corpus": not_in_corpus,
        "renamed": renamed,
        "recovered_from_text": recovered,
        "citations_before": original,
        "citations_after": kept,
        "uncited": (not kept) and not answer.abstain,
    }
    return new_answer, flags
