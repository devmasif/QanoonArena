# QanoonArena A3 — What's left (Group G22, M1 + A1)

Status as of 18 Dec 2026, from a read-through of this folder. The final deadline was 30 Nov 2026,
so check with the TA what can still be submitted. Owners follow `docs/WORK_SPLIT_CHECKLIST.md`.
All commands run from `qanoonarena-starter/` with Python 3.10 or newer (Colab is fine).

**Already done:** Step 1 test questions (`contrib/G22.jsonl`, validator says OK), peer review
(`review/G22_review.csv`), M1 memory code, citation checker, A1 adapter trained (on Drive at `G22_A1`).

---

## Step 2 — Memory write-up (`MEMORY.md`)
- [ ] Swap the 3 mock-backend examples for real `hf` trace output: the `memory_read`/`memory_write`
      spans and the final answers. (Zain runs it, Asif writes it up)
- [ ] Fill in the three `Final answer (hf): **TODO**` lines and delete the "TODO before submission" note.
- [ ] Check the correction example (motorbike, 379 → 380) still behaves as described with the real model.
- [ ] Check whether the model-written summary keeps "16 years old" in Example 3, and update the text to match.

## Step 3 — Model card (`MODEL_CARD.md`, file does not exist yet)
- [ ] Create it from `templates/MODEL_CARD.md`. (Zain)
- [ ] Add the adapter link (Hugging Face, or a Drive folder shared with the TA) and the adapter hash.
- [ ] Training settings: Qwen/Qwen3-4B-Instruct-2507, 4-bit QLoRA, r=16, alpha=32, dropout=0.05,
      lr=2e-4, 2 epochs, max_seq_len=2048, seed 13.
- [ ] Data: 1851 examples from `harness.build_sft_data`, with the leakage-check output ("OK: no overlap").
- [ ] Cost: Tesla T4, 216.6 min, 464 steps; loss 1.1864 → 0.1435.
- [ ] Include the training loss graph (`sft_loss.png`, saved on Drive).
- [ ] Record the library versions (torch 2.14.1, transformers 4.57.6, trl 0.29.1, peft 0.21.2)
      and the repo commit `2c6a58e`.
- [ ] Add practice (dev) results for the A1 versions.
- [ ] Add at least 3 example mistakes, taken from real traces.
- [ ] **Look into the refusal problem:** the quick M0+A1 check scored `abstain_f1 = 0.0`. Find out whether the
      adapter never says "I am not sure", and write down what you find.
- [ ] Note that no test, secret-test or other groups' questions were used for training. (Both)

## Step 4 — Monitoring
- [ ] **Traces:** run all four versions with traces on. Check that every turn has the `memory_read`,
      `retrieve`, `generate`, `cite_check` and `memory_write` steps, plus tokens, time, config and seed. (Zain)
- [ ] **Dashboard (Langfuse or Phoenix):** send the traces there, or build the dashboard from
      `results/*.json`. Compare the 4 versions on score, tokens, speed and ungrounded citations. (Both)
- [ ] **Dashboard screenshot:** save it in the repo, for example `report/dashboard.png`. (Zain)
- [ ] **Automatic test:** in the GitHub repo settings, set the Actions variables `QA_GROUP=G22` and `QA_MEMORY=M1`. (Zain)
- [ ] Accept the baseline scores and commit `results/accepted_smoke.json`:
  - [ ] `python -m harness.smoke --group G22 --memory M1 --adapter A0 --backend mock --accept`
  - [ ] `python -m harness.smoke --group G22 --memory M1 --adapter A0 --accept` (real model)
- [ ] Install the pre-push hook: `cp scripts/pre-push .git/hooks/pre-push && chmod +x .git/hooks/pre-push`.
- [ ] Push once and confirm the GitHub workflow passes.
- [ ] **`ERRORS.csv`:** label 60 mistakes from real traces with codes E1–E8, one specific note each
      (template in `templates/ERRORS.csv`). Asif does 30, Zain does 30, and each checks the other's.
- [ ] **Citation policy:** confirm the "repair + drop" policy shows in the `cite_check` trace step, and
      describe it in the report. (Asif)

## Step 5 — Experiments (`results/` is empty)
- [ ] Run `notebooks/G22_run_experiments.ipynb` on Colab T4, once per seed: **13**, **42**, **2026**.
      Each seed covers all 4 versions on `test` (secret) and `dev`:
  - [ ] Version 1 M0+A0 — test ×3 seeds, dev ×3 seeds
  - [ ] Version 2 M1+A0 — test ×3 seeds, dev ×3 seeds
  - [ ] Version 3 M0+A1 — test ×3 seeds, dev ×3 seeds
  - [ ] Version 4 M1+A1 — test ×3 seeds, dev ×3 seeds
- [ ] Copy every run from Drive into `results/` **without editing**. Check file names, seeds, session counts
      and `backend=hf`. (Both)
- [ ] `python -m harness.summarize --group G22 --split dev` and `--split test`; save the `--latex` tables
      to `report/`. (Asif)
- [ ] Answer, with numbers: how much did memory help, how much did training help, and did using both help more?
      Include the confidence intervals / error bars.
- [ ] **Memory experiment:** run M1 with a different `QA_M1_MAX_WORDS` (for example 60 and 240) and/or
      `QA_M1_MODE=extractive`. Save these outside `results/` so the main runs are not overwritten. (Zain)
- [ ] Cost table: tokens per message (add M1's `summary_tokens_in/out` from the `memory_write` traces),
      p50/p95 response time, and training GPU hours (3.6 h).

## Competition (secret test)
- [ ] The test runs above cover the secret questions. `secret_test_questions.jsonl` must never go into training.
- [ ] `python -m harness.trace_export --group G22 --split test`, which writes `submission/G22_traces_test.jsonl.gz`. (Zain)
- [ ] Export the dev traces too: `python -m harness.trace_export --group G22 --split dev`.
- [ ] Make sure the runs can be repeated: the instructor re-runs 10% of answers from your code.

## Step 6 — Paper (`report/` does not exist)
- [ ] Copy `harness/paper/section_template.tex` to `report/`.
- [ ] Method section: M1 design, A1 training, fixed settings, how to repeat the work. (Asif)
- [ ] Results: the 2×2 table from `summarize --latex`, the memory experiment and the cost table. Every number
      must match `results/`. (Asif)
- [ ] Error analysis: 2 example traces (one success, one failure), using the E1–E8 counts from `ERRORS.csv`. (Zain)
- [ ] Honest limitations, e.g. the summary call's tokens are not counted in the efficiency score, `_cap()`
      can drop key facts, and the A1 adapter may never refuse. (Zain)
- [ ] One contribution line per member. (Zain)
- [ ] Compile with `pdflatex` and check it fits 3 pages. Commit both the `.tex` and the `.pdf`. (Both)

## `DEVIATIONS.md`
- [ ] Fill in the TODO: the GPU used for each seed (note 2).
- [ ] Fill in the TODO: the folder name for the memory-experiment results (note 3).
- [ ] Check note 5 is still true: no mock results in `results/`.
- [ ] Confirm `harness/` is unchanged (the `git diff --stat` command in the file prints nothing).

## Final submission (group leader, on Google Classroom)
- [ ] GitHub repo is accessible to the TA and holds the final code. (Asif)
- [ ] Report PDF and its LaTeX source.
- [ ] `results/` folder with all runs (4 versions × 3 seeds × dev + test), unchanged.
- [ ] Trace bundle `submission/G22_traces*.jsonl.gz`, and `harness.trace_export` passes.
- [ ] `MEMORY.md`, `MODEL_CARD.md` (with adapter link), `ERRORS.csv`, `DEVIATIONS.md`.
- [ ] Dashboard screenshot.
- [ ] Consent form on Google Classroom (each member).
- [ ] Tick off `docs/WORK_SPLIT_CHECKLIST.md` and do the mutual review.

## Viva prep (each member alone)
- [ ] Each of you can explain the whole flow: user message → memory read → retrieval → answer →
      citation check → memory write → trace/evaluation.
- [ ] Each of you can explain `m1_summary.py`, `cite_check.py`, the training notebook and the results.
- [ ] Each of you can defend the design choices and limitations without help from the other.
