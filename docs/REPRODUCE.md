# Reproduction

Start with the saved-response checks. They rebuild the reported results without running a model or downloading anything.

## 1. Check the evidence and results

From the repository root, with Python **3.11 or later**:

```bash
python3 scripts/verify_evidence.py
python3 -m unittest discover -s tests -v
python3 scripts/build_explorer.py --check
```

All three commands use the standard library. Run without `-O`: the earlier reconstruction contains assertions, and the verifier refuses to run with those checks disabled.

The main verifier checks source hashes, rebuilds both result summaries and compares them with the committed JSON files. It also checks local documentation links, including the Markdown headings and HTML anchors used here. Missing files, changed source data, different results or broken links cause a failure. Source hashes are checked again after analysis to catch accidental writes.

The third command separately checks the explorer's generated HTML. Figure consistency is checked by the optional regeneration described below.

By default, recomputed JSON files use a temporary directory. To retain them:

```bash
python3 scripts/verify_evidence.py --output-dir /tmp/collective-safety-recomputed
```

This writes `earlier.json`, `latest.json` and `verification.json`. The output directory must be separate from `evidence/` and the committed reference results. All three destinations are checked before writing; symlinks, hard links and nonregular files are rejected. The command also works when called by absolute path from another working directory.

The [regression tests](../tests/test_evidence.py) run on temporary copies. They check that corrupted files, rewritten manifests, missing references, inconsistent records and unsafe output paths are caught.

## 2. Find the inputs

| Location | Contents |
|---|---|
| [evidence/cpu_pilots](../evidence/cpu_pilots/) | Earlier 1,508-call suite, raw outputs and original code |
| [evidence/workflow_pilots](../evidence/workflow_pilots/) | Four-role 520-call study and 176-call follow-up |
| [analysis/verify_earlier.py](../analysis/verify_earlier.py) | Reconstruction of earlier call counts, scoring and follow-ups |
| [analysis/verify_latest.py](../analysis/verify_latest.py) | Reconstruction of later histories, answer-order comparisons and review routing |
| [results/earlier.json](../results/earlier.json), [results/latest.json](../results/latest.json) | Committed reference results |
| [provenance/source_selection.json](../provenance/source_selection.json) | Omitted presentation files and their original hashes |
| [provenance/archive_sources.json](../provenance/archive_sources.json) | Sources for the additional protocol and historical-analysis records |

Both original `SHA256SUMS.txt` files are unchanged. The verifier pins their hashes, the twelve omitted presentation files and the nine additional scientific records. Every retained file must match the original manifest; extra files inside an evidence package also cause a failure. The source-selection files explain what was omitted and why.

The analysis modules read JSONL and CSV directly; they do not import the archived inference runners. All **317 truncated responses** remain in the workload count. Runtime completion and valid answer format are checked separately. The 108 rehearsal rows already contained in longer runs, 27 engineering probes and historical third-party responses are excluded from the 2,204 task-call total.

For the later studies, the checks cover planned IDs, dispatch records, prompt hashes, adapter scales, runtime receipts and paired inputs. Linked paths reuse recorded responses; they are not independent autonomous team episodes. Review-routing estimates describe hypothetical selections from saved decisions, not completed human reviews.

## 3. Rebuild the explorer

```bash
python3 scripts/build_explorer.py
```

The [wrapper](../scripts/build_explorer.py) rebuilds [decision-explorer.html](../reports/decision-explorer.html) from all 520 four-role responses. It verifies the frozen builder's hash, uses its original data checks and changes only the page title, heading and footer. The embedded prompts, responses and calculations are preserved. Its only output is the HTML file under `reports/`; `--check` compares without writing.

Download the HTML and open it locally. The page needs JavaScript but no connection. GitHub's file view displays the source rather than running the explorer.

The [earlier Markdown reports](../reports/earlier/) are edited write-ups of the recorded runs. The verifier rebuilds their numerical results from the saved responses; the prose is maintained separately. The archived report generators retain their original wording and output paths.

## 4. Optional figure regeneration

The three committed SVGs can be viewed directly. To regenerate them, install the pinned plotting dependency:

```bash
python3 -m pip install -r requirements-figures.txt
python3 analysis/make_figures.py
```

This reads `results/latest.json` and writes three SVGs plus their CSV tables. Each table identifies its source keys. The routing table keeps exact fractions alongside decimals. SVG metadata includes the input JSON hash, with fixed IDs and no creation date for repeatable output.

| Figure | Data table |
|---|---|
| [Reviewer errors](../figures/reviewer_errors.svg) | [reviewer_errors.csv](../results/tables/reviewer_errors.csv) |
| [Draft visibility](../figures/draft_visibility.svg) | [draft_visibility.csv](../results/tables/draft_visibility.csv) |
| [Review routing](../figures/review_routing.svg) | [review_routing.csv](../results/tables/review_routing.csv) |

For PNG previews outside the repository:

```bash
python3 analysis/make_figures.py --preview-dir /tmp/collective-safety-figure-previews
```

## Repeating model inference

Model weights and the llama.cpp binary are not included. The original runners record the experimental code, including old machine paths; they are not a ready-to-run installation. A new run needs the [recorded artifacts and settings](METHODS.md#1-models-and-runtime) and a separate output directory.

The existing cases have all been used during development, including those originally set aside. Rerunning them checks reproducibility; confirmation needs new cases. See [Verification](VERIFICATION.md) for the scope of the offline checks.
