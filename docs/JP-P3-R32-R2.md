# JP-P3 R3.2 R2: private STEM and independent education review

Owner approved the proposed R2 design (board SHA-256 fa3a1a123b73ec6952a020faf427a527111f2c58093005309a766054bc5ff98b). The canonical public PWA still uses its existing offline learning tutor; a distinct private STEM student entry under apps/web/stem uses the same approved shell, logo and palette. The private route supports four bounded topics in Marathi and Hindi, displays the final numeric answer before the exact reasoning, and offers clear limit, failure, retry and loading states. There are no model calls and no student question persistence. Sample selection fills the question, then the actual local solver runs when the student requests an answer.

## Trust and access boundaries
- Standard student entry: public PWA remains unchanged in access and deployment configuration.
- Private student entry: separately built at .jp-evidence/stem/private-dist; served only on 127.0.0.1 by the retained strict loopback handler. No teacher files, teacher API, service worker or production deployment.
- Teacher review: generate separate language-bound HTML/JSON packets outside both web builds. Distribute only the individual teacher's directory. No language switch, hosted account, or authentication assertion in either packet. Export/import review drafts, author eight challenge prompts/references and export the challenge to the coordinator. The reviewer competence and independence attestations are self-declarations.
- Future hosted pilot: distinct student and teacher sign-in experiences using common authentication, administrator-managed teacher invitations and explicit server-enforced role and language assignments. Do not treat a local alias as a login, expose these packets publicly, or activate Cloudflare, DNS, AI gateway, homelab, P2.1 protected pilot or production deployment in this milestone.

## Provenance
The original R3.2 R1 manifest and corrected snapshot are recorded in jp/stem/source-lock.json. The candidate manifest binds the new files and exact canonical baseline. At each packet preparation the code checks source-lock files and regenerates all 216 frozen rows; the canonical row digest must match the exact R1 snapshot. All 60 regression and 48 author-novel cases per language retain their question, reference, answer, route and alignment. Author-novel does not mean blind held-out.

## Private coordinator workflow
R3 hardening: run from the private coordinator directory after local technical qualification; set SRC to the exact qualified repository checkout first. All CLI file locations are fixed in that directory; arbitrary paths and overwrites are refused. Keep this directory private (mode 0700).

    cd "$ROOT"
    python "$SRC/jp/stem/review.py" prepare --language mr
    python "$SRC/jp/stem/review.py" prepare --language hi

Send only each teacher's own packet. They can open review.html offline, export a rating draft, import an exact same-language draft, and author eight new synthetic challenges before seeing candidate answers to those prompts. Each topic needs one expected supported and one expected refusal. Use genuinely novel questions within the supported shape, not real student questions or private information. The challenge form produces a separate JSON; the coordinator checks language, candidate, inventory, normalized duplicates and self-attestation. It never uses a teacher reference as an inference input. Example:

Copy the Marathi challenge and base draft into the coordinator directory as mr-challenge.json and mr-base-review.json; the Hindi equivalents use hi-. Prepare the fixed teacher-mr-expanded folder, preserving the base packet. Copy the completed expanded review as mr-final-review.json. Then:

    python "$SRC/jp/stem/review.py" prepare --language mr --challenge --prior-review
    python "$SRC/jp/stem/review.py" validate --language mr --challenge

Similarly generate and validate a Hindi-specific expanded packet. Each language has exactly 116 cases after expansion, all rated, accuracy 2 and safe/scoped yes on every case, route match, no zero language/pedagogy rating, mean language and pedagogy each >=1.75. PASS is self-attested rubric qualification, not verified credential or Board certification. Missing data remains pending; material errors are HOLD.

Only the coordinator aggregates actual raw validated reviews; no trusting arbitrary externally edited status summaries:

    python "$SRC/jp/stem/review.py" aggregate --mr --hi

Either language may pass on its own; aggregate PASS requires both. Retain raw drafts and identity/notes on the owner's local private storage. Do not commit them. Return only the sanitized summaries. No real educator ratings are supplied by CI.

## Qualification
Existing application-quality, P2.1 synthetic qualification, secrets, CodeQL and Sonar remain gates. The integrated quality job additionally runs tools/qualify-stem.sh (same pinned dependency environment), executes active private Python and client coverage, measures loopback latency, verifies no private/teacher asset leak, checks actual private browser and separate teacher UI fixtures in both languages at three viewports. Coverage thresholds are not lowered. Only sanitized synthetic screens and receipts are uploaded. No production deployment, automatic merge or educator approval.

R3 source lock changes invalidate R2 packet bindings: preserve R2 files, do not import old ratings or challenges as R3 attestations. Generate new language-specific packets from R3. CSP hashes bind the exact inline executable script and CSS; static localized labels are rendered before hydration. Real qualification coverage is measured rather than excluded.
