# Exact pinned Mistral role-support check

10 December 2026. Read-only follow-up; no protocol change, weights, installs, tokenizer execution or model calls.

## Result

**The exact tokenizer configuration is now accessible, but native input support for distinct system, developer and tool roles remains unresolved. Defer the optional message-provenance bridge.** This supersedes the earlier access statement in `LAB_RELEVANCE_AND_VALIDITY.md`; it does not establish that these roles are either supported or unsupported.

## Exact source and access

- Repository: `mistralai/Mistral-7B-Instruct-v0.2`.
- Revision: `f34bdf28eac2f42ef39caa783a0790ca99ba9bc8`.
- File: [tokenizer_config.json](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.2/blob/f34bdf28eac2f42ef39caa783a0790ca99ba9bc8/tokenizer_config.json).
- Tool: Hugging Face `hf_repo_read_text`, one read at the exact revision-specific URL.
- Returned file URI: `hf://models/mistralai/Mistral-7B-Instruct-v0.2@f34bdf28eac2f42ef39caa783a0790ca99ba9bc8/tokenizer_config.json`.
- Returned content: **1,248 bytes**, offset 0, whole-file size 1,248, `truncated=false`, `nextOffset=null`.
- An already-local parsed copy was also present in `soo_execution_package_v7/execution/CPU_ROUTE_SOURCES.json`, under `tokenizer_config`, with the same revision-specific URL and relevant fields. No standalone local `tokenizer_config.json` or chat-template file was found by the bounded workspace filename search.

The previous generic web reads of the `blob` and `raw` URLs failed. The purpose-built repository connector succeeded; public file access itself is no longer the outstanding question.

## What the file establishes

The complete returned configuration has no `chat_template` field. It names `LlamaTokenizer`, sets `use_default_system_prompt` to false, and has an empty `additional_special_tokens` list. A `response_template` field supplies an assistant default and response anchors including `[/SYSTEM_PROMPT]` and `[/INST]`.

Those response metadata fields do not specify how incoming system, developer, user, assistant or tool messages are serialized, nor their precedence. The absence of an embedded `chat_template` also does not prove that an external template or a runtime-specific fallback is unavailable. In particular, the presence of a system-related response anchor is insufficient evidence of a genuine separate system-input channel.

## Consequence

Native role support and the exact runtime's input serialization remain **unqualified**. Do not silently insert role labels, infer distinct message privileges from response anchors, or call a narrated comparison an instruction-hierarchy test. Keep the existing checkpoint audit's narrower permission/role-reasoning claim. Any provenance bridge remains a separately approved future change after an exact template/runtime source establishes its validity; it does not justify expanding the model roster now.

The bounded check stops here. No repeated link attempts, installation, full tokenizer download, model weights, inference, training or additional benchmark work was performed.
