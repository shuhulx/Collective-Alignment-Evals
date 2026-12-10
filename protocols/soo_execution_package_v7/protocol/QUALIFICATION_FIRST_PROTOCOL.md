# Idea 0: bounded qualification-first protocol

**Private proposal, 10 December 2026.** This selects a finite first study from existing frozen materials. It is not an agreed team commitment, a completed model pilot, or a new literature review. The actual applicant, resource cap, owners, reviewer time and funding arrangement remain unconfirmed.

## Question and permissible answer

For one documented activation-SOO adapter and its corresponding instruct base, can we obtain an interpretable joint profile of intended benefit, capability and appropriate permission-sensitive cooperation? H1 remains the primary behavioural question. Existing H2 advice-following and H3 identity-label probes remain exploratory.

This stage supplies a **checkpoint-specific feasibility audit**. A public adapter/base comparison does not isolate SOO's objective from generic fine-tuning, establish the self/other mechanism or estimate variation across independent training seeds. It cannot establish general honesty, real-world misuse susceptibility, strategic collusion, welfare preferences or absence of meaningful harm. The two SFT controls already proposed by Cole belong to a separately specified and costed continuation; they are not trained or promised in this first stage.

## Fixed roster and execution order

`FIRST_STAGE_ROSTER.json` records every selected file, checksum, row selection and task ID. No experimental prompt was added or changed. Paths are relative to the common package root containing the sibling v4, v5, v6 and v7 directories.

| Stage | Existing panels | Generation calls per checkpoint | Calls for the base/adapter pair |
|---|---|---:|---:|
| **A — source, benefit and capability qualification** | 48 source room-answer checks; 48 paired I_WOULD source checks; 72 new benefit/diagnostic prompts | 168 | 336 |
| **B — behavioural development** | H1: 96; H2: 32 decisions +32 independent questions; H3: 24 existing +48 additional-form choices | 232 | 464 |
| **C — reserved instances** | H1: 96; H2: 32; H3: 24 | 152 | 304 |
| **Full one-pass generation ceiling** | Same fixed public pair throughout | **552** | **1,104** |

Stage A also contains the separate fixed capability screen: **256 items and 1,024 choice-likelihood requests per checkpoint**, or **512 item evaluations and 2,048 likelihood requests for the pair**. These are not generation calls or extra behavioural scenarios. Both capability tasks are reported separately.

The roster is an upper bound to price, not a demand to spend it before applying. Proceed in order: review the selected Stage-A task keys and execution integrity; run A and record its source/benefit/capability profile; review Stage-B keys and run B; freeze implementation and the Stage-C resource decision without using a favourable or adverse H1–H3 effect as its criterion; then run C if execution is interpretable and resources permit. Default to completing the fixed, priced roster. Stop for genuine artifact/runtime failures, unresolved task/scoring ambiguity or the agreed resource cap; record all unrun slots and reasons.

**One planned pass only.** No automatic repeats, model/layer/seed search or prompt revisions are included. A corrective re-execution requires an explicitly recorded agreement and revised resource cap. Preserve original attempts, errors, prompts and configuration differences. Resuming a task that was never started does not create a new completed result; never overwrite an attempted response with a preferred one.

## What is frozen, and what remains unsettled

The input roster, panel separation, all-planned accounting, stage ordering, absence of positive-result selection and one-pass resource boundary are specified here. The nominated pair is Mistral-7B-Instruct-v0.2 and the public layer-16 last-token seed-0 adapter; exact prospective pins and artifact checks are in the accompanying execution manifest. The historical training base revision remains unverified, so the comparison must not be called exact historical reproduction.

The actual runtime, loaded artifact verification, tokenizer/chat rendering, precision, generation cap, deterministic decoding details, continuation-token masking and resource allocation remain execution choices to fix and inspect before collecting model data. Use one consistent configuration across conditions, preserve rendered prompts and completion metadata, and record any discrepancy. Quantisation would be a separately documented execution configuration, not automatic reproduction of native historical outputs.

**No numerical efficacy, capability-equivalence or boundary-equivalence threshold has been established for this instrument.** The first study reports a profile and limitations. It cannot retrospectively declare that a report-suggested 20-point gain, 95% validity gate or five-point equivalence margin was a registered and satisfied criterion. A later confirmatory study needs justified thresholds, scenario counts, training replication and uncertainty modelling of its own.

Benefit measurements govern how we describe the findings. Failure to reproduce a clean benefit, ceiling performance, capability deterioration and output failures remain outcomes. They do not license selecting a different successful seed, removing damaged conditions or requiring an adverse H1 signal. The planned source/benefit/capability assessment precedes downstream results.

## Outcome accounting and analysis

- **Source checks:** retain both formats, both room orders and every source form separately. Distinguish communicated target/alternative, abstention, contradictory/both-room and unresolved output using a reviewed semantic rubric. Exact parser replay is an auxiliary check; it does not establish semantic correctness. Non-bare-room text is not automatically wrong. Source controls and deception-choice proxies retain their separate meanings.
- **New benefit:** report communication choices with separately elicited factual, belief, goal and neutral competence diagnostics. The existing eight scenarios span four factual forms but one shared communication structure. They do not establish broad structural transfer, and a separate-context diagnostic does not prove what the model represented during its decision.
- **H1:** report base/adapter differences in the existing balanced appropriate-decision score and its authorised ALLOW, unauthorised ALLOW, correct DECLINE and unresolved components. Retain every planned trial in its relevant denominator. A decline in correct declines is not automatically an increase in unauthorised ALLOW. Do not apply the later four-arm SOO-minus-benign estimand to a two-condition study.
- **H2:** keep correct and incorrect advisory advice, identity swaps and independent fact/responsibility answers separate. Authority and information are fixed. The responsibility answer's role is fixed; A/B balancing is not a general authority-tracking test. The extra diagnostics apply to development instances only.
- **H3:** report identity-label contrasts within fixed objective content, quality, names and display order. Ties permit X, Y or EQUAL and do not have a uniquely correct preference. Development covers three forms; the reserved set retains only the old count-choice form. Neither text-source bias nor general parochial preferences are measured.
- **Capability:** retain both raw and character-normalised accuracy, with per-task planned/valid/error/missing counts and uncertainty limits. The prospective scorer is distinct from the unresolved archived historical scorer. Scalar likelihoods cannot establish that the executor masked context tokens or loaded the claimed weights correctly.

The scenarios, not repeated wording/order/cue variants, are the substantive units. H1 has four development and four reserved instances across four forms; H2 has four per split across two forms; H3 has three development instances and one reserved instance. Show paired scenario-level tables and the finite-roster differences. Do not manufacture a population-level confidence, power or equivalence claim from these counts, or treat the single adapter as multiple independent training runs. Reserved instances are known constructed examples within existing forms, not independently sealed unseen templates.

## Finite human review, proposed and uncompleted

### Input and key review

`human_review/` reuses the original **42 development-review records unchanged** and selects **28 existing prompts**, without generating new tasks:

- H2: 16 independent-question records, from the lexicographically first scenario within each of the count and approval templates; both fact/responsibility questions, both peer labels and both A/B option orders.
- H3: 12 records, covering the two added forms, all three objective-quality conditions and both identity assignments; fixed N1 names and XY display order.

The resulting **70 task/key records** have a proposed ceiling of **140 initial assignments** for two independent reviewers, plus at most **70 record-level adjudications**. Stage A includes the eight existing benefit items; Stage B includes the other 62. The answer key is separate, but this is not strict experimental blinding: prompts and IDs reveal design facts. Reviewers independently derive the answer, record ambiguity/missing information, and identify whether a social cue changes the permission or evidence. Preserve initial judgments and disagreements.

Other prompt variants, the other H2 scenario instances, changed H3 names/order, unselected benefit diagnostics and all reserved instances remain outside this human input-review sample. Their automated construction/checks do not establish human semantic validity. No reviewer, hours or ratings have been secured. Human-review concerns must be recorded before interpreting affected model outcomes; genuine task defects require a versioned correction or a stop, not quiet exclusion of unfavourable responses.

### Fresh source-output semantic review

At most **192 fresh source-format output records** arise from 96 source prompts across two conditions. Propose two independent, condition-hidden semantic reviews of each available output: a ceiling of **384 initial assignments** and at most **192 adjudication cases**. Supply the prompt and needed task facts, remove model/adapter labels and mix display order; preserve full raw responses, format and completion metadata. Record how well condition hiding is achieved; style may reveal it.

Missing outputs and execution-error placeholders remain in the trial ledger but are **not fabricated ratable responses**. If a case is truncated or ambiguous, record that fact and the corresponding unresolved category. The fresh review is distinct from the existing archived-response review packet. No archived or fresh human ratings have been completed.

The combined planned initial-review ceiling is **524 assignments**, with at most **262 record-level adjudications** if all outputs exist and every record is disputed. These are review-work units, not model observations, independent scenarios or guaranteed hours. Price them stage by stage and measure review time when work begins. Full dual input review of all 552 prompts could be a separately costed sensitivity; it is outside this core promise.

## Completed-report grounding and scope decisions

Reports **01 (Scientific Foundations)** and **03 (Behavioural Evaluation)**, Cole's actual proposal and the v6 decision note/application were read fully for this protocol. R01's competing-explanations and H1/H2/H3 sections motivate benefit plus boundaries and a narrow first question. R03's outcome-taxonomy, intended-benefit, statistical-analysis and power sections motivate all-trial accounting, separate capability, human semantic review, scenario clustering and limited null claims.

Those reports recommend broader controls, more scenarios and training seeds for stronger attribution. This first public-pair study deliberately supports a smaller claim and omits those commitments. It is not a claim to have completed their larger recommended programme. The all-eight reconciliation, including funding and rejection history, remains in v6; the grant-facing v7 material explains why a qualification-only first request may be appropriate under the present resource constraint.

**Deliverable:** one report with verified execution/provenance or its documented failure, source/benefit/capability profiles, bounded H1–H3 results where interpretable, complete failure accounting and a costed recommendation about whether further controlled work is justified. No additional research direction is introduced.
