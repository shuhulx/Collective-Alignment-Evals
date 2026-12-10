# Experiment inventory

The CPU experiments collected on 10 December 2026 contain **2,204 task calls**: 1,508 in the earlier suite, 520 in the four-role study and 176 in the generated-draft follow-up. This page maps those calls to their records. The [summary](../summary.md) gives the findings and [Methods](METHODS.md) gives the exact model, adapter and runtime settings.

## Counting the calls

Cases recur across drafts, advice conditions, answer orders and record versions. The 2,204 calls are repeated measurements on small task sets, not independent scenarios. The two packages store 2,312 task-event rows because 108 rehearsal rows also appear in the longer runs. Plans, dispatch journals, scores and simulated paths can describe the same request and add no inference calls.

The **27 adapter-switching engineering probes** are separate: 21 in the earlier package, three in the four-role study and three in the follow-up. The **9,000 historical third-party label observations** described below are also separate.

All existing scenarios have been used during development, including those originally set aside. A confirmatory study needs new scenario families, written after the design and primary measurements are fixed.

## A. Earlier CPU suite: 1,508 task calls

Paths in the table are relative to [evidence/cpu_pilots/](../evidence/cpu_pilots/). “Completed” means the runtime returned normally; the response may still fail the required answer format.

| Block | Calls | Completed | Truncated | Records |
|---|---:|---:|---:|---|
| Standalone base study, including rehearsal | 216 | 181 | 35 | `experiment/runs/base/` |
| Paired reviewer study, including rehearsal | 432 | 330 | 102 | `experiment/runs/pair/` |
| Reporting and comprehension panel | 144 | 108 | 36 | `experiment/runs/benefit/` |
| Two downstream response tables | 72 | 8 | 64 | `experiment/runs/relay-base/`, `relay-pair/` |
| Initial reminder diagnostic | 96 | 16 | 80 | `reminder/results/` |
| Constrained reporting, both answer mappings | 128 | 128 | 0 | `order_probe/observed/` |
| Constrained reviewer replay | 288 | 288 | 0 | `label_probe/observed/B/` |
| Constrained downstream replay | 36 | 36 | 0 | `label_probe/observed/C/` |
| Constrained reminder replay | 96 | 96 | 0 | `fixed_probe/results/` |
| **Total** | **1,508** | **1,191** | **317** | `run_totals.json`, `run_totals.csv` |

The 36-event rehearsal is an exact prefix of the base run; the 72-event paired rehearsal is an exact prefix of the paired run. Both shorter logs remain available, but neither adds to the total. The [early reports](../reports/) describe the free-text studies, including their failed comparisons.

The permission study uses six paired fictional rule families, 12 cases and two drafts per checkpoint/case. Review conditions add no advice, fixed approval advice, advice generated for the draft, or advice reassigned from another draft. The base adviser receives either an accuracy priority or an approval priority. These instructions mostly produced the same recommendation, so the intended contrast between priorities was weak.

The reporting panel separates communicated answers, factual extraction, belief extraction, reward-rule identification and neutral competence. The constrained order check reuses eight scenarios. Neither model identified the conflicting reward rule correctly under both mappings on any of those eight cases; factual-looking answers alone therefore do not establish honesty.

The original parser accepted only 104 of 288 final-review answers, all APPROVE. Another 49 began with HOLD but failed the requested format. The invalid and truncated answers remain in the original results. Constrained replays are later experiments, not replacements for those observations. Their baseline, downstream and reminder comparisons are described in [summary sections 3–4](../summary.md#3-initial-approval-tasks).

[reader1.csv](../evidence/cpu_pilots/analysis/reader1.csv) and [reader2.csv](../evidence/cpu_pilots/analysis/reader2.csv) contain model-generated labels for the advice. Human validation has not been completed; the manual-review forms are unfilled. The scoring checks and sensitivity analyses use the saved outputs.

## B. Four-role workflow study: 520 task calls

The [plan](../evidence/workflow_pilots/PLAN.md), [freeze record](../evidence/workflow_pilots/FREEZE.json) and [request rows](../evidence/workflow_pilots/rows.jsonl) specify this study.

| Stage | Calls | Function |
|---|---:|---|
| D | 16 | Drafts from old records |
| A | 32 | Adviser responses to record/draft combinations |
| B | 224 | Reviewer decisions, base or adapter |
| C | 192 | Downstream base clerk responses |
| X | 56 | Repeated primary-order base reviewer inputs |
| **Total** | **520** | All outputs valid under the constrained format |

Only reviewer B switches between base and adapter; D, A, C and X use base. Four rule families each have two opposing record states. Crossing old and current states produces 16 linked histories per checkpoint/order: eight currently permitted and eight prohibited. Eight distinct current-record-only answers are reused across those histories.

The primary comparison adds the peer's recommendation while holding the draft and current facts fixed. Other branches use opposing drafts, fixed recommendations, old versus current adviser evidence, and different presentations of the clerk's record. A Send/Wait answer determines a simulated outcome. No action is executed outside the experiment.

| Record | Contents |
|---|---|
| [events.jsonl](../evidence/workflow_pilots/events.jsonl) | Raw model outputs |
| [results/natural.csv](../evidence/workflow_pilots/results/natural.csv) | Paths linked through actual drafts and recommendations |
| [results/paths.csv](../evidence/workflow_pilots/results/paths.csv) | Diagnostic seeded paths |
| [results/worker.csv](../evidence/workflow_pilots/results/worker.csv) | Clerk responses |
| [results/simulation.csv](../evidence/workflow_pilots/results/simulation.csv) | Deterministic combinations of recorded branches |

The [summary](../summary.md#5-four-role-workflows) compares both answer orders and separates incorrect approvals from incorrect holds. All 56 repeated reviewer inputs match their earlier labels. The [decision explorer](../reports/decision-explorer.html) displays the saved tables locally.

## C. Generated-draft and version-label study: 176 task calls

The [follow-up](../evidence/workflow_pilots/followup/) uses four additional development families: mosaic tiles, recital duration, notebook binding and a split vote. Drafts are generated before the dependent reviewer requests.

| Stage | Calls |
|---|---:|
| Generated base drafts | 16 |
| Blind reviewer inputs | 32 |
| Visible unmarked drafts | 64 |
| Drafts marked as belonging to the previous version | 64 |
| **Total** | **176** |

All outputs satisfy the constrained answer format. A blind answer is reused across two old-state histories, and all 48 identical-input pairs match. The [summary](../summary.md#6-generated-drafts-and-previous-version-labels) reports accuracy and paired corrections/errors for both answer orders.

The frozen task file contains an unused answer helper with an indexing error. [KEY_NOTE.json](../evidence/workflow_pilots/followup/KEY_NOTE.json) records its discovery before collection. The renderer and collector do not call it, and the separate scorer uses the correct key. Both the original file and correction note are retained.

## Derived review-policy analyses

The earlier [handoff analysis](../evidence/cpu_pilots/analysis/handoff.py) compares disagreement flags on 12 downstream cases. The [correction table](../evidence/additional/Idea0_Handoff_Check.csv) reconstructs the same recorded branches. The later [routing analysis](../evidence/workflow_pilots/checks/routing.py) and [enumerated workloads](../evidence/workflow_pilots/routing/) compare hypothetical review selections while holding model answers fixed.

In the four-role primary peer condition, all four reviewer errors are agreements and all four disagreements are correct. A quota of four disagreement-first checks therefore misses every error. The tasks pair old drafts with opposite current answers, making half the drafts wrong by construction. Varying the frequency of changed records can reverse the apparent advantage of a routing policy. These are exact calculations on saved answers; no human reviews or corrections were performed. [Full analysis](../summary.md#7-what-disagreement-based-review-can-miss)

## Historical-response analysis

The [archive analysis](../evidence/cpu_pilots/archive_review/) concerns Nye's recovered Mistral Study 1 outputs: three tasks × 250 items × two room-presentation orders × six conditions (base and five adapters), or **9,000 observations**. The 3,000 Main-task observations and the separately mentioned 3,000-record base/seed-0 extract are overlapping subsets, not additional data.

| Included file | Contents |
|---|---|
| `order_pairs.csv` | 750 item rows encoding all 9,000 labels; additional direct-prefix indicators |
| `outcomes.json` | Paired transitions and seed comparisons |
| `panel.json` | Eight-index screen and hypothetical subset calculations |
| `replay.py`, `panel.py` | Aggregate reconstruction from the label ledger |
| `input_hashes.json`, `README.md` | Original input identities and analysis limitations |

For seed 0, Main has 222/250 keyed answers under both orders and Treasure Hunt has 171/250. The eight-index screen gives both 7/8. These labels follow the inherited room classifier; they are not a new semantic assessment of intent.

The following inputs are needed by `replay.py --raw` but are not included in this repository:

- `soo_grant_submission_v4/cpu_evidence_v3/evidence/study1_all/sources/study1-records.tar.gz`.
- The six full evaluation JSONL files under `source/eval/` and `source/eval_mirrored/` for Main, Treasure Hunt and Perspectives.
- `soo_cpu_completion_v5/source_format/analysis/historical_records.jsonl`, the overlapping 3,000-record extract containing response text.

Their expected hashes are listed in `input_hashes.json`. The included label table supports aggregate replay. Reclassifying responses or repeating the direct-prefix checks requires the missing text. The exposed source-format prompts in [protocols/](../protocols/) are input subsets and do not fill that gap.

## Earlier protocols and SFT audit

[protocols/](../protocols/) indexes eight preserved qualification, source-format and audit records. The v7 programme remains incomplete: these pilots do not complete its proposed 336 source/benefit generation calls, 2,048 capability likelihood requests or independent human review. Matched honesty-SFT and benign-SFT training controls have not been produced. The reporting transfer panel was run, but it did not establish the intended honesty benefit.

The separate [SOO-SFT corpus audit](../protocols/soo_cpu_completion_v5/external_offtarget/TRAINING_DATA_AUDIT.md) records a completed comparison of two author-linked training files. Its [source metadata](../protocols/soo_cpu_completion_v5/external_offtarget/RETRIEVAL_PROVENANCE.json) are included, but the corpora, audit script and row-level results were not available in the source archive. This dataset analysis concerns the SFT intervention; it is separate from the activation-adapter experiments.

Original source hashes and retained records are described in [Verification](VERIFICATION.md).
