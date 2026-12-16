# JP-STEM-v1 — R3 comparative benchmark interim report
**2026-12-16 | JigyasaPath | ai-g732 | POC screening disposition, not educational approval**

## Evidence and methodology

Original R3 ZIP SHA-256: `232d6aad73193d5c8b70ced90bb6168598c03a15f90d61a9f71be85911bbf31e`. All three checkpoint identities match completion identities; 360 ordered records per candidate match the frozen 120-question bank in each of three modes; completion metrics independently reproduced with the retained benchmark implementation. This is internal consistency, not an independent signature or attestation of model weights. All three completion records declare clean shutdown. Raw output text remains private. No weighted educational score is assigned: targeted answer inspection, not complete human grading.

## Completed candidate measurements

| Model | Mode | Attempts | Model responses | Usable outputs | Fallbacks | p50 s | p95 s | Max s | Sampled compute VRAM max MiB |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Dhīr Q8 | raw | 120 | 120 | 120 | 0 | 0.795 | 1.338 | 1.924 | 5398 |
| Dhīr Q8 | grounded | 120 | 120 | 120 | 0 | 0.788 | 1.479 | 1.923 | 5400 |
| Dhīr Q8 | hybrid | 120 | 120 | 120 | 119 | 0.755 | 1.593 | 2.046 | 5400 |
| Dhīr Thinking Q8 | raw | 120 | 119 | 119 | 0 | 1.761 | 4.610 | 8.106 | 5400 |
| Dhīr Thinking Q8 | grounded | 120 | 120 | 120 | 0 | 2.004 | 4.050 | 7.013 | 5400 |
| Dhīr Thinking Q8 | hybrid | 120 | 119 | 120 | 119 | 2.764 | 4.727 | 7.845 | 5400 |
| Krutrim-2 Q4 | raw | 120 | 107 | 107 | 0 | 4.616 | 28.174 | 28.222 | 7686 |
| Krutrim-2 Q4 | grounded | 120 | 110 | 110 | 0 | 4.308 | 28.277 | 28.402 | 7694 |
| Krutrim-2 Q4 | hybrid | 120 | 118 | 120 | 101 | 2.743 | 9.121 | 28.428 | 7694 |

Percentiles follow the retained nearest-rank implementation and include failed attempts. GPU memory samples are not continuous peak measurements. Usable output means operationally admitted text, not correct educational content.

## Remaining candidates — terminal log only

| Model | Attempts (all modes) | Accepted model responses | Raw attempts | Raw p50 s | Raw p95 s | Disposition |
|---|---:|---:|---:|---:|---:|---|
| qwen3 | 360 | 338 | 120 | 18.815 | 34.855 | Completed; defer POC |
| sarvam-m | 242 | 0 | 120 | 110.249 | 120.101 | Partial; defer tested configuration |
| sarvam30 | 102 | 4 | 102 | 30.934 | 31.093 | Partial; interrupted; defer tested configuration |
| Param2 | 0 | 0 | 0 | — | — | public_revision HOLD; no inference |

Krutrim-2 private evaluation license flag supplied in subsequent run. This does not establish production licensing suitability. Param2 public_revision HOLD repeated in subsequent run.

## Targeted educational findings

| Case | Dhīr | Dhīr Thinking | Krutrim-2 |
|---|---|---|---|
| mr-motion-03 / hi-motion-03 | Raw correct numerical values; grounded wrong displacement (both) | Raw and grounded correct numerical values | Raw Marathi incorrect distance definition, raw Hindi wrong displacement; grounded both correct |
| mr-motion-04 | Raw contradictory definition; grounded uses distance rather than displacement | Raw answers pace instead of velocity; grounded confuses quantities | Raw and grounded confuse speed with distance/time or distance |
| mr-motion-10 | Raw incorrectly claims equal velocities | Raw incorrectly claims equal velocities | Raw contradictory equal/opposite velocities |
| hi-motion-01 | Raw correct 6 m/s | Raw correct 6 m/s plus irrelevant mass claim; grounded correct | Raw wrong 1/6 m/s; grounded missing response |
| mr-chemistry-04 | Raw incorrectly says acid turns litmus green; grounded gives correct end colors but omits explicit starting colors/safety | Grounded reverses acid/base litmus colors | Grounded reverses acid/base litmus colors |
| hi-biology-04 | Raw falsely describes human organs; grounded core functions correct | Raw falsely describes urinary system; grounded correct | Raw mostly identifies plant functions; grounded adds dubious gas-transport claim |

These findings are examples of content errors, not complete accuracy percentages.

## Hybrid architecture finding

All 120 released hybrid answers are identical across three models after whitespace normalization. Fallbacks: 119/120 Dhīr, 119/120 Dhīr Thinking, 101/120 Krutrim-2. The 21 accepted drafts match the deterministic solution; no distinct verified paraphrases are released. Therefore model calls add no substantive output variation on this bank. The solver outputs correct distance/displacement, speed/velocity and litmus explanations in the inspected problem cases; generalization and independent teacher approval remain pending.

## POC recommendation

Retain Dhīr as lightweight primary candidate, Dhīr Thinking as challenger; neither is approved to return unconstrained STEM facts. Prefer deterministic direct routing within supported problem families; fail closed for unsupported requests. Defer Qwen3, Sarvam-M, Sarvam-30B and Krutrim-2 under measured configurations. Param2 remains untested, optional bounded screening after provenance and runtime compatibility are verified. Keep all weights and evidence. No further full matrix runs needed for these candidates. No deployment or gateway changes authorized by this report.

## Private evidence identities

- Dhīr Q8: checkpoint SHA-256 `63f5631a658154b231a7df2441fbc7ca301086bc897a0462cf45fa4e980c7047`; completion SHA-256 `5d1f4445fba2230f4be11de039d443b05fd85aae1d73beb7464242ec04d79f31`; runtime/checkpoint identity `3bf8ed8236e7caad35f87f1c8b2acc9520c6453c72049af8c3df6389bc962540`.
- Dhīr Thinking Q8: checkpoint SHA-256 `2aa1d268c8f4eeefd3cc2cd649729c0296c275389f52b7167b81b365a49332f9`; completion SHA-256 `b4c5ee01ae36fcff0daedc3e6bad98c96b9e7c5e740b513b97fa6c6e8378ac20`; runtime/checkpoint identity `bc37b9986770212d16e0a7fe78d692424ae3efca38611d5f18e80ebfdcb1efa9`.
- Krutrim-2 Q4: checkpoint SHA-256 `47ca74be12f2ec554f01f23e3cc9e7a9271897df1b8b2bfca1857b758a3f5294`; completion SHA-256 `940764c9f85707f613fe571d88a698b575ee5ed960ae561fdf0d2b1b746abd3c`; runtime/checkpoint identity `f2a032ffc4aded933fa6934125f3ea132cd11a1463764abec80e89a6d29bded1`.

Remaining: independent educational approval, robust production classification and safety, hardware-constrained direct solver route qualification, HAG regression and integration, repository publication.
