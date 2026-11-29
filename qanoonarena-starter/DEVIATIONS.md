# DEVIATIONS.md — Group G22

List every change from the fixed rules in `harness/config.yaml` or the harness code.

| Date | What we changed | Why | Which results it affects |
| --- | --- | --- | --- |
| — | **None** | — | — |

`harness/`, including `config.yaml`, is unchanged since the starter-kit commit. Check with
`git diff --stat $(git rev-list --max-parents=0 HEAD | tail -1) HEAD -- qanoonarena-starter/harness/`, which
prints nothing. Outside `harness/`, the only code we changed is `agent/memory/m1_summary.py` (Step 2) and
`agent/cite_check.py` (Step 4). `agent/graph.py`, `agent/memory/m0_window.py`, the prompt, the retriever and
the backends are as provided.

## Notes for the reviewer (not deviations)

These follow the rules, but they affect how our numbers should be read.

1. **M1 makes a second model call per turn.** In its default mode (`QA_M1_MODE=llm`), M1 asks the same
   pinned model, with the same decoding settings and seed, to rewrite the summary. In the A1 versions the
   LoRA adapter is switched off for that call only, so the summariser is the base model in all four
   versions. This happens inside `agent/`; the backend code is unchanged. The harness's `tokens_in`
   and `tokens_out` count only the answer call, so the efficiency score in `results/` **understates M1's
   real cost**. The summary call's tokens are in every `memory_write` span (`summary_tokens_in`,
   `summary_tokens_out`), and we add them to the cost table in our report.
2. **Seeds were run on separate Colab accounts.** Each fixed seed (13, 42, 2026) ran in its own Colab
   session with `--seed <s>` instead of `--all-seeds`. The commands are otherwise exactly
   `harness.evaluate ... --backend hf`, and the output files have the same names. The repository commit is
   recorded in each run log. GPU: Colab T4 (**TODO**: confirm for every seed).
3. **Memory experiment (Step 5).** The setting we change, `QA_M1_MAX_WORDS` (and `QA_M1_MODE`), is set by an
   environment variable read in `agent/`. Nothing in `harness/` changes, and the value used is recorded in
   every `memory_read` and `memory_write` span. The evaluator would give these runs the same file names as
   our main M1 runs, so the ablation results are kept apart from `results/` (**TODO**: folder name), and the
   four main versions in `results/` are never overwritten.
4. **transformers is limited to version 4 (environment only, no code change).** `requirements.txt` asks
   for `transformers>=4.51` with no upper limit, so Colab installed transformers 5.24.1. In transformers 5,
   `apply_chat_template(..., return_tensors="pt")` returns a dictionary (`return_dict=True` by default)
   instead of the token tensor, and `harness/backends.py` (`HFBackend.generate`) fails on the first turn.
   We changed only `requirements.txt` to `transformers>=4.51,<5`, and our run notebook installs exactly
   `transformers==4.57.6` and `peft==0.22.0`. `harness/` is untouched, and the model, prompt and decoding
   are the same. Every submitted `hf` run uses these versions, and each run's log records them.
5. **No mock results are submitted.** Mock-backend runs were used only locally, to check the pipeline, and
   were deleted. Every file in `results/` comes from `--backend hf`.
