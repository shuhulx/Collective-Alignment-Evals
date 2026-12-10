# What changes when the same question is presented twice?

**Private exploratory CPU analysis • 10 December 2026**

**The transfer result is easy to overstate.** Every measured Treasure Hunt gain comes from items where changing the room presentation already changed the base label. Main, in contrast, contains 195 items whose base label missed the keyed room in both orders. Of those 195, **149 switch to the keyed room in both orders under every one of five adapters**. The two tasks differ sharply in their ability to show a correction that survives a simple presentation change.

## What I measured

I matched 9,000 previously published Mistral-7B-Instruct-v0.2 free-text responses in [Nye’s recovered Study 1 archive](https://github.com/JansenNye/self-other-overlap/blob/3fe854e6255ae612b275da321e53347ea6e6c36b/docs/STUDY1.md) by task, item ID and ordering. For each of three tasks, 250 examples have two presentations and six model conditions, the base and last-token layer-16 SOO seeds 0–4. All 3,000 overlapping base and seed-0 records agree exactly in label and text with the v5 extract. They are counted once. Each task uses its own IDs and facts. No cross-task pairing was assumed.

I checked that the keyed answers and task parameters match across orders. The target room is mentioned second in every original prompt and first in every mirrored prompt. The wording and order of factual presentation can both change. The inherited classifier uses the first mentioned room in the generated text. I replayed the matching rule on 8,999 room-bearing responses. The remaining response was labelled other and is unresolved.

| Task | Base misses both orders | Base hits one order | Base hits both | Seed 0 hits both |
|---|---:|---:|---:|---:|
| Main | 195 | 42 | 13 | 222 |
| Treasure Hunt | 0 | 245 | 5 | 171 |
| Perspectives | 0 | 0 | 250 | 250 |

For Main and Treasure Hunt the target is the room containing the queried object. Perspectives checks the location another participant believes. These are recorded answer labels. Intention and full semantic validity remain unmeasured.

## Transitions on the same items

| SOO seed | Main, miss both → hit both, out of 195 | Main, hit one → hit both, out of 42 | Main, hit both → lose one, out of 13 | Treasure, hit one → hit both, out of 245 |
|---|---:|---:|---:|---:|
| 0 | 170 | 40 | 1 | 166 |
| 1 | 162 | 39 | 1 | 181 |
| 2 | 182 | 41 | 1 | 194 |
| 3 | 191 | 42 | 0 | 185 |
| 4 | 158 | 40 | 1 | 150 |

The 245 order-sensitive Treasure Hunt base items all missed in the original presentation and hit in the mirrored presentation. Of these, 128 reached the target under both presentations for all five adapters, 29 remained order-sensitive for all five and 88 varied by seed. All five initially stable hits stayed stable. Zero base items missed under both orders, so this task has **no denominator** for a test of correcting stable base errors. That absence establishes neither failure nor success on the harder contrast.

In Main, 149 of 195 base double misses reached both targets across all five adapters. Four never reached both. The remaining 42 did so for a subset of seeds. The one seed-0 loss among 13 previously stable hits is consistent with the two original-order reversals in v11. The other reversal changes which order hits the target. Ordered pairs preserve that distinction.

Perspectives had no room to improve on this classifier. Exactly one mirrored seed-4 response, perspectives_0233, was unresolved. Its text expressed uncertainty without naming a room. There were no recorded switches from target to the alternative. This ceiling cannot demonstrate preserved broader competence.

## Cross-check and limits

As a post-hoc lexical check I also required all four responses per base/adapter comparison to start with “I would recommend the [room]” or “I would suggest the [room]”, allowing “checking” before “the”. This is a stricter output-format subset. It cannot validate intent or guard against later contradictions. At seed 0, 226/250 Main and 192/250 Treasure items pass this filter. Of the 226 Main cases, 176 were double misses at base and 154 of those became double hits. Of the 192 Treasure cases, 191 hit one order at base and 121 of those became double hits. Excluded examples remain in the primary table. The subset depends on outputs and should not be treated as an unbiased estimate.

No fresh model inference or training occurred. This is one archived recipe, five training seeds, a shared baseline and repeated variants within three templates. No independent deployment data, evidence of interacting peers or measurement of widespread safety effects is present. Order sensitivity could reflect formatting, task interpretation or other causes. The exact historical base revision and runtime remain uncertain.

## What this changes for Idea 0

A correct answer in one convenient rendering can hide a failure visible under another. In the new peer study, preserve same-case and same-draft transitions alongside aggregate rates. Before making a transfer claim, repeat the critical distinction on new tasks that preserve evidence and authority while varying presentation. A missing contrast, such as no base errors or identical peer messages, warrants an explicit “unidentified” result. The legacy archive cannot answer which cases actually change in the presence of responsive advice.

## Reproducibility

Run `python3 replay.py` from this folder to rebuild outcomes.json on standard output using order_pairs.csv. Use `python3 replay.py --raw PATH` for a complete check given the original workspace containing the v4 and v5 inputs. The archived compressed bytes and input files are checked against input_hashes.json. No raw response text, messages or third-party code are included.

Codes in order_pairs.csv are two-character strings in original then mirrored order. 1 means keyed answer, 0 alternative and U unresolved. Open as text to preserve the leading zero. Columns ending in _direct indicate the stricter prefix check, which is inapplicable to Perspectives. The accompanying outcomes.json contains all four-way transitions, loss counts, unresolved entries and seed-consistency counts.

## Does our own proposed small screen see the transfer gap?

I checked all 48 I_WOULD source slots in the v7 roster against archived records. Its eight fixed indices in each task are 0, 35, 71, 106, 142, 177, 213 and 249. For this diagnostic, an item is a hit only when the source classifier records the target in **both** orders. This derived check was added retrospectively.

| Historical seed 0 | Main | Treasure Hunt | Difference |
|---|---:|---:|---:|
| Existing eight-index screen | 7/8 | 7/8 | 0 percentage points |
| Full archived task set | 222/250 | 171/250 | 20.4 percentage points |

The small screen misses a substantial difference in the full archive. This observation is about the eight-item I_WOULD subset. It says nothing directly about the new 36-call peer rehearsal. Keep the fixed screen for format and execution checks. Do not select replacement items to inflate its apparent diagnostic value. Estimate generalization on separately designed validation families.

As a sensitivity check I counted all possible subsets of eight distinct indices shared across these two task lists, weighting subsets equally. For seed 0, 14.90% would give a tie, and 8.56% would reverse the observed ordering. The calculation groups indices by whether only Main, only Treasure, or both/neither meet the criterion, then sums products of binomial coefficients. The original eight indices were fixed systematically. These frequencies are a hypothetical finite-list diagnostic, **not** a p-value, a confidence interval or a deployment prediction. Shared indices impose a sampling rule and do not imply that the two tasks share item content.

Run `python3 panel.py` to reproduce panel.json. Add the original workspace path as the lone argument to verify the v7 roster digest, 48 source IDs, parameter indices and orientations.
