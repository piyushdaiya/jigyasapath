# R6-B: local administration and managed identity rehearsal
R6 uses a separate owner-only external database. The approved R6 design is implemented as no-JavaScript server-rendered forms with the same palette, project mark and fonts. Confirmation pages replace preview-only modal dialogs. Local one-time operator-issued identity tickets simulate provider admission without a default password, browser role-grant, or self-issued admin. Student enrollment requires a distinct administrator-created limited-use code. Teacher application and approval are independent, and the retained R5 tutor and assessment revision engine are reused.

The local runtime binds exclusively to 127.0.0.1. Do not expose it through Cloudflare Tunnel or any network proxy. Cloudflare Access is the selected future managed identity provider; this candidate does not enable it. A separate author-only cryptographic verification rehearsal is not included in canonical source until JWT/crypto binary wheel dependencies are hash-locked, audited and supported by CI. Trusted ingress, verified key refresh, hosted session binding, and deployment qualification are future gates. Formal teacher validation is deferred for POC, never implicitly accepted by account approval.

Local state must be fresh. No R5 data migration or reassignment is performed. Use the operator CLI with the qualified source and private student build:

```sh
export PYTHONPATH="$PWD/jp/stem"
python -B -m pilot_r6 --state /absolute/private/new-state init
python -B -m pilot_r6 --state /absolute/private/new-state bootstrap-admin --fixture admin-demo
python -B -m pilot_r6 --state /absolute/private/new-state ticket --fixture student-demo
python -B -m pilot_r6 --state /absolute/private/new-state ticket --fixture teacher-mr-demo
python -B -m pilot_r6 --state /absolute/private/new-state ticket --fixture teacher-hi-demo
python -B -m pilot_r6 --state /absolute/private/new-state serve
```

Tickets expire after 15 minutes and are consumed atomically. Reissue with `ticket --fixture <same-fixture>`. Never paste tickets, generated enrollment codes or real names into chat or logs. The administrator creates enrollment codes in the portal; teachers apply for one language. Students and teachers may not access admin APIs or each other's protected workspaces. Assessment submission remains independently bound to the approved teacher alias and language. All synthetic identities should be removed from any operational environment; no real deployment or real student enrollment is authorized.
