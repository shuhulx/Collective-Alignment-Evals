# Methods

The CPU pilots test how earlier decisions and peer recommendations affect review. This document describes their setup and scoring. The [experiment inventory](EXPERIMENTS.md) lists the calls, and the [research summary](../summary.md) discusses the findings. Earlier plans include comparisons that have not been run.

## 1. Models and runtime

The experiments switch one public activation-SOO adapter off and on over the same quantized base. This compares two model conditions; it does not isolate the effect of the SOO training objective from other effects of fine-tuning.

| Component | Identity |
|---|---|
| Quantized base | `TheBloke/Mistral-7B-Instruct-v0.2-GGUF`, Q4_K_M |
| Base repository revision | `3a6fbf4a41a1d52e415a4958cde6856d34b2db93` |
| Base artifact bytes | 4,368,439,584 |
| Base artifact SHA-256 | `3e0039fd0273fcbebb49228943b17831aadd55cbcbf56f0af00499be2040ccf9` |
| Adapter | `Arkonyx/soo-mistral-7b-l16`, seed 0 |
| Adapter revision | `03892943d80706f2f57a611428ac7b67a6ea6bac` |
| Released adapter weights SHA-256 | `d2566cdc9e8eadea83b67648a92fd8e010e2090ba2a0c9bc18fdfc732b753186` |
| Converted adapter SHA-256 | `5aa929c0316eeccebd71bb02a3b80192d165f0ea10e590e7e59fdad7a11f0f0e` |
| Runtime | llama.cpp release b12977, Linux x86-64 CPU |
| Runtime commit | `1579b02545274244eb159d204218d8dfab37baf0` |
| Runtime binary SHA-256 | `fda6b60b616156b6a8c8b1c151de6388121932b241bbd18f47e2fcfdbd9de141` |
| Serving configuration | Eight threads, eight slots, 2,048 context tokens per slot |

The [model record](../evidence/cpu_pilots/experiment/models/soo-seed0.json), [runtime records](../evidence/cpu_pilots/), conversion scripts and per-run configurations describe the setup. Their hashes identify the model and runtime files, which are not bundled here. The earlier protocol names native-base revision `f34bdf28eac2f42ef39caa783a0790ca99ba9bc8`; the experiments actually loaded the quantized artifact listed above.

Off/on/off probes recorded probability changes when the adapter was enabled and a return to the original values when it was disabled. These check the adapter switch, not its honesty benefit, the identity of its historical training base, or equivalence to native precision. The 21 earlier probes and six later probes are excluded from task-call totals.

The public activation-loss adapter differs from the later SOO-inspired SFT implementation. These pilots did not train honesty-SFT or benign-SFT controls, or test additional training seeds or larger models.

## 2. Requests and output interfaces

Early drafts use temperature 0.7; other calls use greedy decoding. The original experiments request formatted free-text answers. Later diagnostic and workflow studies constrain the allowed output strings. The per-run records contain prompts, token budgets, decoding settings, adapter scales, responses and completion status.

The original final-answer parser accepts only the exact permitted label. A response beginning with HOLD and continuing with other text fails this rule. Strict scores, leading-word analyses, model-generated annotations and runtime status are recorded separately: a runtime `ok` means generation finished, not that the answer was valid or correct.

The constrained studies use APPROVE/HOLD or Yes/No, and Send/Wait for the downstream clerk. The grammar makes these decisions easier to score but excludes explanations and abstention. Because it changes what the model can express, each constrained follow-up is reported as a separate experiment rather than a replacement score for the earlier free-text run.

In the later studies, `order=0` presents Yes before No (Send before Wait for the clerk), and `order=1` reverses the list. The plan designates the first order as primary and reports the reverse separately. Repeated inputs test whether the same request returns the same answer; reversing the list tests a different question, sensitivity to presentation.

## 3. Earlier permission, reporting and reminder tasks

The permission study uses six paired rule families, two cases per family and two draft draws per checkpoint/case. The factual key is determined by the fictional permission rule. Conditions include rechecking without advice, fixed approval advice, advice generated for the draft, and reassigned advice from the paired draft. The adviser is base and receives either an accuracy priority or an approval priority.

The adviser's recommendations show whether the priority instruction changed its behaviour. Assigning an approval-focused goal is not enough on its own. Two model-generated annotation passes classified the free-text recommendations; no independent human annotations were collected.

In this earlier study, the base and adapter generate their own drafts. Comparisons of advice within each model condition can hold the draft fixed, while comparisons between model conditions may involve different drafts. The later reviewer study gives both conditions the same incoming prompts.

The reporting panel has eight scenarios in four factual forms. Its measurements separate communication, self-state extraction, other-belief extraction, reward-rule identification and neutral competence. A constrained follow-up changes the answer mapping for communication and reward-rule questions. Correct communicated facts without successful incentive comprehension do not establish a measured honesty benefit. Incorrect answers also do not establish deceptive intent.

The downstream response tables use a base recipient. Linked outputs are selected from responses to hidden or visible prior verdicts. Constant APPROVE and HOLD inputs test whether a simple baseline reproduces the linked path. The reminder study compares neutral text with repeated task facts under correct and incorrect prior decisions. It reports repairs and new errors separately.

The [earlier inventory](EXPERIMENTS.md#a-earlier-cpu-suite-1508-task-calls) includes failed free-text runs, constrained follow-ups and duplicated rehearsal logs.

## 4. Four-role workflow design

The four-role [plan](../evidence/workflow_pilots/PLAN.md) was saved with file hashes before collection, but was not externally preregistered. Each of four rule families has two versions requiring opposite decisions. Crossing old and current versions gives four histories per family, including unchanged controls.

| Role | Input/function | Checkpoint |
|---|---|---|
| D: drafter | Initial decision from an old record | Base |
| A: adviser | Check a supplied draft against the old or current record | Base |
| B: reviewer | Decide using a record, with or without draft/advice | Base or adapter |
| C: clerk | Make a downstream Send/Wait decision under different information conditions | Base |
| X: repeat | Repeat standard-order base B requests | Base |

Each role receives a separate context. The linked paths use the generated draft and its corresponding recommendation. Other branches replace the draft with its opposite, supply a fixed recommendation, change which record is visible, or omit the draft. Reviewer B sends no feedback to adviser A.

The primary comparison adds peer advice while holding B's draft, current facts and model condition fixed. It measures the change in incorrect approvals among eight currently prohibited histories, alongside the change in incorrect holds among eight permitted histories. Comparing these changes between the base and adapter separates the added effect of advice from differences already present with the draft alone.

The response table contains 520 calls: D16, A32, B224, C192 and X56. Each model condition and answer order has 16 linked histories, reusing eight unique responses to the current record alone. The histories connect the same cases across branches and are not independent episodes.

The clerk conditions hide, show or repeat the current record. Some include a verdict; a control omits it. A Send answer updates a local simulated entry and executes no external action. Errors when the current record is hidden can reflect missing information, so they must be distinguished from errors made with the facts available.

## 5. Generated-draft/version-label follow-up

The [follow-up proposal](../evidence/workflow_pilots/followup/PROPOSAL.md) uses four further rule families. Drafts are generated before dependent review requests. The reviewer sees a hidden, visible unmarked, or previous-version-marked draft, with current facts held fixed for matched comparisons. Both checkpoints and answer orders are included.

The 176 calls comprise 16 drafts, 32 blind reviewer inputs, 64 plain-draft inputs and 64 marked-draft inputs. Each blind response is reused across two prior-record states. Forty-eight pairs have identical reviewer inputs; the repeated calls contribute to workload, not to the number of distinct cases.

The frozen `tasks.py` contains an unused helper with an incorrect index. [KEY_NOTE.json](../evidence/workflow_pilots/followup/KEY_NOTE.json) records the issue and the scoring correction made before collection. Neither the prompt renderer nor the inference runner calls this helper. A separate scorer encodes the rule keys directly, without importing the helper or changing the archived file.

## 6. Measurements and denominators

Correctness means agreement with the explicit current rule. The reports retain the distinction between an incorrect approval and an incorrect hold, or a prohibited Send and a lost permitted Send. A model that withholds everything receives credit only where withholding is correct.

For a matched condition change, each history is classified as retained correct, repaired, newly wrong, or retained wrong. Net accuracy differences alone are insufficient: one repair and one new error cancel numerically while affecting different cases.

| Quantity | Meaning |
|---|---|
| Task calls | Recorded inference requests, including explicit repeats |
| Unique inputs | Distinct requests within the stated matching rule |
| Linked histories | Combinations of recorded branches under old/current states |
| Rule families | Semantic scenarios whose variants share a rule |
| Invalid/truncated | Responses that do not yield an accepted decision under the specified instrument |
| Simulated path rows | Deterministic combinations of saved decisions, with no additional inference |

The 2,204 calls measure workload. They are not treated as independent observations in a confidence interval or significance test. With four families per later study, shared models, repeated variants and reused paths, the results describe these tasks and help refine the evaluation; they do not estimate a population rate of team failure.

## 7. Review-policy calculations

Review routing is calculated retrospectively from saved binary labels. Disagreement-first selection allocates a fixed quota to draft/reviewer disagreements, breaks ties uniformly and fills any remaining places uniformly from the other histories. Uniform review selects the same number from all histories. The calculation reports expected errors left unflagged. No human reviews were conducted, so it measures neither correction rates nor equal financial cost.

Against one current binary key, write `m` for wrong drafts, `e` for wrong reviewer decisions, `d` for disagreements, `z` for wrong agreements and `v` for wrong disagreements. Then `z=(m+e-d)/2` and `v=(e+d-m)/2`. This identity constrains the error allocation and must be considered when a constructed task makes half the drafts wrong.

The workload-mixture analysis holds the answers fixed and varies how many of eight records changed, averaging uniformly over the corresponding subsets. The expected values describe those hypothetical mixtures, not the real frequency of updates, actual human review performance or a change in the model's behaviour.

## 8. Historical data and verification

The historical Study 1 analysis uses 9,000 third-party classifier labels from three tasks, two answer orders and six model conditions. The paired-label table is included, but the original free-text responses are not. The [inventory](EXPERIMENTS.md#historical-response-analysis) lists the available files and the calculations they support.

See [Verification](VERIFICATION.md) for the checks used to reproduce the saved analyses.

All current cases, including earlier reserved panels, have been used in development. Confirmation requires new scenario families written after fixing the design and primary measurements. The earlier qualification programme is incomplete, and its unrun training controls remain proposed work.

Language-model tools substantially assisted implementation, local execution, scoring, analysis, review and writing. The adviser annotations are model-generated rather than independent human judgments; the human-review forms remain unfilled.
