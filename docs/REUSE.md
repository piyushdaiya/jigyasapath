# Vaachak Study reuse

Architecture reference: [Vaachak Study](https://github.com/vaachak-platform/vaachak-study). Products remain distinct, with independent repositories, identities, credentials, release cycles and learner records.

Reviewed S04 merged source: commit fa9b0fb6629e9704616b656d03a8f0b7ca56ffcf, PR #35. Deterministic flashcard scheduling, objective question scoring, immutable attempt history and edition-bound anchors are relevant. The offline examination state machine is a later adaptation; Maharashtra marking and web timing require independent design.

Reviewed S05 draft snapshot: commit 052ed7d07957d6afbdda03159c2293a688a045f9, PR #42. Implemented curriculum graph, versioned topic references, structured lesson state, diagnostics, coverage/recall/understanding separation and time-budget planner are promising. S05 remains in qualification; do not depend on a moving draft or claim acceptance. Pin and review final qualified source and disposition of security findings before porting.

Adapt deterministic rules and test vectors into platform-neutral TypeScript where authorized. Preserve explicit answer reveal, independent evidence and question revisions; do not present heuristic evidence labels as certified mastery. Use board-approved curriculum and language-independent answer IDs. Adapt visual qualification and immutable reference methodology. Android UI, Room, Keystore and native reader boundaries are not direct web dependencies.

Connected Indian-language AI, speech and Maharashtra curriculum retrieval require new implementation. AI drafts and explanations are separate from authoritative scoring and persisted records.

Source rights remain unresolved: upstream README proposes MIT but no confirmed LICENSE was present at the reviewed snapshot. No upstream implementation, test code or assets are copied into this baseline. Review ownership, contributor and dependency rights before any code port.
