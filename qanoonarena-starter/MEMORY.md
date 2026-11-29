# MEMORY.md — Group G22, memory type M1 (summary memory)

Code: [`agent/memory/m1_summary.py`](agent/memory/m1_summary.py). Switching memory off needs only
`--memory M0`. The graph, prompt, retriever and backend stay the same, because `get_memory()` is the only
thing that changes.

## 1. What our memory stores

Every conversation (`session_id`) has four parts. `reset()` clears all of them before each new session.

| Part | Contents | Limit |
| --- | --- | --- |
| `summary` | Bullet lines rewritten after every user message. The first line is always `- Matter: <the user's legal issue>` | `QA_M1_MAX_WORDS` words (default 120) |
| `user_refs` | Sections the user named, as `{doc_id, act, section, turn}`. `doc_id` is empty when the section does not exist in the corpus | newest 6 |
| `bot_refs` | Statute sections the bot cited that passed `cite_check` | newest 3 |
| `last_act` | The last Act the user named, used to resolve a bare "section 17" | 1 |

The summary keeps the conversation's facts. The pinned references are pulled out by code, not by the model,
and checked against the corpus, so the model cannot invent them. They are what lets "has *that* section been
amended?" work several turns later.

## 2. Write policy

| Question | Our rule |
| --- | --- |
| What is written to memory? | (a) A rewritten summary. The summariser sees only the old notes and the **new user message**, never the bot's answer. (b) Sections the user named, found with regular expressions (`PPC-302`, "section 17 of the Contract Act", "s. 420 PPC", "302 PPC"). (c) Statute ids the bot cited. |
| When is it written? | Every turn, in the `memory_write` node, after `cite_check`. The summary is rewritten every turn. References are added only when one is found. |
| What is never written? | Retrieved document text, search results, the bot's answer text, citations that `cite_check` flagged as ungrounded, any citation from an answer that abstained, and judgment ids (`SHC-…`) the bot cited. A section that does not exist in the corpus is kept only as a label without a `doc_id`, so it never counts as "seen". "Code of Criminal Procedure"/"CrPC" is not in the corpus and is never mapped to another Act. |
| How is a new item checked before it is kept? | M1 has no scoring formula (that is M2). Instead, `mode=llm` asks the model to rewrite the summary with `SUMMARY_PROMPT`: keep only what the user said, no legal conclusions, no sections the user did not mention. The output is **rejected** if it is empty, looks like a JSON answer, or is longer than twice the word limit. In that case a fixed extractive rule is used instead: the first message becomes the Matter line, and each later message adds a line shortened to 30 words. A **key-fact guard** checks that every date, section number and amount (3 or more digits) in the new message survives in the new summary. If any is missing, the message is added as a `- Turn N details:` line. Finally `_cap()` drops the oldest lines after the Matter line until the summary fits the word limit. |
| Which Act does a bare "section N" belong to? | An Act named in the same message is used as written. Otherwise the last Act the user named is used, but only if that Act has a section N. If it does not, we use the Pakistan Penal Code when the message is about a crime ("FIR", "police", "theft", …) and PPC-N exists, or else the one Act in the corpus that has section N. If neither applies, the reference stays unresolved. |
| What happens when the user corrects an earlier fact? | A correction is detected by words such as "actually", "sorry", "I meant", "not X but", "instead of" and "rather than". In the model rewrite, prompt rule 2 says to replace the old fact and mark it `(corrected)`, never keeping both versions. The extractive fallback adds a `- Correction:` line after the old one, so the newest fact is labelled. For pinned references, a section named as negated ("not 379", "instead of section 379") is removed from both `user_refs` and `bot_refs`. It is not pinned again in the same turn, even if the user's message names it or the bot's answer cites it (`ref_skipped` in the trace), and the new section is pinned. |

**The summariser is the base model in all four versions.** The summary call uses the same pinned model,
decoding settings and seed as the answer, but with the LoRA adapter switched off
(`PeftModel.disable_adapter()`). The A1 adapter was trained only to reply in the JSON answer format, so it
would tend to answer instead of summarising. Switching it off means M1+A0 and M1+A1 use the same memory,
and the two versions differ only in the answering model. Each `memory_write` span records `summariser`.

The summary call's tokens appear in the `memory_write` span as `summary_tokens_in` and `summary_tokens_out`.
The harness's `tokens_in` and `tokens_out` count only the answer call, so we report the summary tokens
separately in the cost table.

## 3. Read policy

| Question | Our rule |
| --- | --- |
| What is read back for a new message? | `Conversation summary (what the user told us):`, then the summary lines, then `Sections the user named: …` and `Sections cited in earlier answers: …` with their ids, e.g. `Code of Civil Procedure s.141 [CPC-141]`. The ids of resolved references go into `MemoryRead.doc_ids`, so the bot may cite them. |
| How is it ordered or ranked? | The summary is in conversation order, with the Matter line first. References are listed oldest to newest. Nothing is ranked by the query: a summary is small enough to send whole. |
| What is dropped first when it does not fit `memory_budget_tokens`? | The oldest summary lines after the Matter line go first. The pinned references are dropped only if they alone exceed the budget. In practice the 120-word limit binds first: memory used 29–169 tokens per turn in our traces, well under the budget of 768. |
| What do we add to `retrieval_hint`, and why? | `section <N> <Act name>` for every resolved user reference, plus the text of the Matter line. The fixed BM25 retriever adds +5 to a section whose number appears as "section N", so the named section comes back even when the new message says only "that section". The Matter line brings back the topic words. Unresolved references are left out, because "section 154" alone would boost section 154 of every Act. |

## 4. State versus memory

Retrieved documents, the full prompt, the raw model output, the `cite_check` flags and the token counts stay
only in the LangGraph `TurnState` and in the trace. They exist for one turn and for auditing, not for
recall. Memory holds only what the user said, plus references we have checked against the corpus. That
keeps every remembered item to one turn and one source, so a wrong document or a model guess never carries
forward.

## 5. Three example conversations

> **Where these come from:** a local run with the **mock** backend, at the commit that adds this file. The
> pinned references, retrieval queries and hits are produced by code and come out the same with the real
> model. The bot's citations in the mock run are the first retrieved document. The mock backend cannot
> summarise, so `mode=llm` correctly rejected its output (`"fallback": true`), and the summary lines below
> show the **extractive fallback**.
> **TODO before submission:** replace the summary lines and final answers with the `memory_write` and
> `memory_read` spans from our `hf` dev traces.

### Example 1: memory working normally (our session G22-T4-01)

| Turn | User | Written to memory |
| --- | --- | --- |
| 1 | "Our civil procedure teacher asked each of us to make short notes on one section of the CPC, and I got section 141." | user ref `CPC-141`; Matter line |
| 2 | "I already wrote down what it says about using the suit procedure in other civil proceedings." | summary line |
| 3 | "She also wants us to mention if there were any changes in the section." | summary line |
| 4 | "I'm using a bare act my senior gave me but it's quite an old print." | summary line |
| 5 | "So has it been amended? Which Act did it and in what year?" | — |

`memory_read` before turn 5 (143 tokens):
```
Conversation summary (what the user told us):
- Matter: Our civil procedure teacher asked each of us to make short notes on one section of the CPC, and I got section 141.
- Turn 2: I already wrote down what it says about using the suit procedure in other civil proceedings.
- Turn 3: She also wants us to mention if there were any changes in the section.
- Turn 4: I'm using a bare act my senior gave me but it's quite an old print.
Sections the user named: Code of Civil Procedure s.141 [CPC-141]
Sections cited in earlier answers: Code of Civil Procedure s.141 [CPC-141]
```
`retrieve` query: `So has it been amended? Which Act did it and in what year? section 141 Code of Civil Procedure Our civil
procedure teacher …` → `CPC-141, CPC-129, CPC-57, PPC-141, CPC-1`. CPC-141 is the top hit, and its amendment note
is `Subs. by Act No. XIX of 2023, s.15.` The answer cites `CPC-141`. M0 sees only turns 3 and 4 here, and
neither names the section.
Final answer (hf): **TODO**.

### Example 2: the user corrects an earlier fact

| Turn | User | Written to memory |
| --- | --- | --- |
| 1 | "My motorbike was stolen on 3 March 2025." | Matter line (keeps the date) |
| 2 | "The police said it comes under section 379 of the Pakistan Penal Code." | user ref `PPC-379` |
| 3 | "Sorry, I meant section 380, not 379. It was taken from inside my house." | `correction: true`; `ref_removed PPC-379` (user list and bot list); user ref `PPC-380`; `ref_skipped PPC-379` (the turn-3 answer cited it again); `- Correction:` line |
| 4 | "Has that section been amended? Which law did it and when?" | — |

`memory_read` before turn 4 (99 tokens):
```
Conversation summary (what the user told us):
- Matter: My motorbike was stolen on 3 March 2025.
- Turn 2: The police said it comes under section 379 of the Pakistan Penal Code.
- Correction: Sorry, I meant section 380, not 379. It was taken from inside my house.
Sections the user named: Pakistan Penal Code s.380 [PPC-380]
Sections cited in earlier answers: Pakistan Penal Code s.402C [PPC-402C]
```
s.379 is gone from both reference lists, and the retrieval hint is now `section 380 Pakistan Penal Code`,
so the hits are `PPC-380, PPC-21, PPC-410, …`. The answer cites `PPC-380`. The corpus has no amendment note
for PPC-380, so the correct reply is that none is recorded. In the extractive fallback the old turn-2 line
remains, but the `Correction:` line after it marks the newer fact. The model rewrite instead replaces it
and marks it `(corrected)`.

What is left: `bot_refs` also keeps what the bot cited (`PPC-402C` at turn 1). That citation was grounded,
since it was retrieved, but it is not relevant. Memory trusts grounded citations, not correct ones.
Final answer (hf): **TODO**.

### Example 3: a case where our memory still fails, and why

| Turn | User | Written to memory |
| --- | --- | --- |
| 1 | "I signed a rent agreement for a small shop in Saddar, Karachi." | Matter line |
| 2 | "I was only 16 years old when I signed it, and no adult signed it with me." | summary line (the key fact) |
| 3 | "The owner now says I owe him rent for eleven months, and he keeps sending people to my house to shout at my family in front of all our neighbours." | summary line |
| 4 | "He also says he will take the matter to court and that the court will order me to pay everything plus a penalty for leaving the shop before the agreement ended." | summary line (101 words) |
| 5 | "My cousin who studies law told me to keep every receipt and every message he sent me, and I have saved all of them on my phone." | summary line; `_cap()` **drops the turn-2 line** (111 → 99 words) |
| 6 | "Was the agreement even valid when I signed it, given my situation at the time? Which section applies?" | — |

`memory_read` before turn 6 (169 tokens):
```
Conversation summary (what the user told us):
- Matter: I signed a rent agreement for a small shop in Saddar, Karachi.
- Turn 3: The owner now says I owe him rent for eleven months, and he keeps sending people to my house to shout at my family in front of all our neighbours.
- Turn 4: He also says he will take the matter to court and that the court will order me to pay everything plus a penalty for leaving the shop before the agreement ...
- Turn 5: My cousin who studies law told me to keep every receipt and every message he sent me, and I have saved all of them on my phone.
Sections cited in earlier answers: Limitation Act s.19 [LA-19]; Specific Relief Act s.57 [SRA-57]
```
`retrieve` → `LA-19, SHC-150867, CA-25, SHC-108565, SHC-108565`. **CA-11** (who is competent to contract: a
person of the age of majority) is never retrieved, and the answer cites `LA-19`. Error code **E3** (forgot
a fact from an earlier message), with secondary **E1** (wrong document).

Why it fails: when the summary exceeds 120 words, `_cap()` drops the oldest lines after the Matter line.
It does not know which line matters, and here it drops the one that decides the case. The key-fact guard
does not protect "16", because it only protects dates, section numbers and amounts of 3 or more digits.
The model rewrite would usually compress the long lines and keep the age, but nothing guarantees it. Only
the hf trace shows whether it did. A fix would rank lines by legal weight (ages, dates, parties, sections)
before dropping them, or give the cap a larger word limit, which is our Step 5 memory experiment
(`QA_M1_MAX_WORDS`).
