# Pilot evidence

The two packages contain **2,204 task calls** and **27 separate engineering probes**. The source files are unchanged, including failed runs, invalid answers, documented code errors, correction notes and earlier interpretations.

| Directory | Original package | Task calls |
|---|---|---:|
| [cpu_pilots](cpu_pilots/) | `Idea0_CPU_Evidence.zip` | 1,508 |
| [workflow_pilots](workflow_pilots/) | `Idea0_Pilot_Evidence.zip` | 520 + 176 |

The [additional analysis](additional/) holds the standalone downstream correction table. It reuses recorded branches and adds no inference calls. The [summary](../summary.md) explains the current findings; [EXPERIMENTS.md](../docs/EXPERIMENTS.md) maps each experiment to its raw records and scripts.

The original SHA-256 manifests are unchanged. Historical discussion and presentation copies are omitted from this checkout, with their original hashes and reasons in [source_selection.json](../provenance/source_selection.json). The [verification command](../docs/REPRODUCE.md) checks retained entries and these declared exceptions. The [pilot reports](../reports/) and decision explorer are available separately.

The historical third-party analysis includes compact labels and replay code, but its original response texts were not supplied. Model weights, adapter binaries and runtime binaries are also absent; offline scoring uses the saved outputs.
