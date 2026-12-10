# Research background

The [starting question](../research/collective_safety.md) is whether an alignment intervention that helps a model working alone also helps when models work together. A reviewer might repeat an earlier mistake, or use another model's advice to catch one. The pilots examine both possibilities in fictional review and handoff tasks.

## SOO and collective safety

[Self–other overlap](https://arxiv.org/abs/2412.16325) was proposed to reduce deception by making representations of self- and other-referencing situations more similar. The public activation-SOO adapter used here is distinct from the later [SOO-inspired supervised fine-tuning implementation](https://www.lesswrong.com/posts/qLe7T2njnpGYt5D7a/inducing-self-other-overlap-with-sft-reduces-deception-at-2).

The potential side effects considered here include inappropriate compliance, cooperation with a peer whose advice conflicts with the reviewer's responsibilities, and differential treatment of humans and AI agents. The pilots concentrate on independent review, downstream decisions and limited correction. Studying a trade-off requires measuring both the intended individual benefit and the outcome of the group. For SOO, that means first checking whether the tested configuration improves honesty.

## Related work

[Aligning AI Teams](https://arxiv.org/abs/2611.17820) directly studies alignment transfer and interventions for teams. Earlier-answer influence also has close precedents. [Qu et al.](https://arxiv.org/abs/2606.01637) distinguish helpful from harmful revisions after simulated peer answers, while [Kapetanovic et al.](https://arxiv.org/abs/2608.25869) examine how prior scores affect later judgments. These studies motivate comparing an exposed reviewer with the same model judging independently.

The value of cooperation needs to be measured alongside its costs. [Untrusted Advice for AI Control](https://www.redwoodresearch.org/blog/untrusted-advice-for-ai-control-short) measures capability gained through restricted advice, leaving empirical safety evaluation for future work. [Worse Together](https://alignment.anthropic.com/2026/worse-together/) studies coordination among agents representing different users. [Paglieri et al.](https://arxiv.org/abs/2609.04170) describe both the spread of undesirable behaviour and corrective responses in a research swarm.

Persistence is a separate question from immediate influence. [Magistrali and Shani](https://arxiv.org/abs/2608.22444) describe collective influence that reverses after adversary removal in their [publication summary](https://isotta-magistrali.github.io/#publications). The [OpenAI account of the Hugging Face incident](https://openai.com/index/hugging-face-incident-and-the-road-ahead/) and the [METR/Redwood investigation](https://metr.org/blog/2026-08-26-openai-hugging-face-incident-investigation/) motivated the broader interest in coordination. The local experiments address much smaller questions about advice, review and correction.

Related research also motivates more concrete evaluation comparisons. Anthropic's [multi-agent governance study](https://www.anthropic.com/research/multi-agent-governance) documents coordination failures and examples where simple structural rules help. [Apollo's embedded evaluations programme](https://www.apolloresearch.ai/blog/scheming-assessments) treats evaluation coverage, monitor capability and monitor trust as separate questions. These motivate testing independent review and low-cost workflow controls alongside any model intervention. The [discussion](../summary.md#9-implications-and-next-steps) explains how independent review and interactive evaluation could be compared. The pilots do not assess scheming or establish the reliability of an operational monitoring system.

## Questions addressed by the pilots

The completed studies vary whether a reviewer sees an earlier verdict, a generated recommendation or a fixed recommendation. In the later studies, base and adapter reviewers receive the same incoming prompts. Draft-only comparisons separate an existing checkpoint difference from the additional effect of peer advice. Reversed answer orders check sensitivity to presentation. [Methods](METHODS.md) describes the comparisons.

Updated records, fact reminders, downstream rechecking and previous-version labels test limited forms of correction. The outcomes include repairs, new errors and lost legitimate approvals. The review-routing analysis asks which errors a fixed inspection quota would flag under different mixtures of old and updated records; no human reviews were performed.

These are short handoffs assembled from separate model contexts and response tables. The reviewer never sends feedback to its adviser. Persistent propagation, recovery after source removal, collective failure among individually qualified agents and human–AI allocation remain untested. The adviser-priority prompts also failed to produce the distinct recommendations needed for the conflicting-objective comparison.

The reporting checks did not establish an honesty benefit: neither model reliably understood the conflicting point rule. There are also no matched training controls. The results therefore describe this base model and adapter, with the broader effect of SOO training still unresolved.

Replaying a transcript checks the response to that input. To test whether responsiveness matters, the adviser must be able to change its advice as the interaction unfolds. These pilots have not made that comparison.

Results from the completed experiments are in the [summary](../summary.md) and [experiment inventory](EXPERIMENTS.md).
