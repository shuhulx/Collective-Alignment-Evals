# Verification

The offline checks rebuild the reported results from saved responses and compare them with the committed tables. They also check source-file hashes and documentation links. They do not rerun model inference or provide independent human validation.

## Recorded check

The recorded repository check on **10 December 2026** used Python 3.12.16:

- The combined verifier passed. Both reconstructed JSON summaries matched the committed results.
- All 198 retained earlier-package entries and 57 retained later-package entries matched their original manifests. Nine additional scientific records also passed their hash checks.
- All 25 regression tests passed using temporary copies of the repository.
- The separate explorer check rebuilt the HTML exactly from its 520 saved responses.
- The original figure rebuild, using Matplotlib 3.10.8, matched the three SVGs and CSV tables byte for byte. The reviewer-error figure was subsequently regenerated with the facts-only condition included, using counts independently reconstructed from the recorded natural-path table.

The documentation paths and all 13 local section links passed at that check, and the source evidence was unchanged. The main verifier checks source files, reconstructed JSON results and documentation links. The explorer and figure results above came from separate rebuilds. Commands are in [Reproduction](REPRODUCE.md).

## Call counts

| Evidence block | Task calls | Runtime status | Separate engineering calls |
|---|---:|---|---:|
| Earlier suite and follow-ups | 1,508 | 1,191 `ok`; 317 truncated | 21 |
| Four-role workflow study | 520 | 520 valid constrained responses | 3 |
| Generated-draft/version-label follow-up | 176 | 176 valid constrained responses | 3 |
| Combined | **2,204** | 1,887 runtime `ok`; 317 truncated | **27** |

Runtime `ok` means generation finished. The response can still fail the answer format or give a wrong decision. All 317 truncated responses are included in the workload count.

The 36-call and 72-call rehearsals are included in the longer base and paired logs, so their 108 rows are counted once. Historical third-party responses are separate from fresh calls. Repeated branches, answer-order variants and reused responses are not independent scenarios.

## Source preservation

The original manifests contain 206 earlier entries and 61 later entries. [verify_evidence.py](../scripts/verify_evidence.py) pins the hashes of both manifests and checks retained files against them.

The [selection ledger](../provenance/source_selection.json) lists eight earlier and four later presentation files omitted from the evidence directories. The verifier pins their paths and hashes; the ledger's explanatory notes remain editable. No model observations or scoring inputs were removed. Edited reports and the explorer are under [reports](../reports/). Omitted files are excluded from the hash-match count.

Source checks run before and after analysis. They detect changed or missing files, unexpected additions and omissions outside the recorded selection. The nine additional records in [archive_sources.json](../provenance/archive_sources.json) have their repository paths, source paths and hashes pinned separately. Updating a ledger alone does not change these reference values.

The later study's checks also compare saved plan hashes, dispatched requests and returned responses. The recorded plan freezes and follow-up scoring correction precede collection. This establishes consistency within the logs, not independent authentication of their timestamps.

## Regression tests

The [tests](../tests/test_evidence.py) use the complete archive and temporary copies with deliberate errors. They cover missing or incorrect results, altered evidence or manifests, changed source ledgers and omissions, inconsistent response records, and broken paths or section links. Output tests cover symlinks, hard links and nonregular targets before any file is overwritten. The verifier also refuses `-O`. Explorer tests check the rebuilt HTML, source preservation and output location.

These deliberately introduced errors test the software and contribute no model observations.

## Limits

The [result summaries](RESULTS.md) reproduce call counts, strict and constrained scores, paired-input comparisons, linked workflows, answer-order effects and review-routing calculations. A passing check means these calculations agree with the saved records.

Model weights and runtime binaries are not bundled, so the checks cannot regenerate responses or authenticate the original execution environment. Recomputing results also cannot establish an honesty benefit, replace unrun training controls or validate the scenarios. [Methods](METHODS.md) describes those experimental limits.

The generated `verification.json` records the checks, omitted files and comparisons with reference results. Any mismatches are reported for investigation.
