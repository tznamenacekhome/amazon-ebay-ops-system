# MF return tracking visibility and follow-up explanations

The four recovered returns already have separate return package tracking IDs
and EasyPost statuses. At the initial December 27 check all four were USPS
`pre_transit`, last checked around 22:53 UTC. The list did not display those
package fields, although the detail API and carrier worker retained them.
No new tracking provider or tracker creation is needed for this display change.

The list API now loads links and account-scoped package tracking in bounded
batches for its current page. Every distinct linked package is shown, including
packages shared by several return items. No package is chosen arbitrarily as
the sole return tracker. The new column shows clickable carrier tracking ID,
carrier, saved status, last check time and any refresh error. Missing tracking
and unknown status are explicit. Pre-transit means awaiting a carrier scan;
it is not evidence that the buyer shipped the item. Detail dates/packages also
show status and last-check time. Existing scheduled/manual synchronization
continues to own tracking capture and carrier updates.

The old Follow-up cell displayed `Needs review` on every row without an open
claim and again for every missing deadline. It now shows the actual backend
flags with explanations and distinguishes ordinary Awaiting return from an
exception. The guide explains open claims, refunded/unreceived,
delivered/unreceived, contents exceptions, tracking errors and identity
warnings. Next follow-up is a recorded reminder, not an inferred deadline.
Claim deadlines require an existing recorded source; missing dates say Not
scheduled / Not recorded. No eligibility, claim, refund, stock, receipt or
inspection decision is made by these labels. The existing Follow-up filter
retains its narrower reimbursement scope (refund, contents or unresolved
claim); delivery, tracking and identity flags are also visible in the list.

Before the change all four current returns had no exception flags, no next
follow-up and no recorded deadline. Their correct ordinary label is Awaiting
return. No new provider request or production data mutation is needed.

Validation: the focused test covers account scoping, multiple/shared packages,
deduplication, no tracker, unknown carrier state, saved observation timestamps,
refresh errors, ordinary Awaiting return, and all six explanatory flags.
The focused test, TypeScript and focused ESLint passed. The clean Docker production build also passed. The actual new tracking helper was exercised locally against the verified production database: all four returns have one linked tracking ID, USPS carrier and saved pre_transit status, with their real observation timestamps. This is a production data-path check, not authenticated hosted API/browser verification.

Deployment source: `1794148a50f5`; image `sha256:fbc699c84c9eb96ce79260aee21cc665c874e077eacead473a9d67a9dd205def`. The first release attempt encountered a Git metadata permission error and redundantly redeployed the prior source as web275. It is superseded by this intended release; no new tracking feature was claimed for web275. Final rollout verification is recorded below. This web-only release preserves the separate
MF worker215 pin and all other independent task/schedule settings. No SQL or
worker deployment is needed. Preserve the unrelated pending FBA age edits.

Final verification: web276 is the sole PRIMARY/COMPLETED deployment with desired
and running counts 1/1, pending zero, source `1794148a50f5` and the image digest
above. The new ALB target passed health checks. Independent MF215,
sourcing210, receipt206 and ZFI195 task pins are unchanged. No scheduler or SQL
change, carrier request, claim, refund, receipt or stock write was made.
Authenticated browser verification was attempted but blocked by the computer-use
helper startup error (`os error 3`). The helper/data checks, component tests,
TypeScript, focused lint, Docker build and ECS/ALB checks are verified; they are
not presented as proof of authenticated hosted-screen interaction.