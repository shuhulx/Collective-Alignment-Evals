# Collective Alignment Evals

**Shuhul Razdan** · Preliminary research

Does an alignment intervention that helps a model on its own also help when models work together? I started with independent review: will a model check the current facts after seeing another model's answer? These CPU pilots compare quantized Mistral-7B-Instruct-v0.2 with the same model using a public self–other overlap (SOO) adapter. The reviewer always sees the current facts and may also see an earlier decision and a peer recommendation.

[SOO was proposed](https://arxiv.org/abs/2412.16325) to reduce deception by making a model's representations of itself and others more similar. Could such a change affect a reviewer's willingness to question a peer, or its ability to correct a mistake? The [broader research direction](research/collective_safety.md) is to understand how individual alignment interventions affect collective safety.

**Research note:** [Peer advice, independent review and collective safety](summary.md).

## Main findings

In one experiment, both reviewers answered all 16 linked histories correctly when only the facts were visible (Yes-first answer order). With an earlier decision and peer advice, both scored 12/16, but they made different mistakes. The base model incorrectly approved one prohibited request and withheld three legitimate requests; the SOO adapter incorrectly approved three and withheld one.

![Incorrect approvals and holds with facts alone, an earlier draft, and peer advice, in both answer orders](figures/reviewer_errors.svg)

The difference in incorrect approvals was already present with the draft alone. Adding peer advice corrected one base decision and introduced one adapter error. Reversing the answer order changed the comparison: the adapter made two additional incorrect approvals after seeing the recommendation. [Full results](summary.md#5-four-role-workflows)

The same presentation sensitivity affected downstream decisions: reversing answer order changed **35 of 96 matched responses**. Another analysis found that inspecting disagreements first could miss errors on which both models agreed. [Review selection](summary.md#7-what-disagreement-based-review-can-miss)

The three studies contain **2,204 model-task calls**: 1,508 in the earlier CPU suite, 520 in the four-role workflow study and 176 in the generated-draft follow-up. Cases recur across conditions and answer orders, so these calls are not independent scenarios.

These pilots did not establish an honesty improvement or a collective safety effect specific to SOO. They use one quantized base model and one adapter, without matched training controls or independent human validation. The workflows are short sequences of fictional decisions. The earlier free-text runs also had 317 truncated responses. Those outputs and the unsuccessful comparisons are included in the [summary](summary.md) and [experiment inventory](docs/EXPERIMENTS.md).

## Why this matters

If an alignment update improves a model in isolation, does it also preserve the value of an independent second opinion? The pilots provide a starting point for comparing review with the facts alone, fixed peer advice and, in future work, a genuinely interactive collaborator. The intended outcome is a reusable evaluation that helps developers decide when to require independent review and when an interactive test adds evidence beyond a simpler static test.

The [research context](summary.md#1-motivation) explains the connection to SOO and related work. [Implications and next steps](summary.md#9-implications-and-next-steps) discusses independent review, evaluation coverage and the additional comparisons needed to establish generality.

## Check the results

Clone this repository or download its source archive, then run the following from the repository root with Python 3.11 or later:

```bash
python3 scripts/verify_evidence.py
python3 -m unittest discover -s tests -v
```

These commands verify the evidence and recompute the reported JSON results from saved responses. They do not rerun model inference or require model weights. [Reproduction instructions](docs/REPRODUCE.md)

## Files and methods

| Path | Contents |
|---|---|
| [summary.md](summary.md) | Experiments, findings and interpretation |
| [docs/METHODS.md](docs/METHODS.md) | Model settings, comparisons, scoring and limitations |
| [docs/RESULTS.md](docs/RESULTS.md) | Raw-output fields, result tables and figures |
| [docs/RESEARCH_CONTEXT.md](docs/RESEARCH_CONTEXT.md) | Research questions and related work |
| [reports/](reports/) | Detailed pilot reports and [decision explorer](reports/decision-explorer.html) (download and open locally) |
| [evidence/](evidence/) | Prompts, outputs, scores and experimental scripts |
| [protocols/](protocols/) | Earlier qualification plans and audits |
| [docs/VERIFICATION.md](docs/VERIFICATION.md) | Reconstructed results and evidence integrity |
| [scripts/](scripts/) and [tests/](tests/) | Offline verification, explorer build and regression tests |

## Models and sources

The experiments use Mistral-7B-Instruct-v0.2 and the public Arkonyx SOO adapter from Nye's replication. See [Third-party sources](THIRD_PARTY_NOTICES.md) for model, adapter, runtime and historical data attribution. Citation metadata is in [CITATION.cff](CITATION.cff).
