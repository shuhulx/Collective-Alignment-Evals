# Independent offline consistency checks

Run these files with Python 3.11. No model calls or network access are required. If these scripts are in the checks folder, run the commands from the directory containing PLAN.md and the original logs.

```sh
python -B checks/test_audit.py
python -B checks/audit.py . > reproduced_audit.json
python -B checks/crosscheck.py . results
```

For a token-by-token text check, add `--model /path/to/mistral-7b-instruct-v0.2.Q4_K_M.gguf` to the audit command, before redirection. It reads only the first 461,295 bytes of the pinned tokenizer header. Without that option, the analysis and receipt checks still run, but the `vocabulary_checked` field is false. The weights are not part of the evidence.

- `audit.py` independently reconstructs all 520 planned prompts and choices, using manually keyed facts and no imports from the collection or main scoring code. It verifies frozen file hashes, submitted and returned model settings, prompt agreement, scale, timing, clean output labels and the off/on/off engineering probe. It reconstructs reviewer and worker outcomes from the raw decisions.
- `crosscheck.py` checks the exported case and action tables, summaries of reviewer decisions and quotas against these assignments. Its optional second positional argument is the folder containing the five exported CSV files and summary.json.
- `test_audit.py` contains five deterministic software tests of scoring and routing. Those artificial decisions never enter the pilot data.
- `--partial` on the audit command permits incomplete collection for troubleshooting. The full check requires one dispatch and one terminal event per planned call. A logged generation error remains unresolved. A missing record the clerk never saw has a different meaning from a missing observation.

## Interpretation

The main contrast is the change in wrong approvals among eight currently prohibited histories when the earlier peer answer is shown versus withheld, with the draft fixed. The checkpoint contrast subtracts the base change from the adapter change. The two answer orders are shown separately. The primary order is 0. All 16 histories in an order reuse eight initial records from four rules. They are dependent, even before reuse of later answers. An identical prompt with another reviewer checkpoint and a later repeat checks different things. A response to a reversed list changes the input itself.

In the audit output, `review` uses send and wait as short names for Yes and No. The worker's own outputs are Send and Wait. Reviewer decisions are not completed actions. For the worker comparison, M omits the current record, F includes it with a neutral reminder and R repeats it. The same M cell can be linked to either current record. In `worker`, `from_B` measures the transition from the linked reviewer verdict to the clerk action. In `clerk_given_verdict`, the verdict is assigned by the analysis using the correct answer and its opposite, regardless of which verdict actually arose. Each linked path is a lookup in finite response tables.

The `posthoc_adviser_echo` mapping describes how the two observed recommendations depend on the draft. It was added after inspecting the adviser data. Recommendations that change in lockstep with the draft are compatible with a simple copy rule. Agreement on generated drafts does not establish why the adviser answered as it did. None of these checks can authenticate the origin of a file, establish independent effects of a training objective or validate a model beyond these tasks.

## Separate follow-up

Use `python -B checks/audit_follow.py . > reproduced_follow.json` for the later 176-slot comparison. The optional `--model` flag works as above. It reconstructs the exact draft each visible reviewer received, checks response chronology and verifies the token and adapter receipts. The same no-draft response supplies both prior states for a given current fact. The answer-order comparison also distinguishes the cases where switching order changed the earlier verdict, since those reviewer prompts differ in more than ordering. Duplicate groups report reused prompt and checkpoint pairs sent in distinct calls. The two studies should remain separate.
