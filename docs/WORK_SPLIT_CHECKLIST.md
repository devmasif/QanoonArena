# QanoonArena Assignment 3 — Work Split and Checklist

**Team:** Asif (23i-0648) and Zain (23i-0700)  
**Goal:** Split the work evenly, keep a clear owner for each task, and have both members review the complete submission.  
**Before starting:** Fill in the group ID and the memory/training types assigned to Asif's group. The implementation tasks below must follow those assignments.

| Group detail | Fill in |
|---|---|
| Group ID | `22` |
| Assignment type | `Type 1` |
| Assigned memory | `M1 — Summary memory` |
| Assigned training | `A1 — Fine-tuning (SFT)` |
| Repository URL | <https://github.com/devmasif/QanoonArena.git> |

## How to use this checklist

- The named owner does the first pass and marks the item complete only after its check passes.
- The other member reviews the output and initials the review column.
- For shared tasks, alternate who operates the tools and who independently checks the result.
- Keep generated answers and results unchanged; do not hand-edit evaluation output.
- Each member should be able to explain every major part in the individual viva.

## Step 1 — Test conversations

| Check | Owner | Review | Done |
|---|---|---|---|
| Independently read the corpus and write 5 original conversations, one per T1–T5, with correct answers, citations, exact evidence quotes, and memory/date dependencies where required. Do not submit AI-generated or copied questions. | Asif | Zain: ____ | [ ] |
| Independently read the corpus and write 5 original conversations, one per T1–T5, with correct answers, citations, exact evidence quotes, and memory/date dependencies where required. Do not submit AI-generated or copied questions. | Zain | Asif: ____ | [ ] |
| Review all 10 together: exactly 2 of each type; evidence quotes occur in the cited corpus document; T3/T4 genuinely depend on earlier turns; T5 is unanswerable from the permitted corpus. | Both | Both: ____ | [ ] |
| Save as `qanoonarena-starter/contrib/<GROUP_ID>.jsonl` and validate using `python -m harness.validate_sessions contrib/<GROUP_ID>.jsonl --contrib` from the starter-kit directory. | Asif runs; Zain checks | Zain: ____ | [ ] |
| Submit the validated file by the course deadline; only the group leader submits. | Group leader: ____ | Other: ____ | [ ] |

**Pass condition:** Validator prints `OK` and reports 10 valid sessions.

## Step 2 — M1 summary memory

| Check | Owner | Review | Done |
|---|---|---|---|
| Implement M1 in `agent/memory/m1_summary.py`: maintain a rolling conversation summary and rewrite it after every message. | Zain | Asif: ____ | [ ] |
| Define how the summary retains legally important facts (dates, sections, parties), avoids unsupported facts, handles user corrections, and fits the memory budget. | Zain | Asif: ____ | [ ] |
| Verify memory can be reset between sessions and switched off by selecting M0 without changing the rest of the agent. | Asif | Zain: ____ | [ ] |
| Check read/write behavior on at least three conversations: normal recall, correction of an earlier fact, and a failure or budget-pressure case. | Both | Both: ____ | [ ] |
| Complete `MEMORY.md` with read/write policies and three trace-backed examples. | Asif | Zain: ____ | [ ] |
| Confirm memory stores user-relevant facts only, not retrieved documents, tool outputs, or the model's unsupported guesses. | Both | Both: ____ | [ ] |

**Pass condition:** M1 updates the rolling summary after every message, preserves or corrects key facts as documented, respects the memory budget, and M0 remains usable.

## Step 3 — A1 fine-tuning (SFT)

| Check | Owner | Review | Done |
|---|---|---|---|
| Build SFT data from the permitted train split with `python -m harness.build_sft_data`; run `python -m harness.leakage_check` on the output. | Asif | Zain: ____ | [ ] |
| Train the A1 QLoRA SFT adapter using settings from `harness/config.yaml`; record base model, seed, GPU, elapsed time, and training settings. | Asif | Zain: ____ | [ ] |
| Check adapter loads in the chatbot and record its adapter hash/link. | Zain | Asif: ____ | [ ] |
| Complete `MODEL_CARD.md`: data counts, leakage-check output, settings, cost, training curves, practice results, and at least 3 known failure cases. | Zain | Asif: ____ | [ ] |
| Confirm no test, secret-test, or other groups' questions were used for training or tuning. | Both | Both: ____ | [ ] |

**Pass condition:** The SFT adapter is loadable, training is reproducible from the recorded settings, leakage check passes, and the model card is complete.

## Step 4 — Monitoring, citation checks, and errors

| Check | Owner | Review | Done |
|---|---|---|---|
| Choose and implement the citation-check action (flag, drop, or block ungrounded citations); document the policy. | Asif | Zain: ____ | [ ] |
| Run conversations and inspect traces for all required spans: `memory_read`, `retrieve`, `generate`, `cite_check`, and `memory_write`. | Zain | Asif: ____ | [ ] |
| Check traces record retrieved documents, memory details, citations/flags, tokens, latency, configuration, and seed. | Zain | Asif: ____ | [ ] |
| Label 30 trace mistakes in `ERRORS.csv` using E1–E8, with a specific note for each. | Asif | Zain: ____ | [ ] |
| Label the other 30 trace mistakes using E1–E8, with a specific note for each. | Zain | Asif: ____ | [ ] |
| Review the dashboard comparison of score, tokens, speed, and citation errors; save a screenshot. | Both | Both: ____ | [ ] |
| Confirm automatic regression workflow is configured for the group and assigned memory type. | Zain | Asif: ____ | [ ] |

**Pass condition:** Traces are complete, citation policy is visible in traces, the error log has 60 labelled mistakes (or the team records the actual available count and resolves this with the instructor), and the dashboard screenshot is saved.

## Step 5 — Experiments

| Check | Owner | Review | Done |
|---|---|---|---|
| Run all four versions: M0+A0, assigned-memory+A0, M0+assigned-adapter, assigned-memory+assigned-adapter. | Asif operates | Zain checks | [ ] |
| Ensure each version runs with all 3 fixed seeds on the required split(s). | Zain operates | Asif checks | [ ] |
| Run the provided summarizer and record memory effect, training effect, interaction, confidence intervals, tokens, and latency. | Asif | Zain: ____ | [ ] |
| Change one memory setting for the required memory experiment; record the change and its measured effect. | Zain | Asif: ____ | [ ] |
| Preserve results as generated; verify filenames, versions, seeds, and session counts before reporting. | Both | Both: ____ | [ ] |

**Pass condition:** Results cover the four configurations and three fixed seeds; reported values can be traced to generated result files.

## Step 6 — Paper section

| Check | Owner | Review | Done |
|---|---|---|---|
| Draft method section: assigned memory, training, fixed settings, and reproducible workflow. | Asif | Zain: ____ | [ ] |
| Draft results and analysis: tables match result files; include memory experiment, costs, and uncertainty/error bars. | Asif | Zain: ____ | [ ] |
| Draft error analysis with two trace examples (one success and one failure), plus limitations. | Zain | Asif: ____ | [ ] |
| Add one accurate contribution line per member and identify any shared tasks. | Zain | Asif: ____ | [ ] |
| Build the PDF from the supplied LaTeX template and check the PDF against the source and required length. | Both | Both: ____ | [ ] |

**Pass condition:** PDF and LaTeX source are present; numbers agree with the generated results; both members' contributions are stated.

## Final submission checklist

| Deliverable/check | Owner | Done |
|---|---|---|
| Repository is accessible to the TA and contains the final source. | Asif | [ ] |
| `results/` contains the complete generated runs, including secret-test runs when released. | Zain | [ ] |
| Trace bundle is exported and its completeness check passes. | Zain | [ ] |
| `MEMORY.md`, `MODEL_CARD.md`, `ERRORS.csv`, and `DEVIATIONS.md` are complete. | Asif and Zain review each other's files | [ ] |
| Report PDF and LaTeX source are included. | Asif | [ ] |
| Dashboard screenshot is included. | Zain | [ ] |
| No evaluation answers were edited by hand and no forbidden data entered training. | Both | [ ] |
| Every file opens, every reported result has a source, and the group leader submits by the deadline. | Both; group leader submits | [ ] |

## Final mutual review

- [ ] **Asif can explain Zain's owned work:** memory implementation, training artifacts/model card, traces/dashboard, and his report contribution.
- [ ] **Zain can explain Asif's owned work:** test conversations, citation checker, error labels, experiment analysis, and Asif's report contribution.
- [ ] **Both can explain the full pipeline:** user message → memory read → retrieval → answer → citation check → memory write → trace/evaluation.
- [ ] **Both have rehearsed the choices and limitations** without relying on the other member to answer viva questions.

## Ownership summary

- **Asif:** half the test conversations; M0/reset and correction/budget review; SFT-data and leakage workflow; citation policy; 30 error labels; experiment summary and method/results writing; repository and final file audit.
- **Zain:** half the test conversations; M1 summary-memory implementation and memory rules; adapter load/training documentation review; trace and dashboard review; 30 error labels; memory experiment and error-analysis writing; trace bundle and screenshot.
- **Together:** review every other's work, run and verify the full 2×2 experiment, finalize the paper, and prepare for the viva.

> The assignment document describes a three-person group. This checklist splits work between two people as requested; confirm the registered group arrangement with the instructor if needed.
