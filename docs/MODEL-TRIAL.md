# Indian LLM qualification (operator-local, synthetic only)
Candidate: Telugu LLM Labs Navarasa 2.0 7B Q4_K_M, model source https://huggingface.co/Telugu-LLM-Labs/Indic-gemma-7b-finetuned-sft-Navarasa-2.0 and GGUF https://huggingface.co/Telugu-LLM-Labs/Indic-gemma-7b-finetuned-sft-Navarasa-2.0-gguf . Check Gemma terms, model card, file revision and SHA-256; no model redistribution. Other candidates: BharatGen Param-2, Sarvam-M and Marathi specialized model after baseline. Speech candidates https://huggingface.co/ai4bharat/indic-conformer-600m-multilingual and https://huggingface.co/ai4bharat/indic-parler-tts require independent pinned offline environment and reviewed custom code; no trust_remote_code execution approved here.

On GPU host, **read only** first: `nvidia-smi`, `df -h`, `ollama --version`, `ss -ltn`, `systemctl --no-pager status ollama`. Do not stop existing workloads. This is a future operator-only trial, not part of R3. Confirm dedicated approved identity, isolated egress, no production GPU use, dedicated directory on data disk and sufficient free space (plan at least 15 GiB for 7B import). Obtain operator-approved exact GGUF SHA-256/revision via trusted download workflow outside restricted runtime. No auto-download, no use of root storage. After host administrator approves resource lease and confinement, run in approved isolated shell as dedicated user:

```bash
export OLLAMA_HOST=127.0.0.1:18765
export OLLAMA_MODELS=/path/to/approved/jp-models
export OLLAMA_NO_CLOUD=1 OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_NUM_PARALLEL=1
export OLLAMA_KEEP_ALIVE=0
ollama serve
```

Keep service loopback, dedicated model store, egress-denied, separate from shared server; verify port free before starting. On same host in second shell with same OLLAMA_HOST, verify exact approved file hash (`sha256sum`), create Modelfile `FROM /absolute/path/to/approved.gguf` with reviewed chat template and local model tag `jp-navarasa:latest`, run `ollama create jp-navarasa:latest -f Modelfile`, record `/api/tags` manifest digest and `ollama show --modelfile`. Review Gemma chat template and verify system/user role handling before probes. Run `PYTHONPATH=. python tools/model_trial.py --port 18765 --model jp-navarasa:latest --digest <approved-manifest-digest>` from a verified checkout on that host (substitute digest). Record timings, GPU usage, output, and accuracy independently in both languages. This exercises direct isolated trial only, not shared gateway. Stop only dedicated server with Ctrl+C, verify port closed, GPU and protected workloads unchanged. Remove only trial files after explicit approval. Do not activate tunnel or install models in shared Ollama. No model installation was performed by author.
