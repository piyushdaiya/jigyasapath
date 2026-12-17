# Runtime admission (private operator only)

> **Historical initial runtime plan — superseded for R6-D (2026-12-17).** The current [comparative report](../jp/stem/benchmark/COMPARATIVE-REPORT.md), [scope](POC-SCOPE.md) and [roadmap](../ROADMAP.md) carry the completed screening results and planned Dhīr-through-existing-gateway qualification. The Navarasa import and direct runtime instructions below are preserved as historical reference only, not instructions to execute or evidence of the current gateway contract. Recheck exact admitted artifacts, model/license and gateway availability; do not install duplicate application origins, reroute clients, or change private network policy without review.

Do not install on the existing shared Ollama instance, change gateway credentials,
open firewall ports, or modify Tailscale rules. The source review identified a
strict gateway application/task registry and pinned model identity. An explicit
new private application admission is required; no gateway integration is claimed.

Candidate model sources (not downloaded or approved):
- https://huggingface.co/bharatgenai/Param2-17B-A2.4B-Thinking
- https://huggingface.co/brevitech/Param2-17B-A2.4B-Thinking-GGUF
- https://huggingface.co/Telugu-LLM-Labs/Indic-gemma-7b-finetuned-sft-Navarasa-2.0
- https://huggingface.co/RichardErkhov/Telugu-LLM-Labs_-_Indic-gemma-7b-finetuned-sft-Navarasa-2.0-gguf
- https://huggingface.co/sarvamai/sarvam-m
- https://models.ai4bharat.org/ (ASR candidate)
- https://huggingface.co/ai4bharat/indic-parler-tts (TTS candidate)

Start with the smaller Navarasa candidate after reviewing upstream and converter
licenses, revision, GGUF checksum, template, and runtime compatibility. Param-2
uses a newer architecture: conversion/runtime support needs actual verification.
Do not enable trust_remote_code or download unreviewed code. No weights included.

Read-only inventory on GPU host: `nvidia-smi`, `df -h`, `ollama --version`,
`ollama list`, `ollama ps`. Record before and after any approved pilot. Use a
separate approved runtime on a loopback port with separate storage and no cloud
routing. For an operator-approved isolated Ollama runtime, set OLLAMA_HOST to its
loopback address, OLLAMA_MODELS to its own data directory, OLLAMA_NO_CLOUD=1,
OLLAMA_NUM_PARALLEL=1, OLLAMA_MAX_LOADED_MODELS=1 before starting it. Enforce
network isolation independently; environment variables are not a security proof.
Do not start the pilot while existing workloads require the GPU.

After offline import of reviewed local GGUF using a reviewed model template,
name the model `jp-navarasa:latest` (or another `jp-...:latest` name).
Record the exact model digest from the isolated instance `/api/tags`. Use a
locally approved tunnel only if necessary; do not bypass gateway policy.

On the same machine as the admitted runtime, or an explicitly approved local
forward, set JP_OLLAMA_PORT, JP_MODEL and JP_MODEL_DIGEST in the shell. Run
`PYTHONPATH=. python tools/benchmark.py --live` for 8 synthetic calls. Review
answers manually for correctness and Marathi/Hindi quality. Then run
`python -m jp.server --live`. Stop with Ctrl-C; no persistent service installed.

HOLD: actual GPU performance, speech services, gateway admission, regression
checks, content authorization and phone access. Never publish student data or
private deployment parameters. Public R3 static demonstration is separately scoped; no live inference deployment from this candidate.
