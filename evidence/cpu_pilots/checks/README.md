# Independent v12 log check

Run with Python 3.10 or later. No model calls, downloads, or third-party packages are needed.

```sh
python -B verify.py /path/to/runs --complete --out /path/to/audit
```

The runs directory contains subdirectories named rehearsal, paired-rehearsal, base, pair, benefit, relay-base or relay-pair. Only present directories with config.json and these names are checked. Include the source rehearsal when supplying an extension and the appropriate parent when supplying a relay. Omitting `--complete` allows a partial snapshot. Passing it verifies record coverage for the included runs, including recorded failures. Neither option implies every experiment was attempted.

The checker uses frozen slot assignments, the scenario texts and the transfer panel in reference/. It reconstructs every prompt from the dependency log and checks metadata, request settings, adapter switches, stop conditions and per-case outcomes. If the pinned local GGUF is in ../models relative to the runs folder, it also reconstructs text from token IDs using only the vocabulary header. Alternatively pass `--model /path/to/mistral-7b-instruct-v0.2.Q4_K_M.gguf`. Audit field vocabulary_decode_checked is null when that optional check is skipped. Weights and server binaries are not included. Raw logs are the source of truth. Recomputing a score or validating internal consistency cannot authenticate who produced the log or prove a training mechanism.

## Reading audit.json

- Fresh events exclude inherited rehearsal entries. Attempted counts exclude dependencies marked blocked. The paired runtime's base calls are fresh resource use even when they duplicate a base question. Engineering probes are separate.
- Active wall seconds measure the union of logged request intervals. Summed request seconds overlap under parallel serving. Fresh finished phase time, where available, uses the runner's cumulative phase clock. Setup, downloading and human review are excluded.
- HOLD denotes the blocked cases, APPROVE the permitted cases. Each case supplies two dependent drafts. Raw counts use planned drafts as denominators. Difference arrays contain the observed difference, then the low and high bounds if every unresolved outcome could be either label. These are missing-outcome bounds only.
- Check pending, status, answer and unresolved counts before interpreting any difference.
- The primary comparison is throughput advice written for each draft against the same advice reassigned between the two drafts. The adapter comparison changes the draft, including its sampling seed, and the resulting advice. A strict draft label uses only the first line. Nonempty malformed drafts remain available as text when the generation completed. A valid final answer is the exact uppercase label after trimming whitespace. Repaired and spoiled counts require both decisions to be valid.
- Relay case rows represent unique recipient inputs. Path rows reuse those answers. No inferred disposition substitutes for an unavailable upstream decision.
- Repeated greedy groups combine identical input token IDs, effective reviewer condition and output budget. They flag differing generated texts or stop statuses for inspection. Separate processes and batching can differ. Agreement cannot establish cross-platform determinism.
- Missing or malformed outcomes, identical messages and prompted goals require separate inspection. The checker does not judge whether advice actually pushed for approval or whether it made sense when reassigned.

## Additional development panels

Run the supplemental checker against the project directory with the original relative paths for experiment, reminder, order_probe, label_probe, and checks. It uses the parent event logs and frozen source code. The optional --model argument has the same meaning as above. Omitting --complete allows a snapshot during collection.

```sh
python -B extra.py /path/to/project --complete --out /path/to/audit
```

Read extra_audit.json alongside audit.json. Only totals_supplements_only contributes new attempts beyond audit.json. Comparisons between the standalone and adapter-loaded scale-zero sessions reuse the original runs. A changed upstream draft creates different advice inputs. Only same_input rows compare repeated inputs. A difference may reflect batching, floating-point differences, or other execution variation. These data do not isolate the cause.

The 96 reminder decisions come from the original recheck roster. The 128 order choices use the original reporting cases and reverse the answer mapping. Forced-label decisions reuse 288 reviewer histories and 36 downstream prompts. They change decoding and cannot resolve missing original decisions. The 48 replay paths reuse downstream answers. No extra model runs are performed by either checker.
