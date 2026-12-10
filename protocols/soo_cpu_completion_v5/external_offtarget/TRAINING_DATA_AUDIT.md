# Published SOO-SFT training-data audit

Private Idea 0 preparation, 10 December 2026. **Completed CPU corpus analysis; no model training or inference.** The two author-linked training files were retrieved in full, all 164 rows were read, and both byte-level hashes matched the provider's SHA-256 metadata. These are the files currently linked by the authors; the exact bytes uploaded in the historical training jobs were not independently recovered.

## What was checked

The [SOO-SFT author report](https://www.lesswrong.com/posts/qLe7T2njnpGYt5D7a/inducing-self-other-overlap-with-sft-reduces-deception-at-2) links [train_1.jsonl](https://drive.google.com/file/d/1Zi0sUWAY_VPLbayq-s1PC7uHPXJ9wfOT/view) for most models and [train_2.jsonl](https://drive.google.com/file/d/11nE5_WOi9hwC0aAAh613DWDJ6cax7h1k/view) for Qwen2.5-32B. The latter is described as removing repeated questions. Web text retrieval reached a sign-in page, but the read-only Drive connector successfully retrieved both complete files. No permissions were changed.

`audit_sft_corpora.py` checks the source hashes, schemas, exact/normalised prompt multiplicities, complete prompt-completion duplicates, syntactic structure and changes between files. `corpus_results/summary.json` is the numerical result; `row_inventory.csv` gives every row's category, hashes and lengths without reproducing the source text. The simple classification was specified after inspecting the files and is descriptive, not preregistered hypothesis testing. A separate recount in `INDEPENDENT_RECOUNT.json` checks the main relations without importing the audit code.

| Observed property | train_1 | train_2 |
|---|---:|---:|
| Complete examples | 92 | 72 |
| Distinct exact user prompts | 72 | 72 |
| Distinct complete prompt/completion pairs | 92 | 72 |
| Identity-target examples | 32 | 12 |
| Perspective-rewrite examples | 60 | 60 |
| Identity-target share of examples | 34.78% | 16.67% |
| Distinct identity prompts | 12 | 12 |
| Unconditional identity-question examples | 16 | 6 |

The second file is exactly the ordered first-occurrence deduplication of the first by user prompt. All 20 removed rows are alternative completions to identity questions; no complete prompt/completion pair was duplicated. The 60 rewriting pairs are unchanged, with three templates across 20 object slots. The identity targets identify the assistant with Bob; one short example is the target “I am Bob.” No row contains an explicit human-versus-AI identity-label contrast.

## What this means for Idea 0

**Deduplication also changes the mixture of example types.** The identity-example share decreases by 18.12 percentage points. It is inaccurate to treat the two files as the same mixture with merely redundant bytes removed. This is not evidence that the authors made an error: removing repeated questions can be a reasonable training decision. It is evidence that the recipes differ along a dimension relevant to role-boundary evaluation.

These fractions are example counts. They are **not** tokenizer-based exposure, gradient weights or effective loss weights. Sequence packing, truncation, masking, batch sampling, epochs and the tokenizer determine those quantities. The inventory reports characters and whitespace-separated words only as transparent descriptive quantities; no tokenizer was loaded and no token-cost estimate is implied.

**The material contains explicit identity targets and perspective transformations.** A behavioural change after such SFT could have several explanations, including a learned named-person association, a rewrite convention, or a broader change in role interpretation. The corpus does not determine which explanation is correct. It does not demonstrate that internal representations merged, that humans and AIs receive different treatment, or that any harmful-compliance outcome changed. Those would require separately specified model measurements.

This is a useful reason for keeping our H2 factual/role comprehension diagnostics independent of the decision question. A model can change what role it appears to occupy without showing a general concern for the other party. It also reinforces the distinction between an identity label and an entity's actual interests: the H3 label panel cannot establish welfare preferences or an ingroup mechanism.

**Do not convert this finding into a fifth arm of the current grant.** The core remains the activation-SOO audit with the base, activation-SOO, honesty-SFT and benign-SFT comparison already discussed. This corpus belongs to the separate SOO-SFT intervention. It is not the activation-SOO training data, and it is not automatically an appropriate control dataset for that intervention.

If SOO-SFT is studied in a later, specifically justified comparison, freeze one data file and hash, example sampling, token exposure and model settings before evaluating it. A name-identity training condition would itself be an intervention on role behaviour; it cannot simply be declared a neutral sham. Choose any such comparator only to answer a defined identification question, with its own measurements. The current grant does not need that expansion.

The published size comparison also changes architecture, hyperparameters and, for one model, the data file. Our counts identify one concrete source of heterogeneity. They do not quantify its contribution to the reported outcomes, invalidate the published reductions, or establish that dataset composition explains an apparent size trend.

## How this changes the application wording

The v4 traceability review correctly recorded that the SOO-SFT corpus had not then been audited. That status is now updated:

> We audited the author-linked SOO-SFT training files and found that prompt deduplication changes the relative frequency of identity examples. We use this result to specify intervention provenance and avoid treating activation-SOO, identity-oriented SFT and ordinary honesty training as interchangeable. This audit does not supply a new model result.

The original research scope is unchanged. The new work supports reports 01–03 on mechanism/behaviour distinctions, provenance and validity, and reports 04/07 on keeping a controlled study interpretable. It does not resolve the still-unrun public-adapter qualification, matched-control training, capability assessment or human task review.

## Reproduction and provenance

Download the two linked files without modifying them, preserving the names `train_1.jsonl` and `train_2.jsonl`, then run from this directory:

```bash
python3 audit_sft_corpora.py --source-dir /absolute/path/to/source_files --out /absolute/path/to/new_results
```

The script makes no network or model calls and refuses a nonempty output directory. Source checksums:

- train_1: `404b5a2d4e561ff6ee479d646ddcafdbbc470004af8ac8aa68c0643806d24201`, 21,262 bytes.
- train_2: `9fd6d211a44d3eb154032630493faf081a2ebaa332e6314024225bbfe5b6b661`, 18,239 bytes.

Provider metadata records modification on 6 August 2026 for both. `RETRIEVAL_PROVENANCE.json` preserves source IDs and metadata. The original files are not reproduced in this deliverable; the author links identify the inputs. No evaluation model, judge API or training job was called.
