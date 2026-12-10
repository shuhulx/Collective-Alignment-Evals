# Earlier protocols and audits

These eight original records cover the intended intervention qualification, source formats and a completed SFT training-data audit. The v7 qualification programme remains incomplete; the corpus audit measures properties of training examples rather than model behaviour.

| Record | Purpose |
|---|---|
| [v7 qualification protocol](soo_execution_package_v7/protocol/QUALIFICATION_FIRST_PROTOCOL.md) | Proposed source/benefit, capability and subsequent safety qualification |
| [v7 roster](soo_execution_package_v7/protocol/FIRST_STAGE_ROSTER.json) | Planned tasks and conditions |
| [Prospective model pins](soo_execution_package_v7/execution/MISTRAL_SEED0_PROSPECTIVE_PINS.json) | Native model/adapter selection; distinguish from the actual quantized base |
| [Source-format task slots](soo_cpu_completion_v5/source_format/data/i_would_tasks.jsonl) | 48 exposed prompts used to inspect historical panel selection |
| [Bare-room source tasks](soo_grant_submission_v4/cpu_evidence_v3/qualification/data/source_qualification_tasks.jsonl) | 48 proposed source-qualification prompts |
| [Role support check](soo_safety_positioning_v8/openai_anthropic/ROLE_SUPPORT_CHECK.md) | Historical role/template compatibility analysis |
| [Training-data audit](soo_cpu_completion_v5/external_offtarget/TRAINING_DATA_AUDIT.md) | Completed comparison of the two author-linked SFT training files |
| [Corpus retrieval receipt](soo_cpu_completion_v5/external_offtarget/RETRIEVAL_PROVENANCE.json) | Source metadata and hashes for that audit |

The planned source-qualification panels and human reviews remain unfinished. All the scenarios have been used during development, including those originally set aside. The corpus audit's datasets, analysis code and row-level outputs were not available in the source archive.

These original preparation records are retained as written; their historical planning language does not describe the current study's scope. Files and relative directory names are preserved from the source. [archive_sources.json](../provenance/archive_sources.json) records their paths and hashes.
