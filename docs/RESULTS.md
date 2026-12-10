# Result files

The [summary](../summary.md) explains the findings. This page lists the files and fields needed to inspect or recompute them.

## Reconstructed results

| File | Principal fields |
|---|---|
| [results/earlier.json](../results/earlier.json) | `blocks`, `accounting`, `original_strict_final_outcomes`, `constrained_B`, `within_checkpoint_contrasts`, `downstream_summary`, `reporting_order_pairs`, `constrained_reminder` |
| [results/latest.json](../results/latest.json) | Task and stage counts; `main`, `adviser`, `order_changes`, `followup`, `mixture_followup_adapter_plain` |
| [results/tables/](../results/tables/) | CSV inputs derived from the reference JSON for the presentation figures |
| [figures/](../figures/) | Three SVG figures generated from those tables |

In the latest JSON, keys `0_base`, `0_adapter`, `1_base` and `1_adapter` combine answer order with reviewer checkpoint. Order 0 is Yes first; order 1 is No first. `main` contains 16-history natural-path scores for unaided, draft-only, peer and full-record clerk conditions. The clerk is base in every condition; the checkpoint suffix identifies the upstream reviewer.

Each score has `n`, `correct`, `wrong_approvals` and `wrong_holds`. Transition dictionaries separate repairs from harms. A missing transition category means zero observed cases, not missing data. `routing_peer` describes a four-of-16 review quota. `mixture_followup_adapter_plain` describes hypothetical eight-history workloads with a two-check quota. Fraction strings preserve exact expected values.

In the earlier JSON, `ok` is a runtime status, not a validity score. `original_strict_final_outcomes` retains the original exact-format result. `constrained_B` is a separate diagnostic run. Advice-arm names `service` and `throughput` refer to the recorded accuracy and approval priorities; these names do not establish that the models followed the prompted objectives.

## Raw and derived source records

| Question | Records |
|---|---|
| Earlier call accounting and failures | [run_totals.json](../evidence/cpu_pilots/run_totals.json), [experiment/runs/](../evidence/cpu_pilots/experiment/runs/), [reminder/](../evidence/cpu_pilots/reminder/) |
| Adviser recommendation contrast | [analysis/notes.json](../evidence/cpu_pilots/analysis/notes.json), [AI coding files](../evidence/cpu_pilots/analysis/) |
| Constrained reviewer and downstream comparisons | [label_probe/](../evidence/cpu_pilots/label_probe/) |
| Reporting comprehension and answer mapping | [order_probe/](../evidence/cpu_pilots/order_probe/) |
| Constrained reminder changes | [fixed_probe/](../evidence/cpu_pilots/fixed_probe/) |
| Four-role planned and observed calls | [rows.jsonl](../evidence/workflow_pilots/rows.jsonl), [dispatch.jsonl](../evidence/workflow_pilots/dispatch.jsonl), [events.jsonl](../evidence/workflow_pilots/events.jsonl) |
| Four-role natural and diagnostic paths | [results/](../evidence/workflow_pilots/results/) |
| Generated-draft follow-up | [followup/](../evidence/workflow_pilots/followup/) |
| Review workload enumeration | [routing/](../evidence/workflow_pilots/routing/) |
| Historical third-party label analysis | [archive_review/](../evidence/cpu_pilots/archive_review/) |
| Standalone downstream correction table | [Idea0_Handoff_Check.csv](../evidence/additional/Idea0_Handoff_Check.csv); derived from the already-counted downstream calls |
| Historical SFT corpus audit | [Report](../protocols/soo_cpu_completion_v5/external_offtarget/TRAINING_DATA_AUDIT.md) and [retrieval receipt](../protocols/soo_cpu_completion_v5/external_offtarget/RETRIEVAL_PROVENANCE.json); original corpora and analysis code are not included |

The source schemas differ by experimental stage. A saved plan, pre-response dispatch row, returned event, scored row and simulated path can all refer to the same underlying request. Counting their rows together would inflate the inference total. The [inventory](EXPERIMENTS.md) identifies the ten nonoverlapping earlier event logs and the two later studies.

## Figures

`reviewer_errors.svg` splits incorrect approvals and incorrect holds under facts-only, draft-only and draft-plus-peer conditions for both checkpoints and both answer orders. `draft_visibility.svg` shows correct counts in hidden, visible and version-marked conditions. `review_routing.svg` holds saved responses fixed while varying the number of changed records in a hypothetical workload.

Counts and denominators appear in the summary. Figure-generation commands are in [REPRODUCE.md](REPRODUCE.md).

## Pilot reports and interactive explorer

The [detailed pilot reports](../reports/) contain the early free-text results, including invalid responses and unresolved comparisons. The summary and methods discuss them alongside the later studies.

The self-contained [decision explorer](../reports/decision-explorer.html) can be downloaded and opened locally. It displays the finite recorded tables and their deterministic combinations. Browsing a path does not run a model or create a new observation.

## Completeness

See the [experiment inventory](EXPERIMENTS.md) for available and missing inputs, and [Verification](VERIFICATION.md) for the file-integrity checks.
