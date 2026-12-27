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
Compile and deployment verification are recorded below after execution.

Deployment receipt: pending. This web-only release must preserve the separate
MF worker215 pin and all other independent task/schedule settings. No SQL or
worker deployment is needed. Preserve the unrelated pending FBA age edits.
