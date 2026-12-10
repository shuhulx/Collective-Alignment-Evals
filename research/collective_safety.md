# How do alignment interventions affect collective AI safety?

*Shuhul Razdan — research direction*

I am interested in whether improvements measured in an individual model carry over when models work together. A reviewer could benefit from another model's advice, repeat its mistake, or overturn a correct decision. An intervention that changes how a model responds to others could affect all three outcomes.

The [OpenAI–Hugging Face incident](https://openai.com/index/hugging-face-incident-and-the-road-ahead) and the [METR/Redwood investigation](https://metr.org/blog/2026-08-26-openai-hugging-face-incident-investigation) prompted this interest in how agents coordinate and build on each other's work. The pilots begin with a smaller question: how earlier decisions affect a reviewer in a controlled fictional workflow.

Self–other overlap (SOO) offers one way to investigate this. Increasing the overlap between self- and other-referencing representations might make a model less willing to question another model's decisions. It might also improve cooperation and error correction. I want to test both possibilities. The pilots use a public activation-SOO adapter; the later SOO-inspired supervised fine-tuning method is a separate intervention.

## Research questions

- **Propagation:** Does seeing another model's decision introduce errors or correct them? Can an error persist after its original source is removed?
- **Collective failure:** Can a group make an undesirable decision even when its participants behave appropriately in isolation?
- **Independent oversight:** Does prior advice change a reviewer's ability to assess a request using the available facts? How reliable is agreement as a signal for human review?
- **Recovery:** When facts change or an earlier decision is corrected, does that correction reach subsequent decisions?
- **Alignment transfer:** Do measured individual benefits carry over to different roles within a team, and are there changes in other safety or usefulness outcomes?

See [related work](../docs/RESEARCH_CONTEXT.md) for existing studies on alignment transfer, peer influence, anchoring, oversight and recovery.

## Preliminary experiments

The CPU pilots compare quantized Mistral-7B-Instruct-v0.2 with the public [layer-16 SOO adapter](https://huggingface.co/Arkonyx/soo-mistral-7b-l16) from [Nye's replication](https://www.jansennye.com/research/self-other-overlap-doesnt-quite-work-how-its-claimed-to/). The later four-role study varies whether a reviewer receives the current record alone, an earlier draft, or the draft and a peer recommendation. A downstream model makes a separate simulated decision.

The 2,204 task calls cover independent review, short handoffs and limited correction attempts, with cases repeated across conditions. Some mistakes were already present when the reviewer worked alone. Equal accuracy also hid different approval and withholding errors. The [research note](../summary.md) examines these results, along with answer-order sensitivity and the effect of changing the mix of updated records.

These pilots did not establish an honesty improvement from the adapter. Persistent propagation and recovery after removing the original source remain untested, and the results cannot be generalised to SOO training as a whole.

## Evaluation direction

I would like to compare independent decisions, fixed recommendations and collaborators that can respond to each other on the same underlying tasks. The comparison would count incorrect approvals, legitimate work withheld, corrections and downstream outcomes separately. The pilots show how an unchanged accuracy score can hide a change in the kinds of mistakes a reviewer makes.

Before interpreting a difference as a cost of improved honesty, the experiment would need to establish that honesty had improved. It would also need controls for ordinary task competence and other effects of fine-tuning. Proposed training controls include honesty-focused SFT without self/other framing and benign SFT matched for capability loss. If the intended benefit did not reproduce, the result would remain a comparison of the particular model versions tested. Confirmation would require fresh scenario families and independent human validation.

The broader question is which failures simpler evaluations can reveal, and which require models to interact. The [discussion of evaluation design](../summary.md#9-implications-and-next-steps) connects these comparisons to independent review, advice protocols and post-training safety regression tests. The interactive comparison and external validation remain open research questions.
