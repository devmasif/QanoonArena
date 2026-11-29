"""M1: Summary memory (Group G22).

After every turn the bot rewrites a short rolling summary of the conversation, and the
next turn sees that summary instead of the raw turns.

The memory has two parts:

1. summary  - a short bullet summary of what the USER has told us, rewritten after every
              message by the same backbone model (see SUMMARY_PROMPT), always with any LoRA
              adapter switched OFF: the summariser is the base model in all four versions,
              so A0 and A1 runs differ only in the answering model. Corrections replace
              the old fact. If the model's output is unusable (empty, too long, JSON, or it
              drops a date/number/section from the new message) we fall back to a
              deterministic extractive update, so the summary never silently loses facts.
2. refs     - "pinned" legal references (statute sections the user named, and sections the
              bot cited from documents it actually retrieved). These are extracted by code,
              not by the LLM, and checked against the corpus, so they cannot be invented.
              They are what makes "has THIS section been amended?" work several turns later.

What is never written: retrieved document text, search results, the bot's answer text,
citations the citation checker flagged as ungrounded, and answers where the bot abstained.

Two settings can be changed for the Step 5 memory experiment (environment variables, so
nothing in harness/ changes; the values are recorded in every memory_read/write trace):
    QA_M1_MODE         "llm" (default) or "extractive" (no extra model call per turn)
    QA_M1_MAX_WORDS    word limit of the summary (default 120)
"""
from __future__ import annotations

import os
import re
from contextlib import nullcontext

from harness.common import Corpus

from .base import Memory, MemoryRead

# ------------------------------------------------------------------ settings
DEFAULT_MAX_WORDS = 120
MAX_USER_REFS = 6          # pinned sections named by the user
MAX_BOT_REFS = 3           # sections the bot cited (grounded only)

SUMMARY_PROMPT = """You keep the case notes for a legal assistant chatbot about Pakistani law.
Rewrite the CASE NOTES so they include the NEW USER MESSAGE. Follow these rules exactly:
1. Keep every fact the user stated that could matter legally: what happened, the offence or legal topic, dates, places, amounts, people and their relationship to the user, documents or evidence, sections and Acts the user named, and what the user wants to know.
2. If the new message corrects an earlier fact, REPLACE the old fact with the new one and add "(corrected)". Never keep both versions.
3. Never add anything the user did not say: no legal conclusions, no advice, no section numbers the user did not mention, no guesses.
4. Ignore small talk. Keep an instruction about answer style only as a short "Preference:" line.
5. The FIRST line must start with "Matter:" and state the user's legal issue in the user's own key words.
6. Write at most {max_words} words, as lines starting with "- ". Output only the notes."""

_CORRECTION = re.compile(
    r"\b(actually|sorry|correction|i meant|i mean|mistake|not\s+\w+\s+but|instead of|rather than|"
    r"wrong|i misspoke|let me correct|to correct)\b", re.I)
_DATE = re.compile(
    r"\b(\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?,?\s+\d{4}|"
    r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4}|"
    r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}-\d{2}-\d{2}|(?:19|20)\d{2})\b", re.I)
_SECTION_NUM = re.compile(r"\b(?:sections?|sec\.?|s\.)\s*(\d+[a-z]?(?:\s*(?:,|and|&|/)\s*\d+[a-z]?)*)", re.I)
_DOC_ID = re.compile(r"\b(PPC|CPC|CA|LA|SRA|TPA|AA)-(\d+[A-Z]?)\b|\b(SHC-\d+)\b")
_NEGATED_SEC = re.compile(r"\b(?:not|instead of|rather than)\s+(?:sections?|sec\.?|s\.)?\s*(\d+[a-z]?)", re.I)
# Words that mark a criminal matter: a bare "section 420" in such a message is a PPC section.
_CRIMINAL = re.compile(
    r"\b(fir|f\.i\.r|police|thana|offen[cs]es?|crimes?|criminal|arrest\w*|accused|bail|challan|"
    r"punish\w*|imprison\w*|cheat\w*|theft|thief|stole\w*|steal\w*|murder\w*|robb\w*|fraud\w*)\b", re.I)
_STATUTE_ACTS = ("PPC", "CPC", "CA", "LA", "SRA", "TPA", "AA")

# Act names as users write them -> corpus short code. "Code of Criminal Procedure"/"CrPC"
# is NOT in the corpus and must not be mapped to the Code of Civil Procedure.
ACT_PATTERNS = [
    ("PPC", r"pakistan\s+penal\s+code|penal\s+code|\bp\.?p\.?c\b"),
    ("CPC", r"code\s+of\s+civil\s+procedure|civil\s+procedure\s+code|\bc\.?p\.?c\b"),
    ("CA", r"contract\s+act"),
    ("LA", r"limitation\s+act"),
    ("SRA", r"specific\s+relief\s+act"),
    ("TPA", r"transfer\s+of\s+property\s+act|\bt\.?p\.?a\b"),
    ("AA", r"arms\s+act"),
    ("CRPC", r"code\s+of\s+criminal\s+procedure|criminal\s+procedure\s+code|\bcr\.?\s?p\.?c\b"),  # not in corpus
]
ACT_NAMES = {"PPC": "Pakistan Penal Code", "CPC": "Code of Civil Procedure", "CA": "Contract Act",
             "LA": "Limitation Act", "SRA": "Specific Relief Act", "TPA": "Transfer of Property Act",
             "AA": "Arms Act", "CRPC": "Code of Criminal Procedure (not in our documents)"}

_CORPUS: Corpus | None = None


def _corpus() -> Corpus:
    global _CORPUS
    if _CORPUS is None:
        _CORPUS = Corpus()
    return _CORPUS


def _words(text: str) -> int:
    return len(text.split())


def _key_tokens(text: str) -> set[str]:
    """Dates, section numbers and money amounts: the facts a summary must never drop."""
    toks = {m.group(0).lower() for m in _DATE.finditer(text)}
    for m in _SECTION_NUM.finditer(text):
        toks.update(n.lower() for n in re.findall(r"\d+[a-z]?", m.group(1), re.I))
    toks.update(re.findall(r"\b\d[\d,]{2,}\b", text))  # amounts like 35,000 or 200000
    return toks


class SummaryMemory(Memory):
    code = "M1"
    backend = None
    seed = 13

    def __init__(self, mode: str | None = None, max_words: int | None = None):
        self.mode = (mode or os.environ.get("QA_M1_MODE") or "llm").lower()
        self.max_words = int(max_words or os.environ.get("QA_M1_MAX_WORDS") or DEFAULT_MAX_WORDS)
        self.summary: dict[str, list[str]] = {}        # bullet lines, first one is "Matter: ..."
        self.user_refs: dict[str, list[dict]] = {}     # pinned sections the user named
        self.bot_refs: dict[str, list[dict]] = {}      # grounded sections the bot cited
        self.last_act: dict[str, str] = {}             # last Act the user named (resolves "section 17")

    # ------------------------------------------------------------------ interface
    def reset(self, session_id):
        self.summary[session_id] = []
        self.user_refs[session_id] = []
        self.bot_refs[session_id] = []
        self.last_act.pop(session_id, None)

    def read(self, session_id, query, budget_tokens, count_tokens) -> MemoryRead:
        lines = list(self.summary.get(session_id, []))
        urefs = self.user_refs.get(session_id, [])
        brefs = self.bot_refs.get(session_id, [])
        if not lines and not urefs and not brefs:
            return MemoryRead(items=[{"kind": "empty", "mode": self.mode}])

        ref_lines = []
        if urefs:
            ref_lines.append("Sections the user named: " + "; ".join(self._ref_label(r) for r in urefs))
        if brefs:
            ref_lines.append("Sections cited in earlier answers: " + "; ".join(self._ref_label(r) for r in brefs))

        # Budget: pinned references first, then the summary. If the summary does not fit,
        # keep the "Matter:" line and the newest lines, and drop the oldest middle lines.
        text = self._compose(lines, ref_lines)
        dropped = 0
        while count_tokens(text) > budget_tokens and len(lines) > 1:
            del lines[1]
            dropped += 1
            text = self._compose(lines, ref_lines)
        while count_tokens(text) > budget_tokens and ref_lines:
            ref_lines.pop()  # extreme case only: references alone exceed the budget
            text = self._compose(lines, ref_lines)

        doc_ids = [r["doc_id"] for r in urefs + brefs if r.get("doc_id")]
        # Only references that resolved to a corpus document go into the retrieval hint: an
        # unresolved "section 154" would boost section 154 of every Act.
        hint_parts = [f"section {r['section']} {ACT_NAMES[r['act']]}" for r in urefs
                      if r.get("doc_id") and r["act"] in ACT_NAMES]
        if lines and lines[0].lower().startswith("- matter:"):
            hint_parts.append(lines[0][len("- matter:"):].strip())
        items = [{"kind": "summary", "mode": self.mode, "max_words": self.max_words,
                  "lines": len(lines), "dropped_for_budget": dropped}]
        items += [{"kind": "ref", "source": "user", **r} for r in urefs]
        items += [{"kind": "ref", "source": "assistant", **r} for r in brefs]
        return MemoryRead(text=text, doc_ids=doc_ids, items=items, retrieval_hint=" ".join(hint_parts))

    def write(self, session_id, turn, user_msg, answer, state):
        written: list[dict] = []
        is_correction = bool(_CORRECTION.search(user_msg))
        # sections the user takes back in this message ("I meant 380, not 379")
        negated = {n.upper() for n in _NEGATED_SEC.findall(user_msg)} if is_correction else set()

        # 1) pinned legal references named by the user (code, not LLM)
        for r in self._remove_negated_refs(session_id, negated):
            written.append({**r, "kind": "ref_removed", "turn": turn, "stored_turn": r.get("turn")})
        for r in self._extract_user_refs(session_id, user_msg):
            if r["section"].upper() in negated:
                continue  # "not section 379" names 379 only to reject it
            refs = self.user_refs.setdefault(session_id, [])
            refs[:] = [x for x in refs if x["key"] != r["key"]] + [{**r, "turn": turn}]
            del refs[:-MAX_USER_REFS]
            written.append({"kind": "ref", "source": "user", "turn": turn, **r})

        # 2) sections the bot cited, only if grounded (passed cite_check) and not an abstention
        flagged = set((state.get("cite_flags") or {}).get("ungrounded", []))
        if answer is not None and not answer.abstain:
            corpus = _corpus()
            for cid in answer.citations:
                if cid in flagged or not corpus.exists(cid) or cid.startswith("SHC-"):
                    continue
                doc = corpus.get(cid)
                if doc is None:
                    continue
                if str(doc.meta.get("section", "")).upper() in negated:
                    # the answer to a correction may still cite the old section (it was
                    # retrieved); do not pin back what the user just took back
                    written.append({"kind": "ref_skipped", "source": "assistant", "turn": turn,
                                    "doc_id": cid, "reason": "negated by the user in this message"})
                    continue
                r = {"key": cid, "doc_id": cid, "act": cid.split("-")[0], "section": str(doc.meta.get("section", ""))}
                brefs = self.bot_refs.setdefault(session_id, [])
                brefs[:] = [x for x in brefs if x["key"] != cid] + [{**r, "turn": turn}]
                del brefs[:-MAX_BOT_REFS]
                written.append({"kind": "ref", "source": "assistant", "turn": turn, **r})

        # 3) rewrite the rolling summary
        old = self.summary.get(session_id, [])
        new, info = None, {"mode": self.mode, "fallback": False}
        if self.mode == "llm" and self.backend is not None:
            new, info = self._llm_rewrite(old, user_msg, turn)
        if new is None:
            new = self._extractive_rewrite(old, user_msg, turn, is_correction)
            info["fallback"] = self.mode == "llm"
        self.summary[session_id] = new
        written.append({"kind": "summary", "turn": turn, "correction": is_correction,
                        "words": _words(" ".join(new)), "text": "\n".join(new)[:1500], **info})
        return written

    # ------------------------------------------------------------------ summary rewriting
    def _llm_rewrite(self, old: list[str], user_msg: str, turn: int):
        notes = "\n".join(old) if old else "(empty)"
        messages = [
            {"role": "system", "content": SUMMARY_PROMPT.format(max_words=self.max_words)},
            {"role": "user", "content": f"CASE NOTES:\n{notes}\n\nNEW USER MESSAGE (turn {turn}):\n{user_msg}"},
        ]
        ctx, summariser = self._adapter_off()
        info = {"mode": "llm", "fallback": False, "summariser": summariser}
        try:
            with ctx:
                raw, tin, tout = self.backend.generate(messages, self.seed)
        except Exception as e:  # memory must never crash a run
            info["error"] = str(e)[:200]
            return None, info
        info.update(summary_tokens_in=tin, summary_tokens_out=tout)
        lines = self._clean_llm_output(raw)
        if lines is None:
            info["reject_reason"] = "unusable output"
            return None, info
        # Guard: every date / number / section in the NEW message must survive.
        missing = _key_tokens(user_msg) - _key_tokens(" ".join(lines).lower())
        if missing:
            lines.append(f"- Turn {turn} details: {self._shorten(user_msg, 40)}")
            info["patched_missing"] = sorted(missing)
        return self._cap(lines), info

    def _adapter_off(self):
        """Context that switches a PEFT (LoRA) adapter off for the summary call.

        The A1 adapter is trained only to reply with the JSON answer format, so as a
        summariser it tends to answer instead of summarising. With the adapter off, every
        version (A0 and A1) uses the same base-model summariser."""
        model = getattr(self.backend, "model", None)
        if model is not None and getattr(model, "peft_config", None) and hasattr(model, "disable_adapter"):
            return model.disable_adapter(), "base model (adapter off)"
        return nullcontext(), "base model"

    def _clean_llm_output(self, raw: str) -> list[str] | None:
        text = re.sub(r"<think>.*?</think>", "", raw or "", flags=re.S).strip()
        text = re.sub(r"^```\w*\s*|\s*```$", "", text).strip()
        if not text or text.startswith("{") or '"answer"' in text:
            return None  # e.g. the model answered the question instead of summarising
        lines = []
        for ln in text.splitlines():
            ln = ln.strip().lstrip("-*• ").strip()
            if ln:
                lines.append("- " + ln)
        if not lines or _words(" ".join(lines)) > 2 * self.max_words:
            return None
        if not lines[0].lower().startswith("- matter:"):
            lines[0] = "- Matter: " + lines[0][2:]
        return lines

    def _extractive_rewrite(self, old: list[str], user_msg: str, turn: int, is_correction: bool) -> list[str]:
        """Deterministic fallback: the first message becomes the Matter line; later
        messages are appended (shortened). Corrections are marked so the model can see
        which fact is newest."""
        if not old:
            return self._cap([f"- Matter: {self._shorten(user_msg, 45)}"])
        tag = "Correction" if is_correction else f"Turn {turn}"
        return self._cap(old + [f"- {tag}: {self._shorten(user_msg, 30)}"])

    def _cap(self, lines: list[str]) -> list[str]:
        """Enforce max_words: keep the Matter line, drop the oldest other lines first."""
        lines = list(lines)
        while len(lines) > 1 and _words(" ".join(lines)) > self.max_words:
            del lines[1]
        if _words(lines[0]) > self.max_words:
            lines[0] = " ".join(lines[0].split()[: self.max_words])
        return lines

    @staticmethod
    def _shorten(text: str, n_words: int) -> str:
        w = text.split()
        return " ".join(w[:n_words]) + (" ..." if len(w) > n_words else "")

    @staticmethod
    def _compose(lines: list[str], ref_lines: list[str]) -> str:
        parts = []
        if lines:
            parts.append("Conversation summary (what the user told us):\n" + "\n".join(lines))
        if ref_lines:
            parts.append("\n".join(ref_lines))
        return "\n".join(parts)

    @staticmethod
    def _ref_label(r: dict) -> str:
        name = ACT_NAMES.get(r["act"], r["act"])
        return f"{name} s.{r['section']} [{r['doc_id']}]" if r.get("doc_id") else f"{name} s.{r['section']}"

    # ------------------------------------------------------------------ reference extraction
    def _extract_user_refs(self, session_id: str, msg: str) -> list[dict]:
        corpus = _corpus()
        out: dict[str, dict] = {}

        # explicit ids, e.g. "PPC-302" or a judgment id "SHC-100015"
        for m in _DOC_ID.finditer(msg.upper()):
            if m.group(3):
                if corpus.exists(m.group(3)):
                    out[m.group(3)] = {"key": m.group(3), "doc_id": m.group(3), "act": "SHC", "section": m.group(3)}
                continue
            self._add_ref(out, m.group(1), m.group(2))

        acts = [(m.start(), code) for code, pat in ACT_PATTERNS for m in re.finditer(pat, msg, re.I)]
        if acts:
            self.last_act[session_id] = max(acts)[1]
        # "section 17 of the PPC", "s. 420 PPC", "sections 378 and 379"
        for m in _SECTION_NUM.finditer(msg):
            named = self._nearest_act(acts, m.start(), m.end())
            act = named or self.last_act.get(session_id)
            for num in re.findall(r"\d+[a-z]?", m.group(1), re.I):
                # an Act named in THIS message is taken as written; an Act carried over
                # from an earlier message is only a guess and may be corrected
                self._add_ref(out, act if named or not act else self._carried_act(act, num, msg), num)
        # "302 PPC" / "PPC 302" without the word "section"
        for code, pat in ACT_PATTERNS:
            for m in re.finditer(rf"(\d+[a-z]?)\s*(?:of\s+(?:the\s+)?)?(?:{pat})|(?:{pat})[\s\-]*(\d+[a-z]?)\b", msg, re.I):
                num = m.group(1) or m.group(m.lastindex)
                if num and num.isdigit() and len(num) == 4 and num.startswith(("18", "19", "20")):
                    continue  # "Penal Code, 1860" is a year, not a section
                self._add_ref(out, code, num)
        return list(out.values())

    @staticmethod
    def _carried_act(act: str, num: str, msg: str) -> str:
        """A bare 'section N' whose Act comes from an earlier message. If that Act has no
        section N, use the PPC when the message is about a crime ('FIR under section 420'),
        else the only Act in the corpus that has section N. Otherwise keep the guess, which
        stays unresolved. The CrPC is never re-mapped: it is not in our documents."""
        corpus, num = _corpus(), num.upper()
        if act == "CRPC" or corpus.exists(f"{act}-{num}"):
            return act
        if _CRIMINAL.search(msg) and corpus.exists(f"PPC-{num}"):
            return "PPC"
        having = [a for a in _STATUTE_ACTS if corpus.exists(f"{a}-{num}")]
        return having[0] if len(having) == 1 else act

    @staticmethod
    def _nearest_act(acts, start, end):
        best, best_d = None, 10 ** 9
        for pos, code in acts:
            d = pos - end if pos >= end else (start - pos) + 20  # prefer an Act named after the number
            if 0 <= d < best_d:
                best, best_d = code, d
        return best

    @staticmethod
    def _add_ref(out: dict, act: str | None, num: str | None):
        if not num:
            return
        num = num.upper()
        if act:
            doc_id = f"{act}-{num}"
            if _corpus().exists(doc_id):
                out[doc_id] = {"key": doc_id, "doc_id": doc_id, "act": act, "section": num}
                return
        key = f"{act or '?'}-{num}"
        out.setdefault(key, {"key": key, "doc_id": "", "act": act or "?", "section": num})

    def _remove_negated_refs(self, session_id: str, gone: set[str]) -> list[dict]:
        """'I meant section 380, not 379' -> forget the pinned section 379."""
        removed = []
        if not gone:
            return removed
        for store in (self.user_refs.get(session_id, []), self.bot_refs.get(session_id, [])):
            keep = [r for r in store if r["section"].upper() not in gone]
            removed += [r for r in store if r["section"].upper() in gone]
            store[:] = keep
        return removed
