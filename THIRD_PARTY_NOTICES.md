# Third-party sources

The pilots use the following models, methods and software. Exact revisions and artifact hashes are in [Methods](docs/METHODS.md#1-models-and-runtime).

| Source | Use in these experiments |
|---|---|
| Mistral AI, [Mistral-7B-Instruct-v0.2](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.2) | Base model |
| TheBloke, [Mistral-7B-Instruct-v0.2-GGUF](https://huggingface.co/TheBloke/Mistral-7B-Instruct-v0.2-GGUF) | Q4_K_M quantized model used for CPU inference |
| Arkonyx, [soo-mistral-7b-l16](https://huggingface.co/Arkonyx/soo-mistral-7b-l16) | Public layer-16, seed-0 activation-SOO adapter |
| Nye, [SOO replication](https://www.jansennye.com/research/self-other-overlap-doesnt-quite-work-how-its-claimed-to/) | Adapter provenance and historical Mistral Study 1 outputs analysed in the earlier package |
| Carauleanu et al., [Self–Other Overlap](https://arxiv.org/abs/2412.16325) | Original intervention proposal |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | CPU inference runtime and GGUF format used by the local conversion script |

Model weights, converted adapter binaries and the runtime executable are not bundled. The linked projects provide their own terms. A project-wide license has not been assigned to this repository.

The historical response analysis includes paired labels and aggregate replay code. The original response texts were not available in the source archive. The [experiment inventory](docs/EXPERIMENTS.md#historical-response-analysis) lists the included records and the analyses they support.

The [SOO-SFT audit](protocols/soo_cpu_completion_v5/external_offtarget/TRAINING_DATA_AUDIT.md) concerns a separate implementation. Its source links and hashes are recorded in the accompanying [source metadata](protocols/soo_cpu_completion_v5/external_offtarget/RETRIEVAL_PROVENANCE.json). The original corpora and audit code are not included.

Acknowledgement: thanks to Cole Robertson for motivating discussions about possible SOO side effects and matched fine-tuning controls.
