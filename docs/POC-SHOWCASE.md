# JigyasaPath POC — Public showcase and research status

**Status date: 2026-12-26. Public demonstration ready; development paused pending owner feedback.** Share the [public demo](https://demo.jigyasapath.org/) and the presentation kit prepared on 2026-12-25. This is a product demonstration, not an educational release, a production AI service or Board certification.

## Demonstration scope

| Ready to show | Not yet released or accepted |
|---|---|
| Marathi and Hindi interface; original sample Standard 9 STEM content | Verified full Maharashtra Board coverage |
| Linear-equation worked example and guided offline sample tutor | Live model-generated bilingual explanations, general AI responses and voice |
| Force/mass interactive experiment, practice, revision, glossary, planner and local progress | Protected hosted AI admission, persistent production learner records or independent educator approval |
| Public PWA, presentation, showcase guide and narrated screenshot walkthrough | Live public-to-private inference or real learner pilot |

Suggested walkthrough: switch language, work through a one-variable equation, request a prepared hint, explore the force/mass simulation, and show practice and revision. Ask viewers about naturalness of language, learning clarity, accessibility and priority topics. Explicitly identify prepared/offline tutor content; the presentation walkthrough is not a live AI recording.

## Engineering evidence

- [Canonical paired source correction (PR #14)](https://github.com/piyushdaiya/jigyasapath/pull/14): exact qualified runtime pin and evidence-bound raster exception, merge [ca338ef3](https://github.com/piyushdaiya/jigyasapath/commit/ca338ef3424ec4000f3b76736f19ac3aeddebf02), tree `caed314925e7c8c05fcaae07e2f2607093d60869`. Retained local source and visual gates passed, including 160 visual comparisons; main [application quality](https://github.com/piyushdaiya/jigyasapath/actions/runs/51214006397) and [CodeQL](https://github.com/piyushdaiya/jigyasapath/actions/runs/51214006485) passed. No deployment claim follows from this merge.
- R6-D3 R10-D6-D-R3: the first disposable runtime showcase failed JSON decoding and rolled back.
- R6-D3 R10-D6-D-R3-R1, 2026-12-25: one schema-constrained synthetic Marathi POST reached the isolated Dhīr runtime, HTTP 200. Verification rejected the proof (`step_not_valid`); 0 verified results were released, and the second (Hindi) call was not attempted. TLS positive/negative checks, cleanup and rollback were verified; exhaustive dynamic-load provenance was not established. The isolated trial involved zero shared-Gateway connections, zero production inference attempts and no production admission. No real learner data was used.
- No verifier threshold was relaxed and no deterministic response is counted as model-generated success. The latest isolated showcase result remains HOLD, not bilingual AI acceptance.

Retain the exact owner-run evidence privately. Do not publish raw model responses, private infrastructure details, secrets or restricted curriculum materials.

## Resumption criteria

Collect feedback first. Only resume after owner review. Use the existing source, staged model and qualified evidence; investigate the rejected proof and require independently validated generated steps in both languages before claiming the LLM POC. Dedicated admission via the existing AI Gateway, hosted migration, independent teacher review, privacy/content/license review and real learner authorization remain separately gated in the [POC scope](POC-SCOPE.md) and [roadmap](../ROADMAP.md). No additional live deployment, credentials, routes or infrastructure changes are authorized by this documentation.
